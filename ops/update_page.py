#!/usr/bin/env python3
"""
Bring a newer control panel page from the template into this company's copy, keeping
what is this company's own: its name, its slug, its theme and its logo.

    python3 ops/update_page.py <path to the template's control-panel/index.html>
    python3 ops/update_page.py --selftest

The page has two blocks a company restyles, marked in the HTML:
    theme:start ... theme:end   fonts, colors and shapes
    logo:start ... logo:end     the logo in the masthead
Everything else is the same for every company. This script takes the template's page,
fills in this copy's name and slug, and puts this copy's two blocks back.
After it, commit, then republish the control panel.
Standard library only.
"""

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_COMPANY = "__" + "COMPANY__"  # spelled in two parts so ops/setup.py leaves this file alone
TOKEN_SLUG = "__" + "SLUG__"
BLOCKS = ("theme", "logo")


def block(page: str, name: str):
    m = re.search(rf"<!-- {name}:start -->(.*?)<!-- {name}:end -->", page, re.DOTALL)
    return m.group(1) if m else None


def update(mine: str, template: str) -> str:
    m = re.search(r'const COMPANY = "([^"]*)", SLUG = "([^"]*)";', mine)
    if not m:
        sys.exit("ERROR: this copy's page has no COMPANY and SLUG line")
    company, slug = m.groups()
    if TOKEN_COMPANY not in template or TOKEN_SLUG not in template:
        sys.exit("ERROR: the other file is not a template page (it has no placeholders)")
    out = template
    for name in BLOCKS:
        keep, theirs = block(mine, name), block(template, name)
        if theirs is None:
            sys.exit(f"ERROR: the template page has no {name} block")
        if keep is not None:
            out = out.replace(f"<!-- {name}:start -->{theirs}<!-- {name}:end -->", f"<!-- {name}:start -->{keep}<!-- {name}:end -->")
    return out.replace(TOKEN_COMPANY, company).replace(TOKEN_SLUG, slug)


def selftest():
    page = lambda title, theme, logo, c, s, body: (
        f"<title>{title} Knowledge Review</title>\n<!-- theme:start -->{theme}<!-- theme:end -->\n<style>.x{{}}</style>\n"
        f"<!-- logo:start -->{logo}<!-- logo:end -->\n<script>const COMPANY = \"{c}\", SLUG = \"{s}\";{body}</script>\n")
    template = page(TOKEN_COMPANY, "\n<style id=theme>:root{--a:blue}</style>\n", "", TOKEN_COMPANY, TOKEN_SLUG, "new();")
    mine = page("Acme", "\n<style id=theme>:root{--a:teal}</style>\n", "<img alt=Acme>", "Acme", "acme", "old();")
    out = update(mine, template)
    assert out == page("Acme", "\n<style id=theme>:root{--a:teal}</style>\n", "<img alt=Acme>", "Acme", "acme", "new();"), out
    # a copy from before the blocks existed takes the template's blocks
    old = '<title>Acme Knowledge Review</title><script>const COMPANY = "Acme", SLUG = "acme";old();</script>'
    out = update(old, template)
    assert "--a:blue" in out and 'COMPANY = "Acme", SLUG = "acme"' in out and "new();" in out and TOKEN_COMPANY not in out, out
    print("selftest OK")


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    if len(args) != 1:
        sys.exit(__doc__)
    target = ROOT / "control-panel" / "index.html"
    target.write_text(update(target.read_text(encoding="utf-8"), Path(args[0]).read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Updated {target.relative_to(ROOT)}. Commit it, then republish the control panel.")


if __name__ == "__main__":
    main()
