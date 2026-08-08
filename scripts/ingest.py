#!/usr/bin/env python3
"""
MARS Lab — ingest files from the 'UPLOAD HERE' folder.

Scans the upload folders, extracts text from reports, optimises photos,
copies them into assets/, and prints a summary Claude uses to update the
spreadsheet and the website pages.

Run:  python3 scripts/ingest.py
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UP   = ROOT / "UPLOAD HERE"
IMG  = ROOT / "assets/img"
PDF  = ROOT / "assets/pdf/theses"

IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff"}
DOC_EXT = {".pdf", ".docx", ".doc"}

try:
    from PIL import Image
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except Exception: pass
except Exception:
    Image = None


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower()).strip()
    return re.sub(r"[\s_]+", "-", s)[:60] or "item"


def read_doc(p, max_chars=6000):
    """Extract the first chunk of text from a PDF or Word file."""
    try:
        if p.suffix.lower() == ".pdf":
            out = subprocess.run(["pdftotext", "-l", "6", str(p), "-"],
                                 capture_output=True, text=True, timeout=90)
            if out.returncode == 0 and out.stdout.strip():
                return out.stdout[:max_chars]
            import pdfplumber
            with pdfplumber.open(p) as pdf:
                return "\n".join((pg.extract_text() or "") for pg in pdf.pages[:6])[:max_chars]
        if p.suffix.lower() == ".docx":
            import docx
            d = docx.Document(p)
            return "\n".join(x.text for x in d.paragraphs if x.text.strip())[:max_chars]
        if p.suffix.lower() == ".doc":
            subprocess.run(["soffice", "--headless", "--convert-to", "docx",
                            "--outdir", str(p.parent), str(p)],
                           capture_output=True, timeout=180)
            alt = p.with_suffix(".docx")
            if alt.exists(): return read_doc(alt, max_chars)
    except Exception as e:
        return f"[could not read: {e}]"
    return ""


def parse_info(p):
    """Parse a key: value info.txt into a dict."""
    if not p.exists(): return {}
    d, key = {}, None
    for line in p.read_text(errors="ignore").splitlines():
        if re.match(r"^[=\-]{3,}$", line.strip()): continue
        m = re.match(r"^([A-Z][A-Za-z /&\-\(\)]{2,40}):\s*(.*)$", line)
        if m:
            key = m.group(1).strip(); d[key] = m.group(2).strip()
        elif key and line.strip() and line.startswith((" ", "\t")):
            d[key] = (d[key] + " " + line.strip()).strip()
    return {k: v for k, v in d.items() if v and not v.startswith("(")}


def do_image(src, dest_dir, stem, max_px=1600):
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"{stem}.jpg"
    n = 1
    while out.exists():
        n += 1; out = dest_dir / f"{stem}-{n}.jpg"
    if Image is None:
        shutil.copy2(src, dest_dir / src.name); return dest_dir / src.name
    try:
        im = Image.open(src)
        if im.mode in ("RGBA", "P", "LA"):
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
            im = bg
        im = im.convert("RGB")
        im.thumbnail((max_px, max_px))
        im.save(out, quality=86, optimize=True)
        return out
    except Exception as e:
        print(f"    ! image failed {src.name}: {e}", file=sys.stderr)
        return None


def do_report(src, stem):
    PDF.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() == ".pdf":
        out = PDF / f"{stem}.pdf"
        shutil.copy2(src, out)
    else:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                        "--outdir", str(PDF), str(src)], capture_output=True, timeout=300)
        made = PDF / (src.stem + ".pdf")
        out = PDF / f"{stem}.pdf"
        if made.exists(): made.replace(out)
        else: return None
    mb = out.stat().st_size / 1e6
    if mb > 90:
        print(f"    ! {out.name} is {mb:.0f} MB — over GitHub's 100 MB limit, needs compressing")
    return out


def scan_projects(folder, kind):
    items = []
    if not folder.exists(): return items
    for d in sorted(folder.iterdir()):
        if not d.is_dir() or d.name.startswith(("_", ".")): continue
        stem = slug(d.name)
        rec = {"kind": kind, "folder": d.name, "slug": stem,
               "info": parse_info(d / "info.txt"), "photos": [], "report": None,
               "report_text": ""}
        for f in sorted((d / "report").glob("*")) if (d / "report").exists() else []:
            if f.suffix.lower() in DOC_EXT:
                rec["report_text"] = read_doc(f)
                out = do_report(f, stem)
                if out: rec["report"] = f"assets/pdf/theses/{out.name}"
                break
        pdir = d / "photos"
        if pdir.exists():
            for f in sorted(pdir.iterdir()):
                if f.suffix.lower() in IMG_EXT:
                    out = do_image(f, IMG / "projects", stem)
                    if out: rec["photos"].append(f"assets/img/projects/{out.name}")
        items.append(rec)
    return items


def scan_photos(folder, dest_sub):
    out = []
    if not folder.exists(): return out
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() in IMG_EXT:
            r = do_image(f, IMG / dest_sub, slug(f.stem))
            if r: out.append({"original": f.name, "path": f"assets/img/{dest_sub}/{r.name}"})
    cap = folder / "photos.txt"
    caps = {}
    if cap.exists():
        for line in cap.read_text(errors="ignore").splitlines():
            if "=" in line:
                k, v = line.split("=", 1); caps[k.strip()] = v.strip()
    for o in out:
        if o["original"] in caps: o["caption"] = caps[o["original"]]
    return out


def main():
    if not UP.exists():
        print("No 'UPLOAD HERE' folder found."); return
    result = {
        "fyp":     scan_projects(UP / "1 - FYP Projects", "fyp"),
        "theses":  scan_projects(UP / "2 - MS and PhD Theses", "thesis"),
        "internship": {
            "info":   parse_info(UP / "3 - Internship 2026/info.txt"),
            "photos": scan_photos(UP / "3 - Internship 2026/photos", "gallery"),
        },
        "people":  scan_photos(UP / "4 - People Photos", "people"),
        "gallery": scan_photos(UP / "5 - Gallery Photos", "gallery"),
    }
    (ROOT / "scripts/ingest-result.json").write_text(json.dumps(result, indent=2))

    print("=" * 60)
    print("INGEST SUMMARY")
    print("=" * 60)
    for key, label in [("fyp", "FYP projects"), ("theses", "Theses")]:
        print(f"\n{label}: {len(result[key])}")
        for r in result[key]:
            print(f"  · {r['folder']}")
            print(f"      info fields : {len(r['info'])}")
            print(f"      report      : {r['report'] or 'none'}")
            print(f"      report text : {len(r['report_text'])} chars")
            print(f"      photos      : {len(r['photos'])}")
    ii = result["internship"]
    print(f"\nInternship: {len(ii['info'])} info fields, {len(ii['photos'])} photos")
    print(f"People photos: {len(result['people'])}")
    print(f"Gallery photos: {len(result['gallery'])}")
    print("\nFull data written to scripts/ingest-result.json")


if __name__ == "__main__":
    main()
