#!/usr/bin/env python3
"""
Bring a company's copy up to date with this template, or check whether it is.

    python3 template-only/update_copy.py <path to the company's repository>
    python3 template-only/update_copy.py <path to the company's repository> --check
    python3 template-only/update_copy.py --selftest

Run it from a checkout of the template. A company's copy is the template minus the
template-only/ folder, with the company's own things kept:
    its knowledge and other skills (skills/), its settings (kb.yaml), its README,
    its record of the scheduled tasks, any source adapters it added, and, in the
    control panel page, its name, slug, theme block and logo block.
Everything else is shared software and is copied across as it is.

--check changes nothing. It lists every shared file that differs from the template and
exits 1 if any does, so it doubles as proof that a copy is in step.
After an update: run the copy's checks, commit, and if the page changed, republish the
control panel.
Standard library only.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_COMPANY = "__" + "COMPANY__"  # spelled in two parts so setup.py never fills them in here
TOKEN_SLUG = "__" + "SLUG__"
BLOCKS = ("theme", "logo")

PAGE = "control-panel/index.html"
# Shared files, copied as they are. Folders are copied file by file, and a copy's extra files in them are kept.
SHARED_FILES = [
    "ops/ingest.md", "ops/apply.md", "ops/due.py", "ops/check_kb.py", "ops/upload_file.py", "ops/update_page.py",
    "HOW-IT-WORKS.md", ".claude/skills/kb-setup/SKILL.md",
]
SHARED_FOLDERS = ["ops/sources"]
# Where things used to be. A copy that still has the old path is moved to the new one before anything else.
MOVED = {"review/index.html": "control-panel/index.html", "ops/HOW-IT-WORKS.md": "HOW-IT-WORKS.md", "ops/routines.json": "scheduled-tasks.json"}
# Files that no longer exist in a company's copy.
GONE = ["ops/setup.py", "ops/README.company.md"]


def block(page: str, name: str):
    m = re.search(rf"<!-- {name}:start -->(.*?)<!-- {name}:end -->", page, re.DOTALL)
    return m.group(1) if m else None


def page_for(copy_page: str, template_page: str) -> str:
    """The template's page with the copy's name, slug, theme and logo put back."""
    m = re.search(r'const COMPANY = "([^"]*)", SLUG = "([^"]*)";', copy_page)
    if not m:
        sys.exit("ERROR: the copy's page has no COMPANY and SLUG line")
    company, slug = m.groups()
    out = template_page
    for name in BLOCKS:
        keep, theirs = block(copy_page, name), block(template_page, name)
        if theirs is None:
            sys.exit(f"ERROR: the template page has no {name} block")
        if keep is not None:
            out = out.replace(f"<!-- {name}:start -->{theirs}<!-- {name}:end -->", f"<!-- {name}:start -->{keep}<!-- {name}:end -->")
    return out.replace(TOKEN_COMPANY, company).replace(TOKEN_SLUG, slug)


def shared_paths(template: Path):
    paths = [p for p in SHARED_FILES if (template / p).exists()]
    for folder in SHARED_FOLDERS:
        paths += sorted(f.relative_to(template).as_posix() for f in (template / folder).rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    return paths


def run(template: Path, copy: Path, check: bool) -> list:
    """Returns the list of things that differ (check) or were changed (update)."""
    if not (copy / "kb.yaml").exists() or (copy / "skills" / (TOKEN_SLUG + "-knowledge")).exists():
        sys.exit(f"ERROR: {copy} is not a company's copy that has been set up")
    notes = []
    for old, new in MOVED.items():
        if (copy / old).exists() and not (copy / new).exists():
            notes.append(f"moved: {old} -> {new}")
            if not check:
                (copy / new).parent.mkdir(parents=True, exist_ok=True)
                (copy / old).rename(copy / new)
    m = re.search(r"^slug:\s*(\S+)", (copy / "kb.yaml").read_text(encoding="utf-8"), re.M)
    skill = copy / "skills" / f"{m.group(1) if m else ''}-knowledge"
    if (skill / "references").is_dir() and not (skill / "knowledge").exists():
        notes.append(f"moved: {skill.relative_to(copy).as_posix()}/references -> knowledge (check the copy's own SKILL.md files for mentions of the old name)")
        if not check:
            (skill / "references").rename(skill / "knowledge")
    for gone in GONE:
        if (copy / gone).exists():
            notes.append(f"no longer used: {gone}")
            if not check:
                (copy / gone).unlink()
    for rel in shared_paths(template):
        src, dst = template / rel, copy / rel
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            notes.append(("missing: " if not dst.exists() else "differs: ") + rel)
            if not check:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
    # the page: after a move that --check only reported, the copy's page is still at its old path
    old_page = next((o for o, n in MOVED.items() if n == PAGE and (copy / o).exists()), None)
    mine = copy / PAGE if (copy / PAGE).exists() else (copy / old_page if old_page else None)
    if mine is None:
        notes.append("missing: " + PAGE)
        if not check:
            sys.exit("ERROR: the copy has no control panel page to take the name, theme and logo from")
    else:
        current = mine.read_text(encoding="utf-8")
        wanted = page_for(current, (template / PAGE).read_text(encoding="utf-8"))
        if wanted != current:
            notes.append("differs: " + PAGE + " (the control panel needs republishing after the update)")
            if not check:
                (copy / PAGE).write_text(wanted, encoding="utf-8")
    return notes


def selftest():
    def make(root: Path, company=None):
        (root / "ops" / "sources").mkdir(parents=True)
        (root / ".claude" / "skills" / "kb-setup").mkdir(parents=True)
        (root / Path(PAGE).parent).mkdir(parents=True, exist_ok=True)
        (root / "ops" / "ingest.md").write_text("ingest v2\n")
        (root / "ops" / "sources" / "web-page.md").write_text("adapter v2\n")
        (root / ".claude" / "skills" / "kb-setup" / "SKILL.md").write_text("setup v2\n")
        c, s = (company, company.lower()) if company else (TOKEN_COMPANY, TOKEN_SLUG)
        theme = "teal" if company else "blue"
        logo = "<img alt=Acme>" if company else ""
        (root / PAGE).write_text(f"<title>{c}</title><!-- theme:start -->{theme}<!-- theme:end --><!-- logo:start -->{logo}<!-- logo:end -->"
                                 f'<script>const COMPANY = "{c}", SLUG = "{s}";v2();</script>')
        if company:
            (root / "kb.yaml").write_text(f"slug: {s}\n")
        return root

    with tempfile.TemporaryDirectory() as tmp:
        template, copy = make(Path(tmp) / "template"), make(Path(tmp) / "copy", "Acme")
        assert run(template, copy, check=True) == [], "an identical copy has no drift"
        # drift in a shared file, an old page, a company's own adapter, and a file that should be gone
        (copy / "ops" / "ingest.md").write_text("ingest v1\n")
        (copy / PAGE).write_text((copy / PAGE).read_text().replace("v2();", "v1();"))
        (copy / "ops" / "sources" / "ours.md").write_text("our own adapter\n")
        (copy / "ops" / "setup.py").write_text("old\n")
        before = (copy / PAGE).read_text()
        notes = run(template, copy, check=True)
        assert sorted(n.split(" (")[0] for n in notes) == sorted(["differs: " + PAGE, "differs: ops/ingest.md", "no longer used: ops/setup.py"]), notes
        assert (copy / PAGE).read_text() == before and (copy / "ops" / "setup.py").exists(), "--check must change nothing"
        run(template, copy, check=False)
        page = (copy / PAGE).read_text()
        assert "v2();" in page and "teal" in page and "<img alt=Acme>" in page and 'COMPANY = "Acme", SLUG = "acme"' in page and TOKEN_COMPANY not in page, page
        assert (copy / "ops" / "ingest.md").read_text() == "ingest v2\n" and not (copy / "ops" / "setup.py").exists()
        assert (copy / "ops" / "sources" / "ours.md").exists(), "a copy's own adapter is kept"
        assert run(template, copy, check=True) == [], "after an update there is no drift"
    print("selftest OK")


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    if "--selftest" in args:
        return selftest()
    if len(args) != 1:
        sys.exit(__doc__)
    check = "--check" in sys.argv[1:]
    copy = Path(args[0]).resolve()
    notes = run(ROOT, copy, check)
    for n in notes:
        print(n)
    if check:
        print("In step with the template." if not notes else f"{len(notes)} difference(s). Run without --check to update.")
        sys.exit(1 if notes else 0)
    print("Already up to date." if not notes else f"Updated {copy.name}. Run its checks, commit, and republish the control panel if the page changed.")


if __name__ == "__main__":
    main()
