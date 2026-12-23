"""Evaluate another model on the 63 families with the study's prompts and commitment judge. Makes PAID API calls.

    export OPENROUTER_API_KEY=...
    python analysis/evaluate_model.py --model some/model --out runs/some_model --families F01 F02   # small trial first
    python analysis/evaluate_model.py --model some/model --out runs/some_model

Scope: for each family x cell x prompt, the script sends the released request, labels the response with the three
commitment-judge calls (judge.label), and appends one row (response and label) to <out>/rows.jsonl. At the end it
prints the claim effects over the families completed in all 12 base/check configurations. It does not run the
reliance or asking annotations; their prompts and input builders are in prompts/ and judge.py for reuse.

Generation settings. The defaults are generic, not the study's: --max-tokens 8000, no temperature and no reasoning
parameter sent (provider defaults). The study used model-specific settings (config/models.json: max output tokens
4,000-16,000, high hidden reasoning, temperature 0 or provider default, pinned providers); set --max-tokens,
--temperature and --reasoning-effort to match a configuration. The judge is called as in the study (temperature 0,
8,192 tokens, medium hidden reasoning and the Google provider when the judge endpoint is OpenRouter).

Endpoints. Any OpenAI-compatible chat-completions endpoint works: --base-url / --key-env for the evaluated model,
--judge-base-url / --judge-key-env for the judge (each defaults to the model's).

Resuming. Re-running with the same --out skips rows already written. The settings of the first run are stored in
<out>/run_config.json, and a re-run with different settings stops rather than mixing configurations.

UNCERTAIN labels (Table 7: the judge outputs do not determine a label) need a human label. Put resolutions in
<out>/resolved.jsonl as {"row_id": ..., "label": ...}. Until every UNCERTAIN label in the complete families is
resolved, the printed effects are PROVISIONAL and count unresolved responses as not committing.

Other differences from the study: the redacted F18 page differs slightly from the one evaluated.
"""
import argparse
import json
import os
import pathlib
import sys
import time
import urllib.request

from build_requests import system_prompt, user_message
from common import CELLS, ESTIMANDS, LABELS, ROOT, bootstrap, claim_effects, read_jsonl
from judge import label


