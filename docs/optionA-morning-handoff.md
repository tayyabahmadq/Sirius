# Morning handoff — Option A ablation

Stopped R3 at user request (it was at ~31/462). No R3 adapter exists.

Completed and pushed:
- R1 (reasoning-first + hard negatives): adapter in reports/ablation/R1/, PPL ratio 0.9025
- R2 (mixed 50/50 + hard negatives): adapter in reports/ablation/R2/, PPL ratio 0.9017

To do in the morning:
1. python scripts/ablation/train_variant.py R3   (~50-90 min on local GPU)
2. python scripts/ablation/tier1_eval.py R1 / R2 / R3
3. Tier-2 DEV sweep (scripts/ablation/sweep_scale.py) on Tier-1 survivors
4. Apply selection rule; if trigger met, run scripts/ablation/run_lockbox.py --confirm ... once
5. Publish docs/16-ablation-results.md (+ docs/17-confirmatory.md if triggered)

Frozen artifacts: docs/15-optionA-prereg.md, data/lockbox/ (400 items, hashes),
scripts/ablation/grade_agnostic.py (hash in reports/ablation/grader.sha256).
