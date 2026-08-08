"""Teaching courses + talks/keynotes -> the profile page."""
import re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UP   = ROOT / "UPLOAD HERE"
OUT  = ROOT / "assets/pdf/courses"

DEFAULT_DESC = {
 "microcontroller": "Architecture and programming of microcontrollers, covering GPIO, timers, interrupts, and serial peripherals, with hands-on interfacing of sensors and actuators.",
 "advanced embedded": "Graduate-level treatment of embedded system design — real-time operating systems, low-power design, and hardware/software co-design for constrained platforms.",
 "embedded": "Design and programming of embedded computing systems, from bare-metal firmware through peripheral interfacing to complete applications.",
 "electromechanical": "Principles of electromechanical energy conversion, covering transformers, DC and AC machines, and their control in engineering systems.",
 "linear circuit": "Fundamentals of circuit analysis — node and mesh methods, network theorems, transient and steady-state response of RLC circuits.",
 "physics": "Physics foundations for engineering students, spanning mechanics, electromagnetism, and wave phenomena with engineering applications.",
}


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower()).strip()
    return re.sub(r"[\s_]+", "-", s)[:50] or "course"


def parse_info(p):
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


def default_desc(title):
    low = title.lower()
    for k, v in DEFAULT_DESC.items():
        if k in low: return v
    return ""


def courses():
    base = UP / "7 - Teaching"
    if not base.exists(): return []
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for d in sorted(base.iterdir()):
        if not d.is_dir() or d.name.startswith(("_", ".")): continue
        info = parse_info(d / "info.txt")
        title = info.get("Course Title") or d.name
        st = slug(title)

        outline = None
        for f in sorted(d.iterdir()):
            if f.suffix.lower() == ".pdf":
                shutil.copy2(f, OUT / f"{st}.pdf"); outline = f"assets/pdf/courses/{st}.pdf"; break
            if f.suffix.lower() in (".docx", ".doc"):
                import tempfile
                with tempfile.TemporaryDirectory() as td:
                    subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                                    "--outdir", td, str(f)], capture_output=True, timeout=300)
                    made = Path(td) / (f.stem + ".pdf")
                    if made.exists():
                        shutil.copy2(made, OUT / f"{st}.pdf")
                        outline = f"assets/pdf/courses/{st}.pdf"
                break

        out.append({
            "title": title,
            "code": info.get("Course Code", ""),
            "level": info.get("Level", "Undergraduate"),
            "years": info.get("Years Taught", ""),
            "desc": info.get("Description") or default_desc(title),
            "topics": [t.strip() for t in info.get("Topics", "").split(",") if t.strip()],
            "outline": outline,
        })
    order = {"Graduate": 0, "Undergraduate": 1}
    out.sort(key=lambda c: (order.get(c["level"], 2), c["title"]))
    return out


def talks():
    f = UP / "8 - Talks and Keynotes/talks.txt"
    if not f.exists(): return []
    out = []
    for line in f.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "|" not in line: continue
        if re.match(r'^[=\-]{3,}', line): continue
        parts = [p.strip() for p in line.split("|")]
        if not re.fullmatch(r'(19|20)\d{2}', parts[0]): continue
        out.append({
            "year":  parts[0],
            "event": parts[1] if len(parts) > 1 else "",
            "place": parts[2] if len(parts) > 2 else "",
            "role":  parts[3] if len(parts) > 3 else "Invited Talk",
            "title": parts[4] if len(parts) > 4 else "",
        })
    out.sort(key=lambda t: t["year"], reverse=True)
    return out


def render_courses(cs, pre="../"):
    html = ""
    for c in cs:
        meta = " · ".join(x for x in [c["code"], c["level"], c["years"]] if x)
        tags = "".join(f'<span class="tag">{t}</span>' for t in c["topics"])
        link = (f'<div class="proj-links" style="padding-top:14px">'
                f'<a href="{pre}{c["outline"]}">Course outline (PDF)</a></div>' if c["outline"] else "")
        html += f'''      <div class="card course-card">
        <div class="course-meta">{meta}</div>
        <h3>{c["title"]}</h3>
        {f'<p>{c["desc"]}</p>' if c["desc"] else ''}
        {f'<div class="tag-row">{tags}</div>' if tags else ''}
        {link}
      </div>
'''
    return html


def render_talks(ts):
    html = ""
    for y in sorted({t["year"] for t in ts}, reverse=True):
        rows = ""
        for t in [x for x in ts if x["year"] == y]:
            where = f' <span class="tk-place">{t["place"]}</span>' if t["place"] else ""
            title = f'<div class="tk-title">{t["title"]}</div>' if t["title"] else ""
            rows += (f'        <div class="talk-row"><span class="tk-role">{t["role"]}</span>'
                     f'<div><div class="tk-event">{t["event"]}</div>{title}</div>{where}</div>\n')
        html += f'      <div class="talk-year"><span>{y}</span></div>\n{rows}'
    return html
