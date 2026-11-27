# Tests

One command runs everything:

```bash
python3 template-only/tests/run_all.py
```

To also test a company's copy (its page and its knowledge files):

```bash
python3 template-only/tests/run_all.py --copy ../fyno-knowledge
```

| File | What it is |
|---|---|
| `run_all.py` | Runs every script's self-test, a trial setup for a made-up company, the page test, and the upload helper on what the page stored |
| `page-test.js` | Opens the control panel in a real browser and clicks through it: review, revise, the Files tab, structure changes, the Suggest a change box with attached files, the Sources tab, schedules |
| `panel-mock.js` | A stand-in for what Claude provides to the page when it is published: its database, the viewer, connectors and Claude's answers. It lets the page run from a file |
| `fixtures/` | Small sample files the page test attaches: a Word file with a picture, an old .doc, a scanned PDF, a picture and a subtitle file |

It needs Python 3, Node with Playwright and its Chromium, and LibreOffice (used to turn Word files into pages).

These tests live only in the template. A company's copy does not carry them: `--copy` tests it from here.
