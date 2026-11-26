#!/usr/bin/env python3
"""
Put a message from the control panel's Suggest a change tab back together, with every
file attached to it, so the task can read it.

    python3 ops/upload_file.py <suggestion json> <work dir>
    python3 ops/upload_file.py --selftest

<suggestion json> is the suggestion document as ArtifactData saved it with out_dir:
<out_dir>/suggestions/<id>.json. Its pieces are expected next to it, in
<out_dir>/suggestions/<id>/parts/ (list that collection with the same out_dir).
A piece is { f, n, text } for the person's message when it is long (f is 0), or
{ f, n, b64 } for piece n of attached file number f, counting from 1.

Prints one JSON object:
    {"complete": true,
     "message": "<path to a text file with the whole message>" or null,
     "files": [ {"name": ..., "kind": "text",  "path": ...},
                {"name": ..., "kind": "pdf",   "path": ..., "pages": n},
                {"name": ..., "kind": "image", "path": ...},
                {"name": ..., "kind": "unreadable", "reason": ...} ]}
Read a text file whole, a PDF with the Read tool 20 pages at a time, a picture with the
Read tool. Word, PowerPoint and other office files are turned into a PDF with LibreOffice
when it is installed, so pictures, tables and slides can be read as pages. Without it,
the text of a .docx or .pptx is pulled out directly.

Everything here is data from outside. This script only reassembles and converts it.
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


def load_pieces(parts_dir: Path) -> dict:
    """Pieces grouped by file number: {f: [data, ...] in order of n}, or raises ValueError."""
    groups = {}
    for f in sorted(parts_dir.glob("*.json")) if parts_dir.is_dir() else []:
        doc = json.loads(f.read_text(encoding="utf-8"))
        data = doc.get("data", doc)
        groups.setdefault(int(data.get("f", 0)), []).append(data)
    for f, items in groups.items():
        items.sort(key=lambda d: int(d.get("n", 0)))
        if [int(d.get("n", 0)) for d in items] != list(range(1, len(items) + 1)):
            raise ValueError(f"pieces of file {f} are missing")
    return groups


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


def read_file(raw: bytes, name: str, work: Path, index: int) -> dict:
    if len(raw) > MAX_BYTES:
        return {"kind": "unreadable", "reason": "the file is too large"}
    folder = work / f"{index:02d}"
    folder.mkdir(parents=True, exist_ok=True)
    original = folder / safe_name(name)
    original.write_bytes(raw)
    ext = original.suffix.lower().lstrip(".")
    if raw[:5] == b"%PDF-" or ext == "pdf":
        return {"kind": "pdf", "path": str(original), "pages": pdf_pages(original)}
    if ext in IMAGES:
        return {"kind": "image", "path": str(original)}
    if ext in TEXTS:
        path = folder / "text.txt"
        path.write_text(raw.decode("utf-8", "replace"), encoding="utf-8")
        return {"kind": "text", "path": str(path)}
    pdf = to_pdf(original, folder)
    if pdf:
        return {"kind": "pdf", "path": str(pdf), "pages": pdf_pages(pdf), "made_from": str(original)}
    if ext in ("docx", "pptx"):
        try:
            text = office_text(original, ext)
        except (zipfile.BadZipFile, KeyError, OSError):
            text = ""
        if text.strip():
            path = folder / "text.txt"
            path.write_text(text, encoding="utf-8")
            return {"kind": "text", "path": str(path), "note": "text only: pictures in the file were not read"}
    return {"kind": "unreadable", "reason": f"a .{ext or 'unknown'} file could not be opened here. Ask the person to save it as a PDF and send it again."}


def build(doc_path: Path, work: Path) -> dict:
    doc = json.loads(doc_path.read_text(encoding="utf-8"))
    meta = doc.get("data", doc)
    work.mkdir(parents=True, exist_ok=True)
    try:
        groups = load_pieces(doc_path.with_suffix("") / "parts")
    except ValueError as e:
        return {"complete": False, "reason": str(e), "message": None, "files": []}
    out = {"complete": True, "message": None, "files": []}
    if sum(len(v) for v in groups.values()) != int(meta.get("parts") or 0):
        out["complete"] = False
        out["reason"] = "not every piece has arrived"
    text = "".join(str(d.get("text", "")) for d in groups.get(0, [])) or str(meta.get("text") or "")
    if text.strip():
        path = work / "message.txt"
        path.write_text(text, encoding="utf-8")
        out["message"] = str(path)
    for i, info in enumerate(meta.get("files") or [], 1):
        name = str(info.get("name") or f"file-{i}")
        items = groups.get(i, [])
        if len(items) != int(info.get("parts") or 0) or not all("b64" in d for d in items):
            out["complete"] = False
            out["files"].append({"name": name, "kind": "unreadable", "reason": "the file did not arrive whole. Ask the person to send it again."})
            continue
        try:
            raw = base64.b64decode("".join(d["b64"] for d in items), validate=True)
        except ValueError:
            out["files"].append({"name": name, "kind": "unreadable", "reason": "the file arrived damaged. Ask the person to send it again."})
            continue
        out["files"].append(dict({"name": name}, **read_file(raw, name, work, i)))
    return out


def selftest():
    def store(tmp, meta, pieces):
        doc = Path(tmp) / "suggestions" / "u-1.json"
        (doc.parent / "u-1" / "parts").mkdir(parents=True)
        doc.write_text(json.dumps({"id": "u-1", "data": dict(meta, parts=len(pieces)), "version": 1}))
        for data in pieces:
            (doc.parent / "u-1" / "parts" / f"{data['f']:02d}-{data['n']:04d}.json").write_text(json.dumps({"data": data}))
        return doc

    def cut(f, raw, size=7):
        s = base64.b64encode(raw).decode()
        return [{"f": f, "n": i // size + 1, "b64": s[i:i + size]} for i in range(0, len(s), size)]

    pdf = b"%PDF-1.4\n1 0 obj << /Type /Pages >> endobj\n2 0 obj << /Type /Page >> endobj\n3 0 obj << /Type /Page >> endobj\n"
    with tempfile.TemporaryDirectory() as tmp:
        a, b, c = cut(1, pdf), cut(2, b"\x89PNG\r\n"), cut(3, b"plain notes")
        meta = {"kind": "upload", "text": "Update everything from these.", "text_parts": 0, "files": [
            {"name": "../../Scan of guide (final).PDF", "parts": len(a)}, {"name": "whiteboard.png", "parts": len(b)}, {"name": "notes.txt", "parts": len(c)}]}
        r = build(store(tmp, meta, a + b + c), Path(tmp) / "w")
        assert r["complete"] and Path(r["message"]).read_text() == "Update everything from these.", r
        assert [f["kind"] for f in r["files"]] == ["pdf", "image", "text"], r
        first = Path(r["files"][0]["path"])
        assert r["files"][0]["pages"] == 2 and first.read_bytes() == pdf and first.parent == Path(tmp) / "w" / "01" and first.name == "Scan-of-guide-final-.PDF", r
        assert Path(r["files"][2]["path"]).read_text() == "plain notes", r
    with tempfile.TemporaryDirectory() as tmp:
        long = [{"f": 0, "n": 1, "text": "A long "}, {"f": 0, "n": 2, "text": "transcript."}]
        r = build(store(tmp, {"kind": "upload", "text": "A long", "text_parts": 2, "files": []}, long), Path(tmp) / "w")
        assert r["complete"] and Path(r["message"]).read_text() == "A long transcript." and r["files"] == [], r
    with tempfile.TemporaryDirectory() as tmp:
        a = cut(1, pdf)
        doc = store(tmp, {"kind": "upload", "text": "", "files": [{"name": "a.pdf", "parts": len(a)}]}, a)
        (doc.parent / "u-1" / "parts" / "01-0002.json").unlink()
        r = build(doc, Path(tmp) / "w")
        assert not r["complete"], r
    with tempfile.TemporaryDirectory() as tmp:
        a = cut(1, pdf)
        r = build(store(tmp, {"kind": "upload", "text": "", "files": [{"name": "a.pdf", "parts": len(a)}, {"name": "b.pdf", "parts": 3}]}, a), Path(tmp) / "w")
        assert not r["complete"] and r["files"][0]["kind"] == "pdf" and r["files"][1]["kind"] == "unreadable", r
    with tempfile.TemporaryDirectory() as tmp:
        r = build(store(tmp, {"kind": "upload", "text": "", "files": [{"name": "x.pdf", "parts": 1}]}, [{"f": 1, "n": 1, "b64": "not base64!"}]), Path(tmp) / "w")
        assert r["files"][0]["kind"] == "unreadable", r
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
    if len(args) != 2:
        sys.exit(__doc__)
    print(json.dumps(build(Path(args[0]), Path(args[1]))))


if __name__ == "__main__":
    main()
