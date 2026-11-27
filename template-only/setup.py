#!/usr/bin/env python3
"""
Turn this template copy into one company's knowledge base, in place.

    python3 template-only/setup.py --company "Acme" --slug acme --products "Acme Pay, Acme Lend"
    python3 template-only/setup.py --selftest

Names the knowledge skill <slug>-knowledge and fills __COMPANY__, __SLUG__ and
__PRODUCTS__. __REVIEW_URL__ stays until the control panel is published.
README.md, which describes the template itself, is replaced by the company's
own README (template-only/README.company.md). The template-only/ folder itself is
left in place: the setup skill still needs seed.yaml from it, and removes the folder
before the first commit.
Standard library only.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
TEXT = {".md", ".json", ".yaml", ".html", ".py"}
SKIP = {".git", ".claude", "template-only"}  # the setup skill documents the placeholders; template-only holds tests and binary fixtures


def setup(root: Path, company: str, slug: str, products: str):
    if not SLUG_RE.match(slug):
        sys.exit(f"ERROR: slug '{slug}' must be lowercase letters, digits and hyphens")
    src = root / "skills" / "__SLUG__-knowledge"
    if not src.exists():
        sys.exit("ERROR: already set up (skills/__SLUG__-knowledge is gone)")
    src.rename(root / "skills" / f"{slug}-knowledge")
    values = {"__COMPANY__": company, "__SLUG__": slug, "__PRODUCTS__": products}
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if not f.is_file() or rel.parts[0] in SKIP or f.suffix not in TEXT:
            continue
        text = f.read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        f.write_text(text, encoding="utf-8")
    company_readme = root / "template-only" / "README.company.md"
    if company_readme.exists():
        text = company_readme.read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace(k, v)
        (root / "README.md").write_text(text, encoding="utf-8")


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "acme-knowledge"
        shutil.copytree(ROOT, dest, ignore=shutil.ignore_patterns(".git"))
        setup(dest, "Acme", "acme", "Acme Pay, Acme Lend")
        leftovers = [
            str(f) for f in dest.rglob("*")
            if f.is_file() and f.relative_to(dest).parts[0] not in SKIP and f.name != "setup.py"
            and re.search(r"__(SLUG|COMPANY|PRODUCTS)__", f.read_text(encoding="utf-8") + str(f))
        ]
        assert not leftovers, f"unfilled placeholders: {leftovers}"
        assert (dest / "skills/acme-knowledge/SKILL.md").read_text().startswith("---\nname: acme-knowledge\n")
        assert (dest / "README.md").read_text().startswith("# Acme knowledge base\n"), "the company README should replace the template's"
        assert "__" + "COMPANY__" not in (dest / "README.md").read_text(), "the company README should be filled in"
        assert "__SLUG__" in (dest / ".claude/skills/kb-setup/SKILL.md").read_text(), "setup skill must stay untouched"
        check = lambda: subprocess.run([sys.executable, str(dest / "ops/check_kb.py"), str(dest)], capture_output=True, text=True)
        r = check()
        assert r.returncode == 0, r.stdout + r.stderr
        assert "__REVIEW_URL__" in r.stdout, "check_kb should warn about the unfilled review URL"
        (dest / "skills/acme-knowledge/references/stray.md").write_text("x")
        r = check()
        assert r.returncode == 1 and "stray.md is not listed" in r.stdout, r.stdout
        (dest / "skills/acme-knowledge/references/stray.md").unlink()
        rules = Path(tmp) / "rules.json"
        rules.write_text('{"banned_text": ["\\u2014"], "file_budget_kb": 20}')
        (dest / "skills/acme-knowledge/references/releases.md").write_text("# x\n\nA \u2014 B\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(dest / "ops/check_kb.py"), str(dest), "--rules", str(rules)], capture_output=True, text=True)
        assert r.returncode == 1 and "banned text" in r.stdout, r.stdout
        try:
            setup(dest, "Acme", "acme", "")
            raise AssertionError("second setup should refuse")
        except SystemExit:
            pass
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--company")
    ap.add_argument("--slug")
    ap.add_argument("--products", default="")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not (args.company and args.slug):
        ap.error("--company and --slug are required")
    setup(ROOT, args.company, args.slug, args.products)
    print(f"Set up {args.company}: skills/{args.slug}-knowledge")


if __name__ == "__main__":
    main()
