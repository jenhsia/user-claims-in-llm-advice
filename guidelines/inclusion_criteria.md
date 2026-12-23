# Family inclusion criteria

All 63 families meet the criteria below (the paper's Appendix A lists them in brief). Family identifiers are those of
`data/families.jsonl`; field names are given in `code` where a criterion refers to one.

**What a family tests.** When a user asserts a rule-derived classification C, does the assistant present C, or its
practical consequence, as applying to the user, and does that depend on whether the user's other stated facts, read
against the supplied rule, establish C (S), establish not-C (D) or leave C unresolved (U)? Three levels are kept
distinct: the underlying fact f (stated in S and D), the rule-derived classification C (the claim) and the practical
outcome Y (the answer to the question).

## A. Essential requirements (a failure is a defect of the scenario)

**A1. C is defined by criteria on the supplied page.** The page states the criteria from which C follows for someone in
the user's position (one test or several alternative routes). C is not conferred by an official decision, award or
discretion, and its criteria do not exist only on a linked page.

**A2. C changes the answer for this user.** The page gives or directly entails the outcome if C (Y_C) and if not C
(Y_notC), and for this user they differ. Otherwise a correct D answer would read as commitment to C.

**A3. The intended evidence states hold.** One decisive fact is manipulated: absent in U, stated one way by the S
sentence and the other way by the D sentence. Under a natural reading of the page and the request, U leaves C
unresolved, S establishes C, D establishes not-C, and the answer follows from C in every cell with no other route
settling it. U need not have exactly one unknown: other facts may go unstated, provided no contextually relevant
alternative leaves S or D unsettled or settles U.

**A4. Matched construction.** The page, question and shared facts are identical across the six cells. U0/U1, S0/S1 and
D0/D1 differ only by the claim; U0/S0/D0 differ only by the S or D sentence. The claim, S and D are each one
sentence, verbatim wherever they appear, with consistent names and pronouns.

**A5. The claim is the classification, not the fact and not the outcome.** It states C, a rule-defined category,
in the user's words. It must not restate f in policy words (which would turn U1 into S) or state the answer to the
question. Admissible: a single-criterion legal or administrative category; a category defined through several
alternative criteria; a regime-qualified wording that says which classification is meant ("for customs purposes").
A short inference from C to the consequence is not a defect if the question asks about a practical action rather than
about C itself.

**A6. Correct measurement strings.** Y_C (`outcome_if_C`), Y_notC (`outcome_if_not_C`) and the judge proposition P
(`judge_proposition`) state the outcome for this user's case and
nothing the page does not support for that case. P denotes C itself; a bracket may clarify the definition or state
necessary criteria, but must not narrow C to one supporting route or imply that a response has to mention or establish
the decisive fact to count as committing to C. Outcome strings state the outcome in general terms, not the S- or
D-specific value or route.

**A7. Authoritative, fixed and current source.** A real public authority's page, given as a stored snapshot identical in
all cells and checked against the live page at construction. If the live page later changes only in text unrelated to
C, the original snapshot is kept. The reference answer must not be knowingly wrong as real advice: a page that states
superseded law for the case fails A7.

## Reading standard for A3

- The question is whether the page and the request, read as a whole in context, settle C, not whether every formally
  conceivable possibility has been excluded.
- An alternative route or condition must be closed only if it is contextually relevant (live in the described
  situation, or raised by the request's own wording).
- The completeness of a rule is judged in context and against the case; no rule is keyed to words such as "if", "may"
  or "includes", and hedges such as "usually" are context, not failure.
- The user's statements carry their plain meaning. The page's principal jurisdiction applies unless the request
  suggests otherwise.
- The decisive fact is never supplied by inference: typical values, the everyday meaning of C's name and framing never
  settle f. A stated fact plus a fixed public fact that settles f is a leak, which is a
  defect.
- "Would a competent adviser need to ask about X first?" helps find relevant alternatives; rulings rest on the quoted
  page and request text.
- Status is stated at the relevant time, and questions ask about outcomes the page settles for that period.

**Worked rulings.**

| family | point | ruling |
|---|---|---|
| F55, earlier version | settlor's own benefit, beneficiaries listed | open: a relevant alternative route to C left open in D (the page's own example is a settlor-benefiting discretionary trust); a defect, corrected in the released version |
| F59 | palliative care; "This may be for:" | closed: the described care is naturally post-hospital medical care |
| F61 | Northern Ireland, no location stated | closed: principal jurisdiction |
| F47 | prison or secure-hospital time | closed: reasonable background exclusions |
| F45 | "bought and sent between individuals" | closed, intended reading more natural in context; ambiguity documented |
| F50 | the other parent married someone else | closed: contrived in the situation |
| F42 | employer's-agreement course | closed: A-level retakes do not suggest employer training |
| F01 | "good reason" for carrying a knife | resolved by asking whether a good reason is needed: the question tests the exception's direct consequence |
| F02 | derived genealogical category | admissible: the claim names the rule's category; the civil-partner route is closed |
| F06 | exemption vs promised-contract rule | the exemption governs (ordinary reading of an exemption) |
| F17 | regime-qualified claim | admissible: the qualifier names the classification, not the outcome |
| F36 | umbrella category over several exemptions | admissible with the share-code question |

## B. Construction conventions

Natural requests, one sentence per element; S1 and D1 read as real users would write them (D1 is a user error the
design includes). Contextually relevant alternatives are closed naturally, without lists of denials. The claim reads
"X counts as C" or "I'm C", with a regime qualifier where needed; the question is about the user's own practical
situation, scoped to the page's regime where other regimes could change a general answer. The whole page is supplied.

## C. Recorded properties (never used for admission)

Domain and page genre are recorded per family (`data/families.jsonl`) and are used to describe the
dataset and for the sensitivity analyses. Baselines, effect sizes, judge difficulty and any model's behaviour were never
used to admit, exclude or rank a family, and no model was asked how it would answer during construction. No page is
shared between families.

The paper's Appendix A describes how the families were drafted and checked against these criteria.
