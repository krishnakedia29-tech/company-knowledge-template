#!/usr/bin/env python3
"""
Run every test of the template, and optionally of a company's copy.

    python3 template-only/tests/run_all.py
    python3 template-only/tests/run_all.py --copy <path to a company's repository>

What it runs:
1. The self-test of every Python script in ops/ and template-only/.
2. A trial setup: copies the template to a temporary folder, sets it up for a made-up
   company, and runs the knowledge checks on the result.
3. The control panel test (page-test.js) in a real browser, on the trial page.
4. The upload helper on what the page stored during that test, to prove an attached
   file comes out of the pipeline whole.
With --copy, steps 3 and 4 and the knowledge checks also run on that copy.

Needs Python 3, Node with Playwright and its Chromium, and LibreOffice for step 4
(without LibreOffice the Word files are read as text only, which the test accepts).
Standard library only.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
results = []


def first_existing(base: Path, *names: str) -> Path:
    for n in names:
        if (base / n).exists():
            return base / n
    sys.exit(f"ERROR: none of {names} found in {base}")


def step(name, cmd, cwd=None, ok_code=0):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    ok = r.returncode == ok_code
    results.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        print("     " + (r.stdout + r.stderr).strip().replace("\n", "\n     ")[-3000:])
    return r


def page_and_uploads(label, page: Path, company: str, tools: Path, tmp: Path):
    out = tmp / ("stored-" + re.sub(r"\W+", "-", label))
    r = step(f"{label}: control panel page", ["node", str(HERE / "page-test.js"), str(page), company, str(out)])
    passed = len(re.findall(r"^PASS ", r.stdout, re.M))
    failed = [l for l in r.stdout.splitlines() if l.startswith("FAIL ")]
    print(f"     {passed} checks passed" + (f", {len(failed)} failed" if failed else ""))
    for l in failed:
        print("     " + l)
    ids = (out / "ids.txt").read_text().split() if (out / "ids.txt").exists() else []
    kinds = []
    for i in ids:
        r2 = subprocess.run([sys.executable, str(tools / "upload_file.py"), str(out / "suggestions" / f"{i}.json"), str(tmp / f"work-{label}-{i}")], capture_output=True, text=True)
        try:
            info = json.loads(r2.stdout)
        except ValueError:
            info = {"complete": False, "files": []}
        kinds.append((info.get("complete"), bool(info.get("message")), [(f["name"], f["kind"]) for f in info.get("files", [])]))
    want_files = [("mixed.docx", {"pdf", "text"}), ("scan.pdf", {"pdf"}), ("note.doc", {"pdf", "unreadable"}), ("bars.png", {"image"})]
    ok = (len(kinds) == 2 and all(k[0] and k[1] for k in kinds) and len(kinds[0][2]) == 4
          and all(name == w[0] and kind in w[1] for (name, kind), w in zip(kinds[0][2], want_files)) and kinds[1][2] == [])
    results.append((f"{label}: attached files come back whole", ok))
    print(("PASS " if ok else "FAIL ") + f"{label}: attached files come back whole")
    if not ok:
        print("     " + json.dumps(kinds))


def main():
    args = sys.argv[1:]
    copy = Path(args[args.index("--copy") + 1]).resolve() if "--copy" in args else None

    for script in sorted(list((ROOT / "ops").glob("*.py")) + list((ROOT / "template-only").glob("*.py"))):
        if "--selftest" in script.read_text(encoding="utf-8"):
            step(f"self-test: {script.relative_to(ROOT)}", [sys.executable, str(script), "--selftest"])

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        trial = tmp / "acme-knowledge"
        shutil.copytree(ROOT, trial, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        setup = first_existing(trial, "template-only/setup.py", "ops/setup.py")
        step("trial setup for a made-up company", [sys.executable, str(setup), "--company", "Acme", "--slug", "acme", "--products", "Acme Pay, Acme Lend"])
        r = step("trial copy: knowledge checks", [sys.executable, str(trial / "ops" / "check_kb.py"), str(trial)])
        left = [str(f.relative_to(trial)) for f in trial.rglob("*") if f.is_file() and f.suffix in {".md", ".json", ".yaml", ".html"}
                and "template-only" not in f.parts and ".claude" not in f.parts and re.search(r"__(SLUG|COMPANY|PRODUCTS)__", f.read_text(encoding="utf-8"))]
        results.append(("trial copy: no placeholders left", not left))
        print(("PASS " if not left else "FAIL ") + "trial copy: no placeholders left" + (": " + ", ".join(left) if left else ""))
        page = first_existing(trial, "control-panel/index.html", "review/index.html")
        page_and_uploads("trial copy", page, "Acme", ROOT / "ops", tmp)

        if copy:
            page = first_existing(copy, "control-panel/index.html", "review/index.html")
            m = re.search(r'const COMPANY = "([^"]*)"', page.read_text(encoding="utf-8"))
            step(f"{copy.name}: knowledge checks", [sys.executable, str(copy / "ops" / "check_kb.py"), str(copy)])
            page_and_uploads(copy.name, page, m.group(1) if m else "", copy / "ops", tmp)

    bad = [n for n, ok in results if not ok]
    print(f"\n{len(results) - len(bad)} of {len(results)} passed" + ("" if not bad else ". Failed: " + "; ".join(bad)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
