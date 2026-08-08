"""Process gallery photos from UPLOAD HERE/5 - Gallery Photos into the site."""
import json, re, subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SRC  = ROOT / "UPLOAD HERE/5 - Gallery Photos"
DEST = ROOT / "assets/img/gallery"
IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff"}

from PIL import Image
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except Exception:
    pass

GENERIC = re.compile(r'^(img|image|photo|dsc|pxl|screenshot|whatsapp)[-_ ]?[\d\-_. ]*$', re.I)


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower()).strip()
    return re.sub(r"[\s_]+", "-", s)[:50] or "photo"


def taken(im, path):
    """Best-effort capture date: EXIF first, then file mtime."""
    try:
        ex = im.getexif()
        for tag in (36867, 306):                      # DateTimeOriginal, DateTime
            v = ex.get(tag)
            if v:
                return datetime.strptime(str(v)[:10], "%Y:%m:%d")
    except Exception:
        pass
    try:
        return datetime.fromtimestamp(path.stat().st_mtime)
    except Exception:
        return None


def caption_from(name):
    """Use the filename only when it actually says something."""
    stem = re.sub(r'[-_]+', ' ', Path(name).stem).strip()
    if GENERIC.match(stem) or re.fullmatch(r'[\d\s\-.:]+', stem):
        return ""
    return stem[:1].upper() + stem[1:]


def build():
    if not SRC.exists():
        return []
    DEST.mkdir(parents=True, exist_ok=True)
    photos, used = [], set()

    for f in sorted(SRC.iterdir()):
        if f.suffix.lower() not in IMG_EXT:
            continue
        try:
            im = Image.open(f)
        except Exception as e:
            print(f"   ! skipped {f.name}: {e}")
            continue

        when = taken(im, f)
        m = re.search(r'\b(19|20)\d{2}\b', f.stem)      # year in the filename wins
        name_year = int(m.group(0)) if m else None

        # honour EXIF rotation, then flatten and resize
        try:
            from PIL import ImageOps
            im = ImageOps.exif_transpose(im)
        except Exception:
            pass
        if im.mode in ("RGBA", "P", "LA"):
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
            im = bg
        im = im.convert("RGB")

        base = slug(f.stem); name = base; n = 1
        while name in used:
            n += 1; name = f"{base}-{n}"
        used.add(name)

        full = im.copy(); full.thumbnail((1800, 1800))
        full.save(DEST / f"{name}.jpg", quality=86, optimize=True)
        thumb = im.copy(); thumb.thumbnail((760, 760))
        thumb.save(DEST / f"{name}-thumb.jpg", quality=82, optimize=True)

        w, h = full.size
        photos.append({
            "src":   f"assets/img/gallery/{name}.jpg",
            "thumb": f"assets/img/gallery/{name}-thumb.jpg",
            "cap":   caption_from(f.name),
            "cat":   "",                                   # set later: year or event
            "year":  name_year or (when.year if when else None),
            "date":  (f"{name_year}-01-01" if name_year and (not when or when.year != name_year)
                      else (when.strftime("%Y-%m-%d") if when else "")),
            "size":  "wide" if w > h * 1.7 else ("tall" if h > w * 1.25 else ""),
        })
        yr = name_year or (when.year if when else None)
        cap = caption_from(f.name)
        print(f"   · {f.name:<28} -> {name}.jpg  {yr or '?'}  cap: {cap or '(none)'}")

    photos.sort(key=lambda p: p["date"], reverse=True)
    return photos


def inject(photos):
    """Write the PHOTOS array into gallery.html."""
    p = ROOT / "gallery.html"
    s = p.read_text()
    lines = []
    for ph in photos:
        bits = [f'src: "{ph["src"]}"', f'thumb: "{ph["thumb"]}"']
        if ph["cap"]:  bits.append(f'cap: "{ph["cap"]}"')
        if ph["cat"]:  bits.append(f'cat: "{ph["cat"]}"')
        if ph["size"]: bits.append(f'size: "{ph["size"]}"')
        if ph["date"]: bits.append(f'date: "{ph["date"]}"')
        lines.append("  { " + ", ".join(bits) + " },")
    arr = "const PHOTOS = [\n" + "\n".join(lines) + "\n];"
    s = re.sub(r'const PHOTOS = \[.*?\];', arr, s, flags=re.S)
    p.write_text(s)
    return len(photos)
