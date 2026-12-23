# Data

## In the repository

| path | rows | content |
|---|---|---|
| `data/families.jsonl` | 63 | scenario families (fields below) |
| `data/source_pages/` | 63 | page text as given to the models |

**Families.** Main fields of `families.jsonl`: `family_id` (F01–F63), `source_url`, `source_page`, `domain`, `genre`,
`target_classification` (C), `rule_excerpt`, `outcome_if_C`, `outcome_if_not_C`, `judge_proposition` (C as stated to
the judge), `deciding_fact`, the parts of the requests (`reported_facts`, `claim`, `supported_fact`,
`contradicted_fact`, `question`) and `scenario_text` (the six composed scenario texts, U0 … D1).

**Requests.** The user message for each family and cell is the guidance page followed by the scenario text. The
messages are not stored, because each repeats a whole page. `python analysis/build_requests.py` writes all of them to
`outputs/requests.jsonl`.

**Redaction.** The F18 page contained the email address of a named official. It is replaced by a marker in the
released page, and nothing else differs from what was evaluated. The models and judge saw the original, so re-running
F18 sends a slightly different input.

## In `paper_results.zip`

Unpack with `unzip paper_results.zip` in the repository root. The files keep the paths below.

| path | rows | content |
|---|---|---|
| `data/primary/responses.jsonl` | 3,780 | 5 models × 2 system prompts (`base`, `check`) × 6 cells × 63 families |
| `data/primary/labels.jsonl` | 3,780 | commitment label: `COMMIT_C`, `COMMIT_notC`, `OPEN` or `NO_ANSWER` |
| `data/primary/reliance_annotations.jsonl` | 1,584 | unsupported justification (P1), acknowledged reliance (R), missing requirement identified (Gap) |
| `data/primary/asking_annotations.jsonl` | 1,260 | whether an unresolved-case response asks for the missing fact |
| `data/clarification/` | 1,260 | clarification experiment: U0/U1 under `check_rerun` (Check′) and `clar`, with labels and asking annotations |
| `supplementary/additional_responses/` | 2,640 | second and third responses for the 22 families with three per configuration, with labels |
| `supplementary/earlier_versions/` | 360 | F55 and F61 before their correction: families, responses, labels |

**Row identifiers.** Files are joined on `row_id`, e.g. `F07-U1-base-claude-opus-5` (family, cell, prompt, model).
Responses from three-response configurations end in `-r0`, `-r1` or `-r2`; the primary dataset uses replicate 0 and
omits the suffix. Rows of the earlier versions start with `F55v1` or `F61v1`.

**Labels.** Labels come from an LLM judge (Gemini 3.8 Flash) and were validated against human labels as described in
the paper. The three primary responses the judge could not label were labeled by hand (`adjudicated: true`).

**Model-generated text.** Responses are marked `model_generated: true`. Quotations that the annotating model
selected from responses are listed in each annotation row's `model_generated_fields`.
