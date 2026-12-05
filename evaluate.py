"""
Evaluation + ablation runner.

  python evaluate.py data/mini_multilingual.csv                      # full system
  python evaluate.py data/mini_multilingual.csv --suite              # all ablations
  python evaluate.py data/eval.csv --split dev  --fit-calibration    # fit calibration + abstention on DEV
  python evaluate.py data/eval.csv --split test --suite              # report on held-out TEST

CSV columns: claim,label[,lang]   labels: SUPPORTED | REFUTED | NOT_ENOUGH_INFO
Every Gemini call and retrieval is cached (.cache/), so interrupted runs resume and re-runs are free.
Outputs: results/<variant>.csv (per claim), results/summary.md, results/risk_coverage_<variant>.csv
"""
import argparse
import csv
import hashlib
import os
import sys
import time

from truthlens import Config, Pipeline
from truthlens.llm import QuotaExhausted
from truthlens.metrics import (Calibrator, auroc, binary_gold_accuracy, brier_score,
                               choose_threshold, classification_report, ece, fit_platt,
                               mcnemar_counts, risk_coverage)

VARIANTS = {
    "full": {},
    "no_credibility": {"use_credibility": False},
    "no_debate": {"use_debate": False},
    "no_decompose": {"decompose": False},
    "no_grounding_guard": {"grounding_guard": False},
    "monolingual": {"crosslingual": False},
    "wiki_only": {"sources": "wiki"},
    "web_only": {"sources": "web"},
    "lexical_only": {"use_embeddings": False},
}
NORMALISE = {"SUPPORTS": "SUPPORTED", "REFUTES": "REFUTED", "NOT ENOUGH INFO": "NOT_ENOUGH_INFO"}


def load_rows(path, split, limit):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            lab = r["label"].strip().upper()
            r["label"] = NORMALISE.get(lab, lab.replace(" ", "_"))
            r["lang"] = (r.get("lang") or "").strip()
            rows.append(r)
    if split != "all":  # deterministic, content-based split (stable across runs and machines)
        is_dev = lambda r: int(hashlib.md5(r["claim"].encode("utf-8")).hexdigest(), 16) % 2 == 0
        rows = [r for r in rows if is_dev(r) == (split == "dev")]
    return rows[:limit] if limit else rows


def run_variant(name, overrides, rows, allow_fallback=False):
    cfg_kwargs = dict(overrides)
    cfg_kwargs["allow_fallback"] = allow_fallback
    pipe = Pipeline(Config(**cfg_kwargs))
    out, t0 = [], time.time()
    for i, row in enumerate(rows, 1):
        try:
            res = pipe.check_claim(row["claim"])
        except QuotaExhausted as e:
            print(f"\n{e}\nEverything so far is cached. Re-run the same command later to resume.")
            sys.exit(1)
        except Exception as e:  # keep going; record as unanswered
            print(f"[{name} {i}] error: {e}")
            res = None
        pred = res.effective_label if res else "NOT_ENOUGH_INFO"
        out.append({
            "claim": row["claim"], "lang": row["lang"], "gold": row["label"],
            "label": res.label if res else "NOT_ENOUGH_INFO", "pred": pred,
            "raw_conf": round(res.raw_confidence, 4) if res else 0.0,
            "cal_conf": round(res.confidence, 4) if res else 0.0,
            "abstained": int(res.abstained) if res else 0, "debated": int(res.debated) if res else 0,
            "calls": res.api_calls if res else 0,
        })
        mark = "OK " if pred == row["label"] else "XX "
        print(f"{mark}[{name} {i}/{len(rows)}] gold={row['label']:<16} pred={pred:<16} "
              f"conf={out[-1]['cal_conf']:.2f} calls={out[-1]['calls']}  {row['claim'][:55]}", flush=True)
    if pipe.llm.fallback_used:
        print(f"\n[WARNING] Fallback LLM provider ({pipe.llm.current_model}) was used during variant '{name}'!", flush=True)
    print(f"{name}: {time.time() - t0:.0f}s")
    return out, pipe.llm.fallback_used


def summarise(out, full_out=None):
    gold = [r["gold"] for r in out]
    pred = [r["pred"] for r in out]
    rep = classification_report(gold, pred)
    correct_raw = [int(r["gold"] == r["label"]) for r in out]
    correct_eff = [int(r["gold"] == r["pred"]) for r in out]
    answered = [r for r in out if not r["abstained"]]

    per = rep.get("per_label", {})
    rec_sup = per.get("SUPPORTED", (0, 0, 0))[1]
    rec_ref = per.get("REFUTED", (0, 0, 0))[1]
    rec_nei = per.get("NOT_ENOUGH_INFO", (0, 0, 0))[1]

    bin_acc = binary_gold_accuracy(gold, pred)
    raw_confs = [float(r["raw_conf"]) for r in out]
    cal_confs = [float(r["cal_conf"]) for r in out]
    auc_raw = auroc(raw_confs, correct_eff)
    brier_cal = brier_score(cal_confs, correct_eff)
    p_bar = sum(correct_eff) / len(correct_eff) if correct_eff else 0.0
    brier_base = p_bar * (1.0 - p_bar)

    if full_out is not None and full_out is not out and len(full_out) == len(out):
        full_pred = [r["pred"] for r in full_out]
        full_gold = [r["gold"] for r in full_out]
        b_disc, c_disc = mcnemar_counts(full_gold, full_pred, pred)
        mcnemar_str = f"b={b_disc}, c={c_disc}"
    else:
        mcnemar_str = "-"

    return {
        "n": len(out),
        "accuracy": rep["accuracy"],
        "bin_acc": bin_acc,
        "macro_f1": rep["macro_f1"],
        "rec_sup": rec_sup,
        "rec_ref": rec_ref,
        "rec_nei": rec_nei,
        "ece_raw": ece(raw_confs, correct_raw),
        "ece_cal": ece(cal_confs, correct_raw),
        "auroc_raw": auc_raw,
        "brier_cal": brier_cal,
        "brier_base": brier_base,
        "mcnemar_vs_full": mcnemar_str,
        "coverage": len(answered) / len(out) if out else 0.0,
        "sel_acc": (sum(r["gold"] == r["pred"] for r in answered) / len(answered)) if answered else 0.0,
        "avg_calls": sum(float(r["calls"]) for r in out) / len(out) if out else 0.0,
        "debate_rate": sum(float(r["debated"]) for r in out) / len(out) if out else 0.0,
    }


