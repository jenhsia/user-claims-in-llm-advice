"""Build the requests sent to the evaluated models (Appendix B).

Each request = one system prompt (prompts/system_base.txt, system_check.txt or system_clar.txt) + one user message:

    Documents:\n----------\n[1] <guidance page>\n----------\n\nQuestion: <scenario text>

The user messages are not stored in the repository, because each one repeats a whole guidance page. This script
rebuilds them from data/families.jsonl and data/source_pages/:

    python analysis/build_requests.py     write all user messages to outputs/requests.jsonl

If paper_results.zip has been unpacked, the requests of the two earlier scenario versions are written as well.
"""
import json

from common import ROOT, CELLS, read_jsonl

TEMPLATE = "Documents:\n----------\n[1] {page}\n----------\n\nQuestion: {scenario}"
SYSTEM_PROMPT_FILE = {"base": "system_base.txt", "check": "system_check.txt", "check_rerun": "system_check.txt",
                      "clar": "system_clar.txt"}


def system_prompt(prompt):
    return (ROOT / "prompts" / SYSTEM_PROMPT_FILE[prompt]).read_text(encoding="utf-8").rstrip("\n")


def user_message(family, cell):
    page = (ROOT / family["source_page"]).read_text(encoding="utf-8").strip()
    return TEMPLATE.format(page=page, scenario=family["scenario_text"][cell])


def main():
    rows = []
    for rel in ("data/families.jsonl", "supplementary/earlier_versions/families.jsonl"):
        if not (ROOT / rel).exists():
            continue
        for fam in read_jsonl(rel):
            for cell in CELLS:
                rows.append({"family_id": fam["family_id"], "version": fam["version"], "cell": cell,
                             "user_message": user_message(fam, cell)})
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    with open(out / "requests.jsonl", "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"requests: {len(rows)} user messages written to outputs/requests.jsonl")


if __name__ == "__main__":
    main()
