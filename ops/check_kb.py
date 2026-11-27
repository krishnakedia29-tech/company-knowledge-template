#!/usr/bin/env python3
"""
Checks the knowledge base before every commit. Exit code 1 means do not commit.

    python3 ops/check_kb.py [repo_root] [--rules rules.json]
    python3 ops/check_kb.py --selftest

Errors: a SKILL.md with bad frontmatter, a file listed in INDEX.md that does not
exist, a knowledge file missing from INDEX.md, an internal/ file not marked
internal, or any banned text.
Warnings: a knowledge file over the file budget, or an unfilled placeholder.

banned_text and file_budget_kb come from kb.yaml, or from --rules: a JSON file with
the control panel's rules, which take precedence.

Standard library only, so it runs anywhere Python 3 does.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KNOWLEDGE_DIR = "references"  # the folder inside skills/<slug>-knowledge/ that holds the knowledge files

PLACEHOLDER = re.compile(r"__(SLUG|COMPANY|PRODUCTS|REVIEW_URL)__")


def kb_setting(root: Path, key: str, default: str) -> str:
    # shortcut: reads top-level scalar keys only, which is all this script needs
    m = re.search(rf"^{key}:\s*(.+?)\s*(#.*)?$", (root / "kb.yaml").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else default


def read_frontmatter(skill_md: Path, errors: list) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        errors.append(f"{skill_md}: no YAML frontmatter")
        return {}
    fm = {}
    try:
        import yaml  # optional, more accurate when available

        fm = yaml.safe_load(m.group(1)) or {}
    except ImportError:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip().strip('"').strip("'")
    except Exception as e:  # yaml error
        errors.append(f"{skill_md}: frontmatter does not parse: {e}")
    return fm


def check_skills(root: Path, errors: list):
    for skill_md in sorted(root.glob("skills/*/SKILL.md")):
        fm = read_frontmatter(skill_md, errors)
        name = str(fm.get("name", "")).strip()
        desc = str(fm.get("description", "")).strip()
        if name != skill_md.parent.name:
            errors.append(f"{skill_md}: name '{name}' must match its folder '{skill_md.parent.name}'")
        if not desc:
            errors.append(f"{skill_md}: frontmatter has no description")
        if len(desc) > 1024:
            errors.append(f"{skill_md}: description is {len(desc)} characters (max 1024)")
        if "<" in desc or ">" in desc:
            errors.append(f"{skill_md}: description contains angle brackets")


def check_index(refs: Path, errors: list):
    index = refs / "INDEX.md"
    if not index.exists():
        errors.append(f"{index} is missing")
        return
    listed = {}
    for line in index.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*`([^`]+)`\s*\|(.*)\|\s*([^|]+?)\s*\|\s*$", line)
        if m:
            listed[m.group(1)] = m.group(3).lower()
    for rel, audience in listed.items():
        if not (refs / rel).exists():
            errors.append(f"INDEX.md lists {rel}, which does not exist")
        if rel.startswith("internal/") and audience != "internal":
            errors.append(f"INDEX.md: {rel} is under internal/ but marked '{audience}'")
    for f in sorted(refs.rglob("*.md")):
        rel = f.relative_to(refs).as_posix()
        if rel != "INDEX.md" and rel not in listed:
            errors.append(f"{rel} is not listed in INDEX.md")


def selftest():
    """Builds a tiny knowledge base in a temporary folder and checks that each rule catches what it should."""
    def run(root, *extra):
        r = subprocess.run([sys.executable, __file__, str(root), *extra], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        skill = root / "skills" / "acme-knowledge"
        refs = skill / KNOWLEDGE_DIR
        (refs / "internal").mkdir(parents=True)
        (root / "kb.yaml").write_text('company: Acme\nslug: acme\nfile_budget_kb: 1\nbanned_text: ["\\u2014"]\n', encoding="utf-8")
        (skill / "SKILL.md").write_text('---\nname: acme-knowledge\ndescription: "Facts about Acme."\n---\n# Acme\n', encoding="utf-8")
        index = "| File | Holds | Read when | Audience |\n|---|---|---|---|\n| `products.md` | Products | Always | customer-facing |\n| `internal/clients.md` | Clients | Accounts | internal |\n"
        (refs / "INDEX.md").write_text(index, encoding="utf-8")
        (refs / "products.md").write_text("# Products\n\n## Products\n\n- One.\n", encoding="utf-8")
        (refs / "internal" / "clients.md").write_text("# Clients\n", encoding="utf-8")

        code, out = run(root)
        assert code == 0 and "OK: acme-knowledge passes (0 warning(s))" in out, out
        # a file that INDEX.md does not list
        (refs / "stray.md").write_text("x", encoding="utf-8")
        code, out = run(root)
        assert code == 1 and "stray.md is not listed in INDEX.md" in out, out
        (refs / "stray.md").unlink()
        # a listed file that does not exist
        (refs / "INDEX.md").write_text(index + "| `gone.md` | Nothing | Never | customer-facing |\n", encoding="utf-8")
        code, out = run(root)
        assert code == 1 and "INDEX.md lists gone.md, which does not exist" in out, out
        # an internal file marked customer-facing
        (refs / "INDEX.md").write_text(index.replace("| internal |", "| customer-facing |"), encoding="utf-8")
        code, out = run(root)
        assert code == 1 and "is under internal/ but marked" in out, out
        (refs / "INDEX.md").write_text(index, encoding="utf-8")
        # banned text, from kb.yaml and from a rules file that overrides it
        (refs / "products.md").write_text("# Products\n\nA \u2014 B\n", encoding="utf-8")
        code, out = run(root)
        assert code == 1 and "contains banned text" in out, out
        rules = root / "rules.json"
        rules.write_text('{"banned_text": ["never appears"], "file_budget_kb": 1}', encoding="utf-8")
        code, out = run(root, "--rules", str(rules))
        assert code == 0, out
        # a file over the size budget is a warning, not an error
        (refs / "products.md").write_text("# Products\n\n" + "word " * 400, encoding="utf-8")
        code, out = run(root)
        assert code == 0 and "BUDGET" in out and "products.md" in out, out
        # an unfilled placeholder is a warning
        (refs / "products.md").write_text("# __" + "COMPANY__ products\n", encoding="utf-8")
        code, out = run(root)
        assert code == 0 and "unfilled placeholder" in out, out
        (refs / "products.md").write_text("# Products\n", encoding="utf-8")
        # a skill whose name does not match its folder
        (skill / "SKILL.md").write_text('---\nname: other\ndescription: "x"\n---\n', encoding="utf-8")
        code, out = run(root)
        assert code == 1 and "must match its folder" in out, out
    print("selftest OK")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--rules", type=Path)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    errors, warnings = [], []

    slug = kb_setting(root, "slug", "")
    refs = root / "skills" / f"{slug}-knowledge" / KNOWLEDGE_DIR
    rules = json.loads(args.rules.read_text(encoding="utf-8")) if args.rules else {}
    budget_kb = int(rules.get("file_budget_kb") or kb_setting(root, "file_budget_kb", "20"))
    banned = rules.get("banned_text", json.loads(kb_setting(root, "banned_text", "[]")))

    check_skills(root, errors)
    check_index(refs, errors)

    for f in sorted(refs.rglob("*.md")) + sorted(root.glob("skills/*/SKILL.md")):
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8")
        for i, line in enumerate(text.splitlines(), 1):
            for b in banned:
                if b in line:
                    errors.append(f"{rel}:{i}: contains banned text {b!r}: {line.strip()[:100]}")
            if PLACEHOLDER.search(line):
                warnings.append(f"{rel}:{i}: unfilled placeholder: {line.strip()[:100]}")
        size_kb = len(text.encode("utf-8")) / 1024
        if f.name != "SKILL.md" and size_kb > budget_kb:
            warnings.append(f"BUDGET {rel} is {size_kb:.0f} KB (budget {budget_kb} KB)")

    for w in warnings:
        print(f"Warning: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        sys.exit(1)
    print(f"OK: {slug}-knowledge passes ({len(warnings)} warning(s))")


if __name__ == "__main__":
    main()
