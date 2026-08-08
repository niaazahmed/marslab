"""
Auto-discovery: find project folders not yet in data.json, read their reports,
and work out title / students / year / abstract / tags.
"""
import json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UP   = ROOT / "UPLOAD HERE"

ROLL = re.compile(r'\b\d{2}[iI][-–]\d{3,4}\b')

TAGMAP = [
    (r'underwater|subaquatic|marine|rov|sonar|acoustic', ('Marine', 0), 'rov'),
    (r'magnet(ic|o)[- ]?induct|magneto', ('Magneto-Inductive', 0), 'signal'),
    (r'drone|uav|swarm|aerial|quadcopter', ('Swarm UAV', 1), 'drone'),
    (r'\beeg\b|brain|bci', ('Biosignals', 0), 'brain'),
    (r'\bemg\b|wheelchair|prosthe|assistive', ('Assistive Tech', 0), 'wheel'),
    (r'\becg\b|\bpcg\b|cardio|murmur|heart', ('Healthcare', 0), 'heart'),
    (r'\bobd\b|vehicle|automobile|\bcar\b', ('Automotive', 0), 'car'),
    (r'bicycle|\bbike\b', ('Urban Mobility', 0), 'bike'),
    (r'\biot\b|internet of things|lora|cloud', ('IoT', 0), 'bolt'),
    (r'energy harvest|self[- ]powered|batteryless|piezo', ('Energy Harvesting', 0), 'bolt'),
    (r'machine learning|neural network|deep learning|\bai\b|cnn', ('AI/ML', 0), 'brain'),
    (r'microcontroller|embedded|stm32|esp32|firmware', ('Embedded', 0), 'chip'),
]


def read(f: Path, pages="14") -> str:
    s = f.suffix.lower()
    try:
        if s == ".pdf":
            return subprocess.run(["pdftotext", "-l", pages, str(f), "-"],
                                  capture_output=True, text=True, timeout=180).stdout
        if s == ".docx":
            import docx
            return "\n".join(p.text for p in docx.Document(f).paragraphs if p.text.strip())
        if s == ".pptx":
            from pptx import Presentation
            pr = Presentation(f); out = []
            for sl in list(pr.slides)[:8]:
                for sh in sl.shapes:
                    if sh.has_text_frame and sh.text_frame.text.strip():
                        out.append(sh.text_frame.text)
            return "\n".join(out)
    except Exception as e:
        print(f"   ! could not read {f.name}: {e}")
    return ""


def guess_title(txt, fallback):
    for line in txt.splitlines():
        t = line.strip()
        if 12 < len(t) < 130 and not ROLL.search(t) and not re.match(r'^(group|project|department|national|by|a thesis)\b', t, re.I):
            return re.sub(r'\s+', ' ', t)
    return fallback


def guess_students(txt):
    names, lines = [], txt.splitlines()
    for i, line in enumerate(lines[:80]):
        if ROLL.search(line):
            n = ROLL.sub('', line).strip(' \t–-​')
            if not (2 < len(n) < 50):                       # name on the previous line
                for j in (i-1, i-2):
                    if j >= 0:
                        c = lines[j].strip(' \t–-​')
                        if 2 < len(c) < 50 and not ROLL.search(c): n = c; break
            n = re.sub(r'\s+', ' ', n).strip()
            if 2 < len(n) < 50 and n.lower() not in ('group members', 'project supervisor'):
                names.append(n)
    seen = []
    for n in names:
        if n not in seen: seen.append(n)
    return ", ".join(seen[:6])


def guess_year(txt):
    ys = re.findall(r'\b(20[12]\d)\b', txt[:4000])
    return max(ys) if ys else ""


def guess_abstract(txt):
    m = re.search(r'\n\s*(?:Abstract|ABSTRACT|Executive Summary)\s*\n(.{200,2000}?)'
                  r'(?=\n\s*(?:Table of Contents|CONTENTS|Chapter\s*1|CHAPTER\s*1|Acknowledg|Keywords|1\.\s))',
                  txt, re.S) or re.search(r'\n\s*(?:Abstract|ABSTRACT)\s*\n(.{200,1400})', txt, re.S)
    if not m:
        m = re.search(r'\n\s*(?:1\.?\s*)?Introduction\s*\n(.{200,1200})', txt, re.S)
    if not m: return ""
    a = re.sub(r'\s+', ' ', m.group(1)).strip()
    sents = re.split(r'(?<=[.!?]) ', a)
    out = ""
    for s in sents:
        if len(out) + len(s) > 460: break
        out += s + " "
    return out.strip()


def guess_tags(txt):
    low = txt[:6000].lower()
    tags, icon = [], "chip"
    for pat, tag, ic in TAGMAP:
        if re.search(pat, low):
            if tag not in tags: tags.append(tag)
            if icon == "chip": icon = ic
    return (tags or [("Engineering", 0)])[:3], icon


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower()).strip()
    return re.sub(r"[\s_]+", "-", s)[:50] or "project"


def discover(data):
    """Add any folder not already in data.json. Returns list of new slugs."""
    added = []
    for group, sub, deg in (("fyp", "1 - FYP Projects", None),
                            ("theses", "2 - MS and PhD Theses", "MS")):
        base = UP / sub
        if not base.exists(): continue
        known = {i["folder"] for i in data[group]} | set(data.get("ignore", []))
        for d in sorted(base.iterdir()):
            if not d.is_dir() or d.name.startswith(("_", ".")) or d.name in known:
                continue
            if d.name.startswith("zz-"):            # test folders
                continue
            reports = [f for f in (d / "report").glob("*")
                       if f.suffix.lower() in {".pdf", ".docx", ".pptx"}] if (d/"report").exists() else []
            txt = read(reports[0]) if reports else ""
            tags, icon = guess_tags(txt + " " + d.name)
            item = {
                "slug": slug(d.name),
                "folder": d.name,
                "title": guess_title(txt, d.name),
                "status": "Completed",
                "year": guess_year(txt) or "",
                "icon": icon,
                "students": guess_students(txt),
                "desc": guess_abstract(txt) or "[Add a short description.]",
                "tags": tags,
            }
            if deg: item["degree"] = deg
            data[group].append(item)
            added.append((group, item))
            print(f"   + discovered: {d.name}")
            print(f"       title    : {item['title'][:70]}")
            print(f"       students : {item['students'] or '(none found)'}")
            print(f"       year     : {item['year'] or '(unknown)'}")
    return added
