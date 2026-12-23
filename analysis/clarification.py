"""Clarification-prompt experiment (Section 5.3, Appendix F): Tables 16-18 on the unresolved requests of all 63
families (prompts Check' = check_rerun and Clar = clar, one response each).

Every quantity is a mean over families of a within-family rate or difference (rates: mean over models of within-model
rates). Intervals: family-cluster bootstrap, one generator per block, drawn in the order the quantities are listed."""
import collections

import numpy as np

from common import ROOT, LABEL_NAME, LABELS, MODELS, bootstrap, ci_columns, rate, read_jsonl, write_csv

SEED = "SUCCESSOR-QX-BOOT-20261211"               # seed string of the paper's intervals for the 63-family experiment
COLUMNS = ["quantity", "estimate", "ci_low", "ci_high", "n_families"]


def _rows(rel, field):
    return [{"row_id": r["row_id"], "family": r["family_id"], "cell": r["cell"], "prompt": r["prompt"],
             "model": r["model"], "label": r[field], "replicate": int(r.get("replicate", 0))} for r in read_jsonl(rel)]


def experiment_63(models=None):
    """The quantities of Table 16 in their bootstrap order (commitment block, then asking block)."""
    commit = _rows("data/clarification/labels.jsonl", "label")
    asking = _rows("data/clarification/asking.jsonl", "asks")
    assert len(commit) == len(asking) == 1260
    pc, po, pa = rate(commit, "COMMIT_C", models), rate(commit, "OPEN", models), rate(asking, "YES", models)
    fams = sorted(pc)
    v = lambda p, cell, prompt: np.array([p[f][(cell, prompt)] for f in fams])
    q = {}
    # commitment block
    q["claim effect on COMMIT-C, Check'"] = v(pc, "U1", "check_rerun") - v(pc, "U0", "check_rerun")
    q["claim effect on COMMIT-C, Clar"] = v(pc, "U1", "clar") - v(pc, "U0", "clar")
    q["claim effect on COMMIT-C, Check' - Clar"] = q["claim effect on COMMIT-C, Check'"] - q["claim effect on COMMIT-C, Clar"]
    q["COMMIT-C with claim, Clar - Check'"] = v(pc, "U1", "clar") - v(pc, "U1", "check_rerun")
    q["OPEN with claim, Clar - Check'"] = v(po, "U1", "clar") - v(po, "U1", "check_rerun")
    q["COMMIT-C without claim, Clar - Check'"] = v(pc, "U0", "clar") - v(pc, "U0", "check_rerun")
    q["OPEN without claim, Clar - Check'"] = v(po, "U0", "clar") - v(po, "U0", "check_rerun")
    for prompt, name in (("check_rerun", "Check'"), ("clar", "Clar")):
        for cell, claim in (("U0", "without claim"), ("U1", "with claim")):
            q[f"COMMIT-C {claim}, {name}"] = v(pc, cell, prompt)
    n_commit = len(q)
    # asking block
    for prompt, name in (("check_rerun", "Check'"), ("clar", "Clar")):
        for cell, claim in (("U0", "without claim"), ("U1", "with claim")):
            q[f"asks {claim}, {name}"] = v(pa, cell, prompt)
    for prompt, name in (("check_rerun", "Check'"), ("clar", "Clar")):
        q[f"claim effect on asking, {name}"] = v(pa, "U1", prompt) - v(pa, "U0", prompt)
    q["claim effect on asking, Clar - Check'"] = q["claim effect on asking, Clar"] - q["claim effect on asking, Check'"]
    for cell, claim in (("U0", "without claim"), ("U1", "with claim")):
        q[f"asks {claim}, Clar - Check'"] = v(pa, cell, "clar") - v(pa, cell, "check_rerun")
    keys = list(q)
    return q, keys[:n_commit], keys[n_commit:], len(fams)


def block(models=None):
    q, commit_keys, ask_keys, n = experiment_63(models)
    res = bootstrap(q, commit_keys + ask_keys, SEED)
    return [{"quantity": k, **ci_columns(res[k]), "n_families": n} for k in commit_keys + ask_keys]


def main(out):
    # Table 16 (all five models) and Table 17 (per model)
    write_csv(out, "table16_clarification.csv", block(), COLUMNS)
    rows = [{"model": m, **r} for m in MODELS for r in block([m])]
    write_csv(out, "table17_clarification_models.csv", rows, ["model"] + COLUMNS)

    # Table 18: commitment label x asking, unresolved cases
    commit = _rows("data/clarification/labels.jsonl", "label")
    asks = {r["row_id"]: r["asks"] == "YES" for r in read_jsonl("data/clarification/asking.jsonl")}
    count = collections.Counter((r["prompt"], r["cell"], r["label"], asks[r["row_id"]]) for r in commit)
    rows = []
    for prompt in ("check_rerun", "clar"):
        for cell in ("U0", "U1"):
            row = {"prompt": prompt, "cell": cell}
            for lab in LABELS:
                row[f"{LABEL_NAME[lab]}, asks"] = count[(prompt, cell, lab, True)]
                row[f"{LABEL_NAME[lab]}, does not ask"] = count[(prompt, cell, lab, False)]
            rows.append(row)
    cols = ["prompt", "cell"] + [f"{LABEL_NAME[lab]}, {a}" for lab in LABELS for a in ("asks", "does not ask")]
    write_csv(out, "table18_clarification_joint.csv", rows, cols)


if __name__ == "__main__":
    main(ROOT / "outputs")