def write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--variants", default="full", help="comma list of: " + ", ".join(VARIANTS))
    ap.add_argument("--suite", action="store_true", help="run every variant (ablation study)")
    ap.add_argument("--split", choices=["all", "dev", "test"], default="all")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="")
    ap.add_argument("--allow-fallback", action="store_true",
                    help="allow fallback to OpenAI-compatible provider if Gemini quota is exhausted")
    ap.add_argument("--fit-calibration", action="store_true",
                    help="fit Platt scaling + abstention threshold on this run's 'full' results")
    ap.add_argument("--target-acc", type=float, default=0.9, help="selective-accuracy target for abstention")
    args = ap.parse_args()

    rows = load_rows(args.path, args.split, args.limit)
    names = list(VARIANTS) if args.suite else [v.strip() for v in args.variants.split(",")]
    if args.fit_calibration and "full" not in names:
        names.insert(0, "full")
    print(f"{len(rows)} claims, variants: {', '.join(names)}")

    summary, full_out = {}, None
    results_map = {}
    any_fallback_used = False
    for name in names:
        overrides = dict(VARIANTS[name])
        if args.model:
            overrides["model"] = args.model
        out, fallback_used = run_variant(name, overrides, rows, allow_fallback=args.allow_fallback)
        if fallback_used:
            any_fallback_used = True
        if not out:
            continue
        write_csv(f"results/{name}.csv", out)
        results_map[name] = out
        if name == "full":
            full_out = out
            curve = risk_coverage([r["cal_conf"] for r in out],
                                  [int(r["gold"] == r["label"]) for r in out])
            write_csv("results/risk_coverage_full.csv",
                      [{"threshold": t, "coverage": c, "selective_accuracy": a} for t, c, a in curve])

    if args.fit_calibration and full_out:
        raw = [r["raw_conf"] for r in full_out]
        correct = [int(r["gold"] == r["label"]) for r in full_out]
        a, b = fit_platt(raw, correct)
        cal = Calibrator(a, b)
        thr = choose_threshold([cal(c) for c in raw], correct, args.target_acc)
        cal.abstain_below = thr if thr is not None else 0.0
        cal.save("results/calibration.json")
        print(f"\nCalibration saved: a={a:.3f} b={b:.3f} abstain_below={cal.abstain_below:.3f} "
              f"(target selective accuracy {args.target_acc:.0%}). Re-run on --split test to report results.")

    if full_out is None and os.path.exists("results/full.csv"):
        try:
            with open("results/full.csv", encoding="utf-8") as f:
                full_out = list(csv.DictReader(f))
        except Exception:
            full_out = None

    for name, out in results_map.items():
        summary[name] = summarise(out, full_out)

    lines = [
        "| variant | n | accuracy | bin-acc (S/R) | macro-F1 | rec(Sup) | rec(Ref) | rec(NEI) | ECE raw | ECE cal | AUROC | Brier (cal/base) | McNemar vs full | coverage | selective acc | avg Gemini calls | debate rate |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, s in summary.items():
        brier_str = f"{s['brier_cal']:.3f} / {s['brier_base']:.3f}"
        lines.append(
            f"| {name} | {s['n']} | {s['accuracy']:.1%} | {s['bin_acc']:.1%} | {s['macro_f1']:.3f} | "
            f"{s['rec_sup']:.1%} | {s['rec_ref']:.1%} | {s['rec_nei']:.1%} | {s['ece_raw']:.3f} | "
            f"{s['ece_cal']:.3f} | {s['auroc_raw']:.3f} | {brier_str} | {s['mcnemar_vs_full']} | "
            f"{s['coverage']:.0%} | {s['sel_acc']:.1%} | {s['avg_calls']:.2f} | {s['debate_rate']:.0%} |"
        )
    table = "\n".join(lines)
    with open("results/summary.md", "w", encoding="utf-8") as f:
        f.write(table + "\n")
    print("\n" + table + "\n\nSaved to results/summary.md")
    if any_fallback_used:
        print("\n[WARNING] Fallback LLM provider was used for some evaluations. Results include predictions from fallback model.")


if __name__ == "__main__":
    main()
