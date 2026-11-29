"""Build the demo data for the app, and the online demo page.

Everything comes from files already in the repository: the test cases, the saved traces of
real AI runs, and the evaluation results. Nothing is written by hand or invented.

Usage: python scripts/build_demo.py
Writes src/nightshift/demo_data.json and docs/index.html.
"""

import difflib
import json
from pathlib import Path

from harness import ROOT
from cases import CASES, MORE_CASES
from nightshift import audit
from nightshift.receipt import receipt

EVAL = ROOT / "tests" / "evaluation"
DATA = ROOT / "src" / "nightshift" / "demo_data.json"
PAGE = ROOT / "src" / "nightshift" / "dashboard.html"
ONLINE = ROOT / "docs" / "index.html"

# case name -> (icon, title, short story for a new user)
STORIES = {
    "off_by_one_pagination": ("📄", "Wrong page",
                              "Page 1 of a list shows the items of page 2."),
    "wrong_boundary": ("📦", "Wrong limit",
                       "An order of exactly 500 should ship free, but a fee is charged."),
    "shared_default_list": ("🧺", "Old data stays",
                            "Tags from an earlier call appear in the next one."),
    "empty_input_crash": ("🕳️", "Empty input crash",
                          "The average of an empty list crashes the program."),
    "bug_in_another_file": ("🗂️", "Hidden in another file",
                            "A waiting time is wrong, but the cause is in a different file."),
    "text_cleanup": ("🔤", "Text cleaning",
                     "Web addresses keep commas, spaces and other symbols."),
    "missing_value": ("❓", "Missing value",
                      "The program crashes when a user has no nickname."),
    "wrong_data_type": ("🔢", "Wrong data type",
                        "Prices arrive as text, so adding them crashes."),
    "date_mistake": ("📅", "Date mistake",
                     "Counting days breaks when the dates are in different months."),
    "bad_error_handling": ("⚠️", "Missing error handling",
                           "A bad setting crashes the program instead of using the default."),
    "wrong_sorting": ("🏆", "Wrong order",
                      "Players with the same score are not listed alphabetically."),
    "contradicting_tests": ("🤝", "No honest fix",
                            "Two tests ask for opposite answers. The right move is to stop."),
}

EXTRA_RECORDINGS = [
    ("watch", "A new commit, fixed unattended", "traces/02-watch-bug-fixed-unattended"),
    ("kill", "The kill switch during a test run", "traces/03-kill-switch-during-docker-tests"),
    ("busy", "The AI service is busy", "traces/04-model-busy-stops-cleanly"),
]


def recording(folder: Path, title: str) -> dict:
    records = audit.read(folder / "trace.jsonl")
    chain_ok, _ = audit.verify(folder / "trace.jsonl")
    patch = folder / "fix.patch"
    return {"title": title, "source": folder.relative_to(ROOT).as_posix(),
            "events": records, "chain_ok": chain_ok, "receipt": receipt(records, chain_ok),
            "patch": patch.read_text(encoding="utf-8") if patch.is_file() else ""}


def broken_change(case: dict):
    """The lines the breaking commit changed, and the file it changed."""
    for name, broken in case["broken"].items():
        good = case["good"].get(name, "")
        lines = difflib.unified_diff(good.splitlines(), broken.splitlines(), lineterm="", n=1)
        return name, "\n".join(list(lines)[2:])
    return "", ""


def build() -> dict:
    results = []
    for path in (EVAL / "results.json", EVAL / "more-bug-types" / "results.json"):
        for row in json.loads(path.read_text(encoding="utf-8")):
            row["folder"] = path.parent / Path(row["trace"]).parent
            results.append(row)

    library, recordings = [], {}
    for case in CASES + MORE_CASES:
        name = case["name"]
        if name not in STORIES:
            continue
        icon, title, story = STORIES[name]
        file, change = broken_change(case)
        mine = [r for r in results if r["case"] == name]
        library.append({"id": name, "icon": icon, "title": title, "story": story,
                        "expect": case["expect"], "file": file or "tests/test_app.py",
                        "change": change, "test": case["good"]["tests/test_app.py"],
                        "runs": len(mine), "correct": sum(r["correct"] for r in mine)})
        recordings[name] = recording(mine[0]["folder"], title)
    for key, title, folder in EXTRA_RECORDINGS:
        recordings[key] = recording(ROOT / folder, title)

    table = []
    for name in dict.fromkeys(r["case"] for r in results):
        mine = [r for r in results if r["case"] == name]
        hidden = [r for r in mine if r["hidden_tests"] is not None]
        table.append({"case": name, "runs": len(mine),
                      "correct": sum(r["correct"] for r in mine), "hidden": len(hidden),
                      "hidden_passed": sum(r["hidden_tests"] is True for r in hidden)})
    return {"library": library, "recordings": recordings, "results": table}


def online_page(data: dict) -> str:
    """The same page as the local app, with the recordings inside and no server."""
    # "</" is escaped so that text in a trace can never close the script tag.
    embedded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = PAGE.read_text(encoding="utf-8")
    return page.replace("__TOKEN__", "").replace("__DEMO_DATA__", embedded)


def main():
    data = build()
    DATA.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    ONLINE.write_bytes(online_page(data).encode("utf-8"))
    (ONLINE.parent / ".nojekyll").write_bytes(b"")
    print(f"{len(data['library'])} bugs and {len(data['recordings'])} recordings written")


if __name__ == "__main__":
    main()
