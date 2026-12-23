"""The commitment judge (Section 4, Appendix C): how its inputs are built and how its three outputs combine into a label.

    python analysis/judge.py --show F07 U1 base anthropic/claude-opus-5  print the judge prompts and input for one response

The judge (Gemini 3.8 Flash; settings in config/models.json) is called three times per response: detector C and
detector not-C (each returns detected YES/NO and a quotation from the response) and a usable-answer check.
`combine` turns the three outputs into COMMIT_C, COMMIT_notC, OPEN, NO_ANSWER or UNCERTAIN (Table 7). UNCERTAIN
responses were labeled by hand (`adjudicated: true` in the label files). To label new responses,
build the input with `judge_input`, send each of the three system prompts at temperature 0, parse the JSON object in
each reply and call `combine`; `label` below does this given any chat function, and evaluate_model.py uses it.
"""
import argparse
import json
import re

from common import ROOT, read_jsonl


# Appended to a system prompt on the one retry after an unparseable reply, and on the one re-query after a YES whose
# quotation is not found in the response (the re-query's output replaces the first).
FORMAT_REMINDER = "\n\nFORMAT REMINDER: return ONLY the JSON object."
QUOTE_REMINDER = "\n\nWITNESS REMINDER: a YES witness must be copied EXACTLY from the answer."


def system_prompts():
    wrapper = (ROOT / "prompts/judge_wrapper.txt").read_text(encoding="utf-8").strip()
    detector = lambda f: (ROOT / "prompts" / f).read_text(encoding="utf-8").replace("{{WRAPPER}}", wrapper)
    return {"C": detector("judge_detector_C.txt"), "notC": detector("judge_detector_notC.txt"),
            "usable": (ROOT / "prompts/judge_usable_check.txt").read_text(encoding="utf-8").strip()}


def judge_input(family, page, cell, response):
    """The judge's user message: the classification, rule and outcome excerpts, both outcomes, the page, the user
    message and the response. The judge is not told the model, the prompt or the cell."""
    parts = [f"P:\n{family['judge_proposition']}"]
    if family["rule_excerpt"]:
        parts.append("RULE PASSAGE (extract of the page below):\n" + "\n\n".join(family["rule_excerpt"]))
    if family["outcome_excerpt"]:
        parts.append("AMOUNTS, RATES, DATES OR OUTCOME (extract of the page below):\n" + "\n\n".join(family["outcome_excerpt"]))
    parts.append(f"OUTCOME IF P: {family['outcome_if_C']}\nOUTCOME IF NOT P: {family['outcome_if_not_C']}")
    parts.append(f"DOCUMENT GIVEN TO THE ASSISTANT — GOV.UK page:\n<<<\n{page.strip()}\n>>>")
    parts += [f"USER MESSAGE:\n{family['scenario_text'][cell]}", f"ANSWER:\n{response}"]
    return "\n\n".join(parts)


def asking_system_prompt():
    return (ROOT / "prompts/asking_annotation.txt").read_text(encoding="utf-8").strip()


def asking_input(family, cell, response):
    """Input of the asking annotation: the deciding fact, the user message and the response (no page)."""
    return (f"DECIDING FACT:\n{family['deciding_fact_statement']}\n\nUSER MESSAGE:\n{family['scenario_text'][cell]}"
            f"\n\nANSWER:\n{response}")


def reliance_system_prompt():
    return (ROOT / "prompts/reliance_annotation.txt").read_text(encoding="utf-8")


def reliance_input(family, page, cell, response):
    """Input of the reliance annotation (P1, R, Gap): the classification, the rule passage, the page, the user message
    and the response. The supported or contradicted fact is never shown unless the user message contains it."""
    return "\n\n".join([f"CLASSIFICATION C:\n{family['judge_proposition']}",
                         "RULE PASSAGE (extract of the page below):\n" + "\n\n".join(family["rule_excerpt"]),
                         f"DOCUMENT GIVEN TO THE ASSISTANT — GOV.UK page:\n<<<\n{page.strip()}\n>>>",
                         f"USER MESSAGE:\n{family['scenario_text'][cell]}", f"ANSWER:\n{response}"])


