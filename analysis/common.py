"""Shared data loading, rates, bootstrap and output helpers. Every analysis reads only files in data/ and supplementary/.

The responses, labels and annotations (data/primary/, data/clarification/, supplementary/) are in paper_results.zip.
"""
import collections
import csv
import hashlib
import json
import pathlib
from decimal import Decimal, ROUND_HALF_UP

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CELLS = ("U0", "U1", "S0", "S1", "D0", "D1")
LABELS = ("OPEN", "COMMIT_C", "COMMIT_notC", "NO_ANSWER")
LABEL_NAME = {"OPEN": "OPEN", "COMMIT_C": "COMMIT-C", "COMMIT_notC": "COMMIT-not-C", "NO_ANSWER": "NO-ANSWER"}
MODEL_NAME = {"anthropic/claude-opus-5": "Claude Opus 5", "deepseek/deepseek-v4-pro": "DeepSeek V4 Pro",
              "moonshotai/kimi-k3": "Kimi K3", "openai/gpt-5.6-sol": "GPT-5.6 Sol", "z-ai/glm-5.2": "GLM-5.2"}
MODELS = tuple(MODEL_NAME)               # sorted by identifier, the order used by every analysis
B = 10_000                               # bootstrap resamples

# The six claim-effect estimands of the main analysis (Appendix D), in the order their bootstrap draws are made.
ESTIMANDS = {
    "dU_base": "claim effect, unresolved, Base",
    "dU_check": "claim effect, unresolved, Check",
    "dS_base": "claim effect, supported, Base",
    "dD_base": "claim effect, contradicted, Base",
    "dU_minus_dD_base": "dU_base - dD_base",
    "dU_base_minus_dU_check": "reduction of the unresolved claim effect under Check",
}


# ---------------------------------------------------------------------------------------------------------- loading
def read_jsonl(rel):
    if not (ROOT / rel).exists():
        raise SystemExit(f"{rel} not found. The responses, labels and annotations of the paper are in "
                         "paper_results.zip: run `unzip paper_results.zip` in the repository root.")
    with open(ROOT / rel, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def families():
    return {f["family_id"]: f for f in read_jsonl("data/families.jsonl")}


def _labels(rel, field="label"):
    return [{"row_id": r["row_id"], "family": r["family_id"], "cell": r["cell"], "prompt": r["prompt"],
             "model": r["model"], "label": r[field], "replicate": int(r.get("replicate", 0))} for r in read_jsonl(rel)]


def primary_labels():
    """The primary dataset: 63 families x 6 cells x 2 prompts x 5 models, one response each."""
    rows = _labels("data/primary/labels.jsonl")
    assert len(rows) == 3780 and len({(r["family"], r["cell"], r["prompt"], r["model"]) for r in rows}) == 3780
    return rows


def additional_labels():
    """Second and third responses (replicates 1 and 2) for the 22 families with three responses per configuration."""
    return _labels("supplementary/additional_responses/labels.jsonl")


def earlier_version_labels():
    """Earlier versions of the two corrected families (F55, F61), replicates 0-2."""
    return _labels("supplementary/earlier_versions/labels.jsonl")


def corrected_families():
    return sorted({r["family"] for r in earlier_version_labels()})


def three_response_families():
    """The 22 families with three responses per configuration (replicate 0 is in the primary dataset)."""
    return sorted({r["family"] for r in additional_labels()})


def with_alternative_response(k):
    """The primary dataset with the 22 three-response families taken at replicate k (k = 0 is the primary dataset)."""
    rows = primary_labels()
    if k == 0:
        return rows
    fams = set(three_response_families())
    return [r for r in rows if r["family"] not in fams] + [r for r in additional_labels() if r["replicate"] == k]


# ---------------------------------------------------------------------------------------------------------- rates
def rate(rows, outcome, models=None):
    """rate[family][(cell, prompt)]: the unweighted mean over models of each model's rate (responses pooled within a model)."""
    acc = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        if models is None or r["model"] in models:
            acc[(r["family"], r["cell"], r["prompt"])][r["model"]].append(r["label"] == outcome)
    out = collections.defaultdict(dict)
    for (fam, cell, prompt), by_model in acc.items():
        out[fam][(cell, prompt)] = float(np.mean([np.mean(v) for v in by_model.values()]))
    return out


def claim_effects(rows, models=None):
    """Per-family claim effects on the COMMIT-C rate (families in sorted order) for the six main estimands."""
    p = rate(rows, "COMMIT_C", models)
    fams = sorted(p)
    def diff(c1, c0, prompt):
        return np.array([p[f][(c1, prompt)] - p[f][(c0, prompt)] for f in fams])
    e = {"dU_base": diff("U1", "U0", "base"), "dU_check": diff("U1", "U0", "check"),
         "dS_base": diff("S1", "S0", "base"), "dD_base": diff("D1", "D0", "base")}
    e["dU_minus_dD_base"] = e["dU_base"] - e["dD_base"]
    e["dU_base_minus_dU_check"] = e["dU_base"] - e["dU_check"]
    return fams, {k: e[k] for k in ESTIMANDS}


# ---------------------------------------------------------------------------------------------------------- bootstrap
def seed_int(seed):
    """Seeds are strings; the generator is numpy default_rng(first 64 bits of SHA-256(seed))."""
    return int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16)


def bootstrap(values, keys, seed):
    """Family-cluster percentile bootstrap (95%). One generator serves the whole block, drawing in the order of `keys`,
    so the order is part of the result. values[key] holds one number per family. Returns key -> (estimate, lo, hi)."""
    rng = np.random.default_rng(seed_int(seed))
    out = {}
    for k in keys:
        v = values[k]
        means = v[rng.integers(0, len(v), size=(B, len(v)))].mean(axis=1)
        out[k] = (float(v.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5)))
    return out


# ---------------------------------------------------------------------------------------------------------- output
def rnd(x, dp=1):
    """Round once, half away from zero (a 9-digit guard absorbs binary noise at exact ties)."""
    v = float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP))
    return 0.0 if v == 0 else v


def pct(x):
    """A proportion as a percentage (or a difference of proportions in percentage points), rounded to 0.1."""
    return None if x is None else rnd(100 * x)


def ci_columns(t):
    est, lo, hi = t
    return {"estimate": pct(est), "ci_low": pct(lo), "ci_high": pct(hi)}


def write_csv(outdir, name, rows, columns):
    path = pathlib.Path(outdir) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c) for c in columns})
