#!/usr/bin/env python3
"""Tier-1 gates for one ablation variant (prereg docs/15-optionA-prereg.md).

Merges the saved adapter, creates an Ollama tag, runs suite34 with the
format-agnostic grader, checks label parse rate on raw answers, and reports
dual PPL from the training log.
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.abspath(".")
sys.path.insert(0, os.path.join(ROOT, "scripts", "ablation"))
import grade_agnostic as G


def sh(cmd):
    print("$", cmd, flush=True)
    r = subprocess.run(cmd, shell=True, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit(f"FAILED rc={r.returncode}: {cmd}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=["R1", "R2", "R3"])
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args()
    v = args.variant
    adapter = os.path.join(ROOT, "reports", "ablation", v)
    merged = os.path.join(ROOT, "artifacts", "ablation", f"{v}_merged")
    tag = f"sirius-{v.lower()}"
    os.makedirs(os.path.dirname(merged), exist_ok=True)

    if not os.path.isdir(merged):
        sh(f'python scripts/10_remerge_scaled.py --adapter "{adapter}" '
           f'--scale {args.scale} --out "{merged}"')
    mf = os.path.join(ROOT, "artifacts", "ablation", f"Modelfile.{v}")
    f16 = os.path.join(ROOT, "artifacts", "ablation", f"{v}.f16.gguf")
    q6 = os.path.join(ROOT, "artifacts", "ablation", f"{v}_Q6_K.gguf")
    quant = os.path.join(ROOT, ".tools", "llama-cpu", "llama-quantize.exe")
    if not os.path.isfile(f16):
        sh(f'python convert_hf_to_gguf.py "{merged}" --outfile "{f16}" --outtype f16')
    if not os.path.isfile(q6):
        sh(f'"{quant}" "{f16}" "{q6}" Q6_K')
    with open(mf, "w", encoding="utf-8") as f:
        f.write(f"FROM {q6}\n\nPARAMETER temperature 0.2\n"
                "PARAMETER num_predict 240\n"
                "SYSTEM You are a security auditor assistant. Answer concisely, "
                "technically, and name the exact issue.\n")
    sh(f'ollama create {tag} -f "{mf}"')

    outdir = os.path.join(ROOT, "reports", "ablation", v, "suite34")
    sh(f'python scripts/04_sirius_baseline.py --model {tag} --full --outdir "{outdir}"')

    import glob
    rep = sorted(glob.glob(os.path.join(outdir, f"baseline_{tag}_*.json")))[-1]
    data = json.load(open(rep, encoding="utf-8"))
    parsed = 0
    total = 0
    for cap in data["capabilities"].values():
        for it in cap["items"]:
            total += 1
            parsed += G.extract_label(it.get("answer", "")) is not None

    log = json.load(open(os.path.join(ROOT, "reports", "ablation", v,
                                      "train_log.json"), encoding="utf-8"))
    res = {
        "variant": v, "scale": args.scale,
        "overall": data["overall_mean"],
        "capabilities": {k: b["mean_score"] for k, b in data["capabilities"].items()},
        "label_parse_rate": round(parsed / max(1, total), 4),
        "dual_ppl_ratio": log.get("ppl_ratio"),
        "tier1": {},
    }
    res["tier1"]["ppl"] = (res["dual_ppl_ratio"] is not None and
                           res["dual_ppl_ratio"] <= 1.05)
    res["tier1"]["suite34"] = res["overall"] >= 0.75
    stock = {"code_vuln_scan": 0.700, "web_config_checks": 0.688,
             "dependency_cve": 0.875, "load_runtime": 0.750}
    res["tier1"]["no_cap_collapse"] = all(
        res["capabilities"].get(k, 0) >= base - 0.10
        for k, base in stock.items())
    res["tier1"]["parse"] = res["label_parse_rate"] >= 0.99
    res["tier1"]["all"] = all(res["tier1"][k]
                              for k in ["ppl", "suite34", "no_cap_collapse", "parse"])
    os.makedirs(os.path.join(ROOT, "reports", "ablation", v), exist_ok=True)
    with open(os.path.join(ROOT, "reports", "ablation", v, "tier1.json"),
              "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2), flush=True)


if __name__ == "__main__":
    main()
