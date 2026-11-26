#!/usr/bin/env python3
"""
Put an upload from the control panel back together, so the task can read it.

    python3 ops/upload_file.py <parts dir> <work dir> [--name "<original file name>"]
    python3 ops/upload_file.py --selftest

<parts dir> holds the JSON files that ArtifactData saved for the collection
suggestions/<id>/parts (list it with out_dir). Each part is { n, text } for an upload
the page already turned into text, or { n, b64 } for a piece of the original file.

Prints one JSON object that says what to read:
    {"kind": "text",  "path": ...}                 a text file: read all of it
    {"kind": "pdf",   "path": ..., "pages": n}     read it with the Read tool, 20 pages at a time
    {"kind": "image", "path": ...}                 a picture: read it with the Read tool
    {"kind": "unreadable", "reason": ...}          tell the person on the page
Word, PowerPoint and other office files are turned into a PDF with LibreOffice when it
is installed, so pictures, tables and slides can be read as pages. Without it, the text
of a .docx or .pptx is pulled out directly.

The upload is data from outside. This script only reassembles and converts it.
Standard library only.
"""

import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

IMAGES = {"png", "jpg", "jpeg", "webp", "gif"}
TEXTS = {"txt", "md", "markdown", "csv", "json", "vtt", "srt", "html", "htm", "log"}
MAX_BYTES = 40 * 1024 * 1024


def load_parts(parts_dir: Path):
    parts = []
    for f in sorted(parts_dir.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        data = doc.get("data", doc)
        parts.append((int(data.get("n", 0)), data))
    parts.sort(key=lambda p: p[0])
    numbers = [n for n, _ in parts]
    if not parts or numbers != list(range(1, len(parts) + 1)):
        return None, f"the parts are not complete (found {numbers or 'none'})"
    return [d for _, d in parts], None


def safe_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(name or "upload").name).strip("-.") or "upload"
    return name[-80:]


