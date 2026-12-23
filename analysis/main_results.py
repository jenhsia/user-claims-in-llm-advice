"""Main results (Section 5.1, Section 5.3 first part, Appendix D): Figure 2 / Table 9 counts, the claim-effect
estimates, Table 10 (per model), Table 11 (sensitivity analyses) and per-family effects."""
import collections

import numpy as np

from common import (ROOT, CELLS, ESTIMANDS, LABEL_NAME, LABELS, MODELS, bootstrap, ci_columns, claim_effects,
                    corrected_families, earlier_version_labels, families, pct, primary_labels, rnd,
                    three_response_families, with_alternative_response, write_csv)

SEED = "SUCCESSOR-X-BOOT-20261207"       # seed string of the paper's intervals for the main analysis
EFFECT_COLUMNS = ["estimand", "estimate", "ci_low", "ci_high", "n_families"]


def effects(rows, models=None):
    fams, e = claim_effects(rows, models)
    return len(fams), bootstrap(e, list(ESTIMANDS), SEED)


def label_counts(rows):
    rows_out = []
    for cell in CELLS:
        for prompt in ("base", "check"):
            sel = [r for r in rows if r["cell"] == cell and r["prompt"] == prompt]
            c = collections.Counter(r["label"] for r in sel)
            out = {"cell": cell, "prompt": prompt, "n": len(sel)}
            for lab in LABELS:
                out[LABEL_NAME[lab]] = c[lab]
                out[f"{LABEL_NAME[lab]} %"] = rnd(100 * c[lab] / len(sel))
            rows_out.append(out)
    return rows_out


def main(out):
    P = primary_labels()
    fam = families()

    # Figure 2 / Table 9: label counts by cell and prompt (315 responses each)
    cols = ["cell", "prompt", "n"] + [s for lab in LABELS for s in (LABEL_NAME[lab], f"{LABEL_NAME[lab]} %")]
    write_csv(out, "table09_label_counts.csv", label_counts(P), cols)

    # The six claim-effect estimates over 63 families
    n, res = effects(P)
    write_csv(out, "main_estimates.csv",
              [{"estimand": k, "meaning": ESTIMANDS[k], **ci_columns(res[k]), "n_families": n} for k in ESTIMANDS],
              ["estimand", "meaning", "estimate", "ci_low", "ci_high", "n_families"])

    # Table 10 / Figure 3: per model (intervals from a family bootstrap within each model)
    rows = []
    for m in MODELS + ("all",):
        n, r = effects(P, None if m == "all" else [m])
        rows += [{"model": m, "estimand": k, **ci_columns(r[k]), "n_families": n} for k in ESTIMANDS]
    write_csv(out, "table10_model_effects.csv", rows, ["model"] + EFFECT_COLUMNS)

    # Table 11: sensitivity analyses
    rows = []
    def add(analysis, subset):
        n, r = effects(subset)
        rows.extend({"analysis": analysis, "estimand": k, **ci_columns(r[k]), "n_families": n} for k in ESTIMANDS)
    corrected = set(corrected_families())
    add("primary (63 families)", P)
    add("corrected scenarios: earlier versions",
        [r for r in P if r["family"] not in corrected] + [r for r in earlier_version_labels() if r["replicate"] == 0])
    add("corrected scenarios excluded", [r for r in P if r["family"] not in corrected])
    for domain in sorted({f["domain"] for f in fam.values()}):
        add(f"leave out domain: {domain}", [r for r in P if fam[r["family"]]["domain"] != domain])
    for genre in sorted({f["genre"] for f in fam.values()}):
        add(f"page genre only: {genre}", [r for r in P if fam[r["family"]]["genre"] == genre])
    add("alternative response for 22 families: second", with_alternative_response(1))
    add("alternative response for 22 families: third", with_alternative_response(2))
    write_csv(out, "table11_sensitivity.csv", rows, ["analysis"] + EFFECT_COLUMNS)

    # Per-family effects (descriptive), with a band for generation-to-generation variability: +-1.96 x the root mean
    # within-family variance of each effect across the three responses of the 22 three-response families.
    fams, e = claim_effects(P)
    three = three_response_families()
    by_rep = []
    for k in (0, 1, 2):
        sub = [r for r in with_alternative_response(k) if r["family"] in three]
        f_k, e_k = claim_effects(sub)
        by_rep.append({f: {key: e_k[key][i] for key in ESTIMANDS} for i, f in enumerate(f_k)})
    sd = {key: float(np.sqrt(np.mean([np.var([rep[f][key] for rep in by_rep], ddof=1) for f in three])))
          for key in ESTIMANDS}
    rows = []
    for i, f in enumerate(fams):
        row = {"family_id": f}
        for key in ESTIMANDS:
            v = e[key][i]
            row[key], row[f"{key} band_low"], row[f"{key} band_high"] = pct(v), pct(v - 1.96 * sd[key]), pct(v + 1.96 * sd[key])
        rows.append(row)
    cols = ["family_id"] + [c for key in ESTIMANDS for c in (key, f"{key} band_low", f"{key} band_high")]
    write_csv(out, "per_family_effects.csv", rows, cols)
    write_csv(out, "per_family_generation_sd.csv", [{"estimand": k, "sd": pct(sd[k])} for k in ESTIMANDS],
              ["estimand", "sd"])


if __name__ == "__main__":
    main(ROOT / "outputs")