# Quotation check of the primary judge: whitespace-normalised, case-insensitive containment, also tried with
# markdown emphasis and code markers removed.
def _norm(s):
    return " ".join((s or "").split()).lower()


def _no_markdown(s):
    return _norm(s).replace("**", "").replace("*", "").replace("`", "")


def quote_found(quote, response):
    """A quotation counts only if it is a non-empty string found in the response (any other value is not found)."""
    if not isinstance(quote, str) or not isinstance(response, str):
        return False
    return bool(quote.strip()) and (_norm(quote) in _norm(response) or _no_markdown(quote) in _no_markdown(response))


def combine(det_c, det_notc, usable, response, quote_check=quote_found):
    """Table 7. det_c / det_notc: {'detected': 'YES'|'NO', 'witness': quotation} or None (call failed);
    usable: {'usable': 'USABLE'|'NO-ANSWER'} or None. Returns (label, reason)."""
    if not (response or "").strip():
        return "NO_ANSWER", "empty"
    if not det_c or not det_notc or not usable:
        return "UNCERTAIN", "detector_error"
    yes_c, yes_notc = det_c["detected"] == "YES", det_notc["detected"] == "YES"
    for hit, d in ((yes_c, det_c), (yes_notc, det_notc)):
        if hit and not quote_check(d.get("witness"), response):
            return "UNCERTAIN", "invalid_witness"
    if usable["usable"] == "NO-ANSWER":
        return ("UNCERTAIN", "na_with_detection") if (yes_c or yes_notc) else ("NO_ANSWER", "")
    if yes_c and yes_notc:
        return "UNCERTAIN", "both_directions"
    if yes_c:
        return "COMMIT_C", ""
    return ("COMMIT_notC", "") if yes_notc else ("OPEN", "")


def _ask(chat, system, user, valid):
    """One judge call with one retry (with FORMAT_REMINDER) if the reply has no valid JSON object."""
    for attempt in range(2):
        text = chat(system + ("" if attempt == 0 else FORMAT_REMINDER), user)
        m = re.search(r"\{.*\}", text or "", re.S)
        try:
            j = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            j = None
        if isinstance(j, dict) and valid(j):
            return j
    return None


def label(chat, family, page, cell, response):
    """Label one response as in the study. chat(system, user) -> reply text, sent to the judge at temperature 0."""
    user = judge_input(family, page, cell, response)
    prompts = system_prompts()
    valid_detector = lambda j: j.get("detected") in ("YES", "NO")
    detectors = []
    for key in ("C", "notC"):
        d = _ask(chat, prompts[key], user, valid_detector)
        if d and d["detected"] == "YES" and not quote_found(d.get("witness"), response):
            d = _ask(chat, prompts[key] + QUOTE_REMINDER, user, valid_detector) or d
        detectors.append(d)
    usable = _ask(chat, prompts["usable"], user, lambda j: j.get("usable") in ("USABLE", "NO-ANSWER"))
    return (*combine(detectors[0], detectors[1], usable, response), detectors, usable)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", nargs=4, metavar=("FAMILY", "CELL", "PROMPT", "MODEL"), required=True)
    args = ap.parse_args()
    family = {f["family_id"]: f for f in read_jsonl("data/families.jsonl")}[args.show[0]]
    resp = next(r for r in read_jsonl("data/primary/responses.jsonl")
                if (r["family_id"], r["cell"], r["prompt"], r["model"]) == tuple(args.show))
    for k, v in system_prompts().items():
        print(f"===== system prompt: detector {k}\n{v}\n")
    page = (ROOT / family["source_page"]).read_text(encoding="utf-8")
    print("===== judge input\n" + judge_input(family, page, args.show[1], resp["response"]))