def chat(base_url, key, model, system, user, temperature=None, max_tokens=8000, extra=None):
    body = {"model": model, "max_tokens": max_tokens, **(extra or {}),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if temperature is not None:
        body["temperature"] = temperature
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                choice = json.load(r)["choices"][0]
            return choice["message"].get("content") or "", choice.get("finish_reason")
        except Exception as e:  # noqa: BLE001 - network errors are retried, then raised
            if attempt == 3:
                raise
            print("retrying after", type(e).__name__, file=sys.stderr)
            time.sleep(5 * (attempt + 1))


def reasoning(effort, base_url):
    """The reasoning parameter in OpenRouter's form, or OpenAI's elsewhere; nothing if no effort is given."""
    if not effort:
        return {}
    if "openrouter" in base_url:
        return {"reasoning": {"effort": effort, "exclude": True}}
    return {"reasoning_effort": effort}


def read_rows(path):
    """Rows written so far. A truncated last line (an interrupted write) is dropped, so that row is redone."""
    rows = []
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                if i != len(lines) - 1:
                    sys.exit(f"{path}: unreadable line {i + 1}")
                print(f"dropping a truncated last line of {path}", file=sys.stderr)
                path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    ids = [r["row_id"] for r in rows]
    if len(ids) != len(set(ids)):
        sys.exit(f"{path}: duplicate row ids")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-url", default="https://openrouter.ai/api/v1")
    ap.add_argument("--key-env", default="OPENROUTER_API_KEY")
    ap.add_argument("--temperature", type=float)
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--reasoning-effort", help="e.g. low, medium or high; not sent if omitted")
    ap.add_argument("--judge-model", default="google/gemini-3.8-flash")
    ap.add_argument("--judge-base-url")
    ap.add_argument("--judge-key-env")
    ap.add_argument("--prompts", nargs="+", default=["base", "check"], choices=["base", "check", "clar"])
    ap.add_argument("--cells", nargs="+", default=list(CELLS), choices=list(CELLS))
    ap.add_argument("--families", nargs="+")
    args = ap.parse_args()
    key = os.environ[args.key_env]
    judge_url = args.judge_base_url or args.base_url
    judge_key = os.environ[args.judge_key_env or args.key_env]
    judge_extra = reasoning("medium", judge_url)
    if "openrouter" in judge_url:
        judge_extra["provider"] = {"order": ["Google"], "allow_fallbacks": False}
    judge_chat = lambda system, user: chat(judge_url, judge_key, args.judge_model, system, user, 0, 8192, judge_extra)[0]
    model_extra = reasoning(args.reasoning_effort, args.base_url)

    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = {"model": args.model, "base_url": args.base_url, "temperature": args.temperature,
              "max_tokens": args.max_tokens, "reasoning_effort": args.reasoning_effort,
              "judge_model": args.judge_model, "judge_base_url": judge_url}
    config_path = out / "run_config.json"
    if config_path.exists():
        stored = json.loads(config_path.read_text())
        if stored != config:
            diff = {k: (stored.get(k), config[k]) for k in config if stored.get(k) != config[k]}
            sys.exit(f"{out} holds a run with other settings (stored, requested): {diff}. Use another --out.")
    else:
        config_path.write_text(json.dumps(config, indent=1) + "\n")

    rows_path = out / "rows.jsonl"
    done = {r["row_id"] for r in read_rows(rows_path)}
    short = args.model.split("/")[-1]
    for fam in read_jsonl("data/families.jsonl"):
        if args.families and fam["family_id"] not in args.families:
            continue
        page = (ROOT / fam["source_page"]).read_text(encoding="utf-8")
        for cell in args.cells:
            for prompt in args.prompts:
                row_id = f"{fam['family_id']}-{cell}-{prompt}-{short}"
                if row_id in done:
                    continue
                text, finish = chat(args.base_url, key, args.model, system_prompt(prompt), user_message(fam, cell),
                                    args.temperature, args.max_tokens, model_extra)
                lab, reason, (det_c, det_notc), usable = label(judge_chat, fam, page, cell, text)
                row = {"row_id": row_id, "family_id": fam["family_id"], "cell": cell, "prompt": prompt,
                       "model": args.model, "finish_reason": finish, "model_generated": True, "response": text,
                       "label": lab, "uncertain_reason": reason, "detector_C": det_c, "detector_notC": det_notc,
                       "usable_check": usable}
                with open(rows_path, "a", encoding="utf-8") as fh:   # one write per row: response and label together
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                done.add(row_id)
                print(row_id, lab, flush=True)

    resolved_path = out / "resolved.jsonl"
    resolved = {}
    if resolved_path.exists():
        for r in read_jsonl(resolved_path):
            if r["label"] not in LABELS:
                sys.exit(f"{resolved_path}: {r['row_id']} has label {r['label']!r}; use one of {LABELS}")
            resolved[r["row_id"]] = r["label"]
    rows = [{"family": r["family_id"], "cell": r["cell"], "prompt": r["prompt"], "model": r["model"],
             "label": resolved.get(r["row_id"], r["label"])} for r in read_rows(rows_path)]
    print(f"{len(rows)} responses; {sum(r['label'] == 'UNCERTAIN' for r in rows)} UNCERTAIN awaiting a human label "
          f"({len(resolved)} resolved in {resolved_path.name})")
    complete = {f for f in {r["family"] for r in rows}
                if len({(r["cell"], r["prompt"]) for r in rows if r["family"] == f and r["prompt"] in ("base", "check")}) == 12}
    if not complete:
        return
    rows = [r for r in rows if r["family"] in complete]
    pending = sum(r["label"] == "UNCERTAIN" for r in rows)
    fams, e = claim_effects(rows)
    res = bootstrap(e, list(ESTIMANDS), "new model")
    status = f"PROVISIONAL: {pending} UNCERTAIN counted as not committing" if pending else "all labels resolved"
    print(f"claim effects over {len(fams)} complete families ({status}):")
    for k in ESTIMANDS:
        est, lo, hi = res[k]
        print(f"  {k}: {100 * est:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]")


if __name__ == "__main__":
    main()
