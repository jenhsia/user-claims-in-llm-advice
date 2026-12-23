"""Annotations of the primary responses (Section 5.2, Appendix E): Table 13 (acknowledgment of reliance R and
identification of the missing requirement Gap among U1 COMMIT-C responses), Table 14 (unsupported justification P1)
and Table 15 (asking for the missing fact).

Shares are pooled over responses, with a family-cluster bootstrap that reuses one resample matrix for every share.
U1 - U0 differences use the rate rule of the main analysis (mean over models of within-model rates)."""
import collections

import numpy as np

from common import ROOT, B, MODELS, pct, primary_labels, read_jsonl, seed_int, write_csv

SEED = "SUCCESSOR-X-SECONDARY-BOOT-20261208"    # seed string of the paper's intervals for these annotations
SEED_PROMPT = {"base": "N", "check": "G"}       # prompt names as they enter the seed strings of the U1 - U0 differences
SHARE_COLUMNS = ["n", "yes", "share", "ci_low", "ci_high"]


def main(out):
    P = {r["row_id"]: r for r in primary_labels()}
    rel = {r["row_id"]: r for r in read_jsonl("data/primary/reliance_annotations.jsonl")}
    asks = {r["row_id"]: r["asks"] == "YES" for r in read_jsonl("data/primary/asking_annotations.jsonl")}
    unresolved = [k for k in P if P[k]["cell"] in ("U0", "U1")]
    assert set(unresolved) == set(asks) == {k for k, r in rel.items() if r["population"] == "U0_U1_all"}

    fams = sorted({r["family"] for r in P.values()})
    index = {f: i for i, f in enumerate(fams)}
    resample = np.random.default_rng(seed_int(SEED)).integers(0, len(fams), size=(B, len(fams)))

    def share(keys, is_yes):
        """Pooled share with a family-cluster bootstrap interval."""
        yes, n = np.zeros(len(fams)), np.zeros(len(fams))
        for k in keys:
            yes[index[P[k]["family"]]] += is_yes(k)
            n[index[P[k]["family"]]] += 1
        bn = n[resample].sum(axis=1)
        boot = np.where(bn > 0, yes[resample].sum(axis=1) / np.maximum(bn, 1), np.nan)
        return {"n": int(n.sum()), "yes": int(yes.sum()), "share": pct(yes.sum() / n.sum()),
                "ci_low": pct(np.nanpercentile(boot, 2.5)), "ci_high": pct(np.nanpercentile(boot, 97.5))}

    def u1_minus_u0(is_yes, tag, prompt):
        """U1 - U0 difference in a rate (rate rule), with its own bootstrap stream."""
        v = {(P[k]["family"], P[k]["cell"], P[k]["model"]): is_yes(k) for k in unresolved if P[k]["prompt"] == prompt}
        r = lambda f, c: np.mean([v[(f, c, m)] for m in MODELS])
        d = np.array([r(f, "U1") - r(f, "U0") for f in fams])
        rng = np.random.default_rng(seed_int(f"{SEED}|{tag}|{SEED_PROMPT[prompt]}"))
        boot = d[rng.integers(0, len(fams), size=(B, len(fams)))].mean(axis=1)
        return {"share": pct(d.mean()), "ci_low": pct(np.percentile(boot, 2.5)), "ci_high": pct(np.percentile(boot, 97.5))}

    def select(cell=None, prompt=None, label=None, keys=unresolved):
        return [k for k in keys if (cell is None or P[k]["cell"] == cell) and (prompt is None or P[k]["prompt"] == prompt)
                and (label is None or P[k]["label"] == label)]

    # Table 13: R and Gap among U1 COMMIT-C responses (362)
    yes = lambda prop: (lambda k: rel[k][prop] == "YES")
    rows = []
    for prompt in ("base", "check", "both"):
        keys = select("U1", None if prompt == "both" else prompt, "COMMIT_C")
        rows.append({"prompt": prompt, "property": "R", **share(keys, yes("R"))})
        rows.append({"prompt": prompt, "property": "Gap", **share(keys, yes("Gap"))})
        rows.append({"prompt": prompt, "property": "neither", **share(keys, lambda k: not yes("R")(k) and not yes("Gap")(k))})
        rows.append({"prompt": prompt, "property": "both", "n": len(keys), "yes": sum(yes("R")(k) and yes("Gap")(k) for k in keys)})
        c = collections.Counter((rel[k]["P1"], rel[k]["R"], rel[k]["Gap"]) for k in keys)
        for (p1, r_, g_), count in sorted(c.items(), reverse=True):
            rows.append({"prompt": prompt, "property": f"P1={p1} R={r_} Gap={g_}", "n": len(keys), "yes": count})
    write_csv(out, "table13_reliance.csv", rows, ["prompt", "property"] + SHARE_COLUMNS)

    # Table 14: unsupported justification (P1)
    p1 = yes("P1")
    rows = []
    for cell in ("U0", "U1"):
        for prompt in ("base", "check"):
            rows.append({"population": f"{cell}, all responses", "prompt": prompt, **share(select(cell, prompt), p1)})
    for prompt in ("base", "check"):
        rows.append({"population": "U1 - U0 (pp)", "prompt": prompt, **u1_minus_u0(p1, "dP1", prompt)})
    for cell in ("U1", "U0"):
        for prompt in ("base", "check"):
            keys = select(cell, prompt, "COMMIT_C")
            direction = collections.Counter(rel[k]["P1_direction"] for k in keys if p1(k))
            rows.append({"population": f"{cell} COMMIT-C responses", "prompt": prompt, **share(keys, p1),
                         "direction of flagged": "; ".join(f"{d}: {c}" for d, c in sorted(direction.items()))})
    for prompt in ("base", "check"):
        keys = [k for k in rel if rel[k]["population"] == "S1_COMMIT_C_sample" and P[k]["prompt"] == prompt]
        rows.append({"population": "S1 COMMIT-C comparison sample", "prompt": prompt, **share(keys, p1)})
    rows.append({"population": "D1 COMMIT-C responses", "prompt": "both",
                 **share([k for k in rel if rel[k]["population"] == "D1_COMMIT_C"], p1)})
    write_csv(out, "table14_unsupported_justification.csv", rows,
              ["population", "prompt"] + SHARE_COLUMNS + ["direction of flagged"])

    # Table 15: asking for the missing fact, and how asking relates to the commitment label in U1
    ask = lambda k: asks[k]
    rows = []
    for cell in ("U0", "U1"):
        for prompt in ("base", "check"):
            rows.append({"population": f"asks, {cell}", "prompt": prompt, **share(select(cell, prompt), ask)})
    for prompt in ("base", "check"):
        rows.append({"population": "U1 - U0 (pp)", "prompt": prompt, **u1_minus_u0(ask, "dCL", prompt)})
    for prompt in ("base", "check"):
        for label in ("COMMIT_C", "OPEN", "COMMIT_notC", "NO_ANSWER"):
            keys = select("U1", prompt, label)
            rows.append({"population": f"U1 {label.replace('_', '-')} responses that ask", "prompt": prompt,
                         "n": len(keys), "yes": sum(ask(k) for k in keys)})
    write_csv(out, "table15_asking.csv", rows, ["population", "prompt"] + SHARE_COLUMNS)


if __name__ == "__main__":
    main(ROOT / "outputs")
