| variant | n | accuracy | bin-acc (S/R) | macro-F1 | rec(Sup) | rec(Ref) | rec(NEI) | ECE raw | ECE cal | AUROC | Brier (cal/base) | McNemar vs full | coverage | selective acc | avg Gemini calls | debate rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| full | 62 | 69.4% | 66.7% | 0.694 | 73.9% | 57.9% | 75.0% | 0.297 | 0.003 | 0.693 | 0.210 / 0.213 | - | 69% | 81.4% | 2.29 | 10% |
| no_credibility | 62 | 61.3% | 57.1% | 0.616 | 60.9% | 52.6% | 70.0% | 0.278 | 0.013 | 0.687 | 0.239 / 0.237 | b=8, c=3 | 68% | 76.2% | 2.34 | 11% |