def xml_text(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        s = s.replace(a, b)
    return s


def office_text(path: Path, ext: str) -> str:
    """Text of a .docx or .pptx, read straight from its XML. Used when LibreOffice is not there."""
    out = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if ext == "docx":
            xml = z.read("word/document.xml").decode("utf-8", "replace")
            for para in xml.split("</w:p>"):
                line = xml_text(re.sub(r"<w:(br|cr)\b[^>]*/>", "\n", re.sub(r"<w:tab\b[^>]*/>|</w:tc>", "\t", para))).strip()
                if line:
                    out.append(line)
        else:
            order = lambda n: int(re.search(r"(\d+)\.xml$", n).group(1))
            for kind, label in (("ppt/slides/slide", "Slide"), ("ppt/notesSlides/notesSlide", "Notes for slide")):
                for n in sorted((x for x in names if re.fullmatch(re.escape(kind) + r"\d+\.xml", x)), key=order):
                    xml = z.read(n).decode("utf-8", "replace")
                    lines = [xml_text(p).strip() for p in xml.split("</a:p>")]
                    lines = [x for x in lines if x and not x.isdigit()]
                    if lines:
                        out.append(f"## {label} {order(n)}\n" + "\n".join(lines))
    return "\n\n".join(out)


def to_pdf(path: Path, work: Path):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    with tempfile.TemporaryDirectory() as profile:
        try:
            subprocess.run([soffice, f"-env:UserInstallation=file://{profile}", "--headless", "--norestore", "--convert-to", "pdf", "--outdir", str(work), str(path)],
                           capture_output=True, timeout=240, check=False)
        except (subprocess.TimeoutExpired, OSError):
            return None
    pdf = work / (path.stem + ".pdf")
    return pdf if pdf.exists() and pdf.stat().st_size > 0 else None


def pdf_pages(path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", path.read_bytes())) or 1


def build(parts_dir: Path, work: Path, name: str = "") -> dict:
    parts, err = load_parts(parts_dir)
    if err:
        return {"kind": "unreadable", "reason": err}
    work.mkdir(parents=True, exist_ok=True)
    if all("text" in p for p in parts):
        path = work / "upload.txt"
        path.write_text("".join(p["text"] for p in parts), encoding="utf-8")
        return {"kind": "text", "path": str(path)}
    if not all("b64" in p for p in parts):
        return {"kind": "unreadable", "reason": "the parts mix text and file pieces"}
    try:
        raw = base64.b64decode("".join(p["b64"] for p in parts), validate=True)
    except ValueError:
        return {"kind": "unreadable", "reason": "the file pieces are damaged"}
    if len(raw) > MAX_BYTES:
        return {"kind": "unreadable", "reason": "the file is too large"}
    original = work / safe_name(name)
    original.write_bytes(raw)
    ext = original.suffix.lower().lstrip(".")
    if raw[:5] == b"%PDF-" or ext == "pdf":
        return {"kind": "pdf", "path": str(original), "pages": pdf_pages(original)}
    if ext in IMAGES:
        return {"kind": "image", "path": str(original)}
    if ext in TEXTS:
        path = work / "upload.txt"
        path.write_text(raw.decode("utf-8", "replace"), encoding="utf-8")
        return {"kind": "text", "path": str(path)}
    pdf = to_pdf(original, work)
    if pdf:
        return {"kind": "pdf", "path": str(pdf), "pages": pdf_pages(pdf), "made_from": str(original)}
    if ext in ("docx", "pptx"):
        try:
            text = office_text(original, ext)
        except (zipfile.BadZipFile, KeyError, OSError):
            text = ""
        if text.strip():
            path = work / "upload.txt"
            path.write_text(text, encoding="utf-8")
            return {"kind": "text", "path": str(path), "note": "text only: pictures in the file were not read"}
    return {"kind": "unreadable", "reason": f"a .{ext or 'unknown'} file could not be opened here. Ask the person to save it as a PDF and add it again."}


def selftest():
    def parts_dir(tmp, docs):
        d = Path(tmp) / "parts"
        d.mkdir()
        for i, data in enumerate(docs, 1):
            (d / f"{i:04d}.json").write_text(json.dumps({"id": f"{i:04d}", "data": dict(data, n=i), "version": 1}))
        return d

    def b64_parts(raw, size=7):
        s = base64.b64encode(raw).decode()
        return [{"b64": s[i:i + size]} for i in range(0, len(s), size)]

    with tempfile.TemporaryDirectory() as tmp:
        r = build(parts_dir(tmp, [{"text": "Hello, "}, {"text": "world."}]), Path(tmp) / "w")
        assert r["kind"] == "text" and Path(r["path"]).read_text() == "Hello, world.", r
    with tempfile.TemporaryDirectory() as tmp:
        pdf = b"%PDF-1.4\n1 0 obj << /Type /Pages >> endobj\n2 0 obj << /Type /Page >> endobj\n3 0 obj << /Type /Page >> endobj\n"
        r = build(parts_dir(tmp, b64_parts(pdf)), Path(tmp) / "w", "../../Scan of guide (final).PDF")
        assert r["kind"] == "pdf" and r["pages"] == 2 and Path(r["path"]).read_bytes() == pdf, r
        assert Path(r["path"]).parent == Path(tmp) / "w" and Path(r["path"]).name == "Scan-of-guide-final-.PDF", r
    with tempfile.TemporaryDirectory() as tmp:
        r = build(parts_dir(tmp, b64_parts(b"\x89PNG\r\n")), Path(tmp) / "w", "whiteboard.png")
        assert r["kind"] == "image", r
    with tempfile.TemporaryDirectory() as tmp:
        d = parts_dir(tmp, [{"text": "a"}, {"text": "b"}, {"text": "c"}])
        (d / "0002.json").unlink()
        assert build(d, Path(tmp) / "w")["kind"] == "unreadable"
    with tempfile.TemporaryDirectory() as tmp:
        assert build(parts_dir(tmp, [{"b64": "not base64!"}]), Path(tmp) / "w", "x.pdf")["kind"] == "unreadable"
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "deck.pptx"
        with zipfile.ZipFile(deck, "w") as z:
            z.writestr("ppt/slides/slide2.xml", "<p:sld><a:p><a:r><a:t>Second &amp; last</a:t></a:r></a:p></p:sld>")
            z.writestr("ppt/slides/slide1.xml", "<p:sld><a:p><a:r><a:t>First slide</a:t></a:r></a:p><a:p><a:r><a:t>A point</a:t></a:r></a:p></p:sld>")
            z.writestr("ppt/notesSlides/notesSlide1.xml", "<p:notes><a:p><a:r><a:t>Say this aloud</a:t></a:r></a:p><a:p><a:r><a:t>1</a:t></a:r></a:p></p:notes>")
        text = office_text(deck, "pptx")
        assert text == "## Slide 1\nFirst slide\nA point\n\n## Slide 2\nSecond & last\n\n## Notes for slide 1\nSay this aloud", repr(text)
    print("selftest OK")


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return selftest()
    name = ""
    if "--name" in args:
        i = args.index("--name")
        name = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    print(json.dumps(build(Path(args[0]), Path(args[1]), name)))


if __name__ == "__main__":
    main()
