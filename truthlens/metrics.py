"""Metrics + calibration (pure Python, no numpy needed)."""
import json
import math
import os

from .models import LABELS


def _sigmoid(z):
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


class Calibrator:
    """Platt scaling of the model's raw confidence + an abstention threshold."""

    def __init__(self, a=None, b=None, abstain_below=0.0):
        self.a, self.b, self.abstain_below = a, b, abstain_below

    def __call__(self, conf):
        if self.a is None:
            return conf
        return _sigmoid(self.a * conf + self.b)

    def save(self, path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"a": self.a, "b": self.b, "abstain_below": self.abstain_below}, f, indent=2)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            return cls(d.get("a"), d.get("b"), d.get("abstain_below", 0.0))
        except (OSError, ValueError):
            return cls()


def fit_platt(confs, correct, iters=3000, lr=0.5):
    """Fit p(correct) = sigmoid(a*conf + b) by gradient descent. Returns (a, b)."""
    n = len(confs)
    if n == 0:
        return None, None
    a, b = 1.0, 0.0
    for _ in range(iters):
        ga = gb = 0.0
        for c, y in zip(confs, correct):
            err = _sigmoid(a * c + b) - y
            ga += err * c
            gb += err
        a -= lr * ga / n
        b -= lr * gb / n
    return a, b


def ece(confs, correct, bins=10):
    """Expected Calibration Error (lower is better)."""
    n = len(confs)
    if n == 0:
        return 0.0
    total = 0.0
    for k in range(bins):
        lo, hi = k / bins, (k + 1) / bins
        idx = [i for i, c in enumerate(confs) if lo <= c < hi or (k == bins - 1 and c == 1.0)]
        if idx:
            acc = sum(correct[i] for i in idx) / len(idx)
            conf = sum(confs[i] for i in idx) / len(idx)
            total += len(idx) / n * abs(acc - conf)
    return total


def risk_coverage(confs, correct):
    """List of (threshold, coverage, selective_accuracy): answer only when conf >= threshold.

    Only reports points at the END of each tie block of equal confidence to eliminate
    arbitrary tie ordering.
    """
    n = len(confs)
    if n == 0:
        return []

    from collections import defaultdict
    by_conf = defaultdict(list)
    for c, y in zip(confs, correct):
        by_conf[c].append(y)

    thresholds = sorted(by_conf.keys(), reverse=True)
    out = []
    cumulative_hits = 0
    cumulative_count = 0
    for thr in thresholds:
        items = by_conf[thr]
        cumulative_count += len(items)
        cumulative_hits += sum(items)
        cov = cumulative_count / n
        sel_acc = cumulative_hits / cumulative_count
        out.append((thr, cov, sel_acc))
    return out


def choose_threshold(confs, correct, target_acc=0.9, min_answers=5):
    """Lowest confidence threshold whose selective accuracy still meets target_acc."""
    best = None
    for thr, cov, acc in risk_coverage(confs, correct):
        if acc >= target_acc and cov * len(confs) >= min_answers:
            best = thr  # later points have lower thresholds -> more coverage
    return best


def brier_score(confs, correct):
    """Mean squared error of confidence probability vs binary correctness."""
    n = len(confs)
    if n == 0:
        return 0.0
    return sum((float(c) - float(y)) ** 2 for c, y in zip(confs, correct)) / n


def auroc(scores, labels):
    """Area Under the ROC Curve for predicting binary label (1=correct, 0=incorrect) from scores.
    Handles ties using the standard 0.5 midpoint (Wilcoxon-Mann-Whitney)."""
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    n_pos, n_neg = len(pos), len(neg)
    if n_pos == 0 or n_neg == 0:
        return 0.5
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return wins / (n_pos * n_neg)


def binary_gold_accuracy(gold, pred):
    """Accuracy evaluated strictly on SUPPORTED and REFUTED gold claims (excludes NOT_ENOUGH_INFO)."""
    pairs = [(g, p) for g, p in zip(gold, pred) if g in ("SUPPORTED", "REFUTED")]
    if not pairs:
        return 0.0
    return sum(g == p for g, p in pairs) / len(pairs)


def mcnemar_counts(gold, pred_a, pred_b):
    """Discordant counts (b, c) between model A (e.g. full) and model B:
    b: A is correct and B is wrong.
    c: A is wrong and B is correct.
    """
    b = sum((pa == g) and (pb != g) for g, pa, pb in zip(gold, pred_a, pred_b))
    c = sum((pa != g) and (pb == g) for g, pa, pb in zip(gold, pred_a, pred_b))
    return b, c


def classification_report(gold, pred, labels=LABELS):
    n = len(gold)
    acc = sum(g == p for g, p in zip(gold, pred)) / n if n else 0.0
    per, f1s = {}, []
    for lab in labels:
        tp = sum(g == lab and p == lab for g, p in zip(gold, pred))
        fp = sum(g != lab and p == lab for g, p in zip(gold, pred))
        fn = sum(g == lab and p != lab for g, p in zip(gold, pred))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[lab] = (prec, rec, f1)
        f1s.append(f1)
    return {"accuracy": acc, "macro_f1": sum(f1s) / len(f1s), "per_label": per}
