#!/usr/bin/env python3
"""
MARS Lab — rebuild the website from the UPLOAD HERE folder + scripts/data.json

    python3 scripts/update_site.py

What it does
  1. Copies every report into assets/pdf/theses/ (converting Word to PDF)
  2. Optimises photos into assets/img/projects/ ; pulls a frame from any video
     and renders the first page of any poster PDF as an image
  3. Regenerates projects/fyp.html and projects/theses.html
  4. Updates the counts on projects.html and index.html
  5. Refreshes MARS-Lab-Content.xlsx
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UP   = ROOT / "UPLOAD HERE"
IMGD = ROOT / "assets/img/projects"
PDFD = ROOT / "assets/pdf/theses"
DATA = json.loads((ROOT / "scripts/data.json").read_text())

IMG_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".tif", ".tiff"}
VID_EXT = {".mp4", ".mov", ".avi", ".mkv", ".m4v"}

try:
    from PIL import Image
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except Exception: pass
except Exception:
    Image = None

ICONS = {
 'gauge':'<svg viewBox="0 0 24 24"><path d="M3.5 17a9 9 0 1 1 17 0"/><path d="M12 17l4.5-5"/><circle cx="12" cy="17" r="1.4"/><path d="M3.5 17h2M18.5 17h2M12 6V4"/></svg>',
 'signal':'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="2"/><path d="M8.5 8.5a5 5 0 0 0 0 7M15.5 15.5a5 5 0 0 0 0-7"/><path d="M5.6 5.6a9 9 0 0 0 0 12.8M18.4 18.4a9 9 0 0 0 0-12.8"/></svg>',
 'rov':'<svg viewBox="0 0 24 24"><rect x="3" y="8" width="14" height="8" rx="3"/><path d="M17 10.5h3l1.5 1.5L20 13.5h-3"/><circle cx="7.5" cy="12" r="1.4"/><path d="M6 8V5.5M12 8V6M6 16v2.5M12 16v2"/></svg>',
 'drone':'<svg viewBox="0 0 24 24"><rect x="9" y="9" width="6" height="6" rx="1.5"/><path d="M9 9 5 5M15 9l4-4M9 15l-4 4M15 15l4 4"/><circle cx="4" cy="4" r="2.2"/><circle cx="20" cy="4" r="2.2"/><circle cx="4" cy="20" r="2.2"/><circle cx="20" cy="20" r="2.2"/></svg>',
 'bolt':'<svg viewBox="0 0 24 24"><path d="M13.5 2 4 13.5h6L9.5 22 20 10.5h-6.5z"/></svg>',
 'brain':'<svg viewBox="0 0 24 24"><path d="M12 5.5a3 3 0 0 0-5.6-1.5A2.8 2.8 0 0 0 4 8.4a3 3 0 0 0 .6 4.6A2.8 2.8 0 0 0 7 17.6a3 3 0 0 0 5 1.6z"/><path d="M12 5.5a3 3 0 0 1 5.6-1.5A2.8 2.8 0 0 1 20 8.4a3 3 0 0 1-.6 4.6A2.8 2.8 0 0 1 17 17.6a3 3 0 0 1-5 1.6z"/><path d="M12 5.5v13.7"/></svg>',
 'heart':'<svg viewBox="0 0 24 24"><path d="M20.4 5.9a5 5 0 0 0-7.1 0L12 7.2l-1.3-1.3a5 5 0 1 0-7.1 7.1L12 21.3l8.4-8.3a5 5 0 0 0 0-7.1z"/><path d="M2.5 12.5h4l1.5-2.5 2 4.5 1.8-3.5 1.2 1.5h3"/></svg>',
 'wheel':'<svg viewBox="0 0 24 24"><circle cx="11" cy="15" r="6"/><circle cx="11" cy="15" r="1.6"/><path d="M15 4.5h3.5M17 4.5v5.5l-3.5 3"/><path d="M5.5 6.5h4"/></svg>',
 'car':'<svg viewBox="0 0 24 24"><path d="M3 14.5h18M4.5 14.5 6.2 9a2 2 0 0 1 1.9-1.4h7.8A2 2 0 0 1 17.8 9l1.7 5.5"/><rect x="3" y="14.5" width="18" height="4" rx="1.5"/><circle cx="7" cy="18.5" r="1.6"/><circle cx="17" cy="18.5" r="1.6"/></svg>',
 'bike':'<svg viewBox="0 0 24 24"><circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/><path d="M5.5 17 9 8h4l3 9M9 8h6M13 8l2.5 4"/></svg>',
 'thesis':'<svg viewBox="0 0 24 24"><path d="M4 4.5A1.5 1.5 0 0 1 5.5 3H19v18H5.5A1.5 1.5 0 0 1 4 19.5z"/><path d="M4 17h15"/><path d="M8.5 8h6M8.5 11.5h6"/></svg>',
}


def save_img(im, out, px=1500):
    if im.mode in ("RGBA", "P", "LA"):
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1] if im.mode in ("RGBA", "LA") else None)
        im = bg
    im = im.convert("RGB"); im.thumbnail((px, px))
    im.save(out, quality=86, optimize=True)


def make_thumb(folder: Path, slug: str):
    """Best available image: real photo > video frame > poster PDF page."""
    IMGD.mkdir(parents=True, exist_ok=True)
    out = IMGD / f"{slug}.jpg"
    pdir = folder / "photos"
    if not pdir.exists(): return None
    files = sorted(pdir.iterdir())

    for f in files:                                   # 1. a real photo
        if f.suffix.lower() in IMG_EXT and Image:
            try: save_img(Image.open(f), out); return out
            except Exception: pass
    for f in files:                                   # 2. poster PDF, page 1
        if f.suffix.lower() == ".pdf":
            if pdf_page_to_jpg(f, out, slug): return out
    for f in files:                                   # 3. frame from a video
        if f.suffix.lower() in VID_EXT:
            try:
                subprocess.run(["ffmpeg","-y","-loglevel","error","-ss","2","-i",str(f),
                                "-frames:v","1","-q:v","3",str(out)], check=True, timeout=180)
                if out.exists(): return out
            except Exception as e: print(f"   ! video frame failed ({f.name}): {e}")
    return None


def pdf_page_to_jpg(src: Path, out: Path, slug: str) -> bool:
    """Render page 1 of a PDF to a web-sized JPEG (temp files go to a scratch dir)."""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "pg"
        try:
            subprocess.run(["pdftoppm", "-jpeg", "-r", "120", "-f", "1", "-l", "1",
                            str(src), str(tmp)], check=True, capture_output=True, timeout=180)
            made = next(Path(td).glob("pg*.jpg"), None)
            if made and Image:
                save_img(Image.open(made), out)
                return True
        except Exception as e:
            print(f"   ! poster render failed ({src.name}): {e}")
    return False


def copy_report(folder: Path, slug: str):
    PDFD.mkdir(parents=True, exist_ok=True)
    rdir = folder / "report"
    if not rdir.exists(): return None
    for f in sorted(rdir.iterdir()):
        s = f.suffix.lower()
        if s == ".pdf":
            out = PDFD / f"{slug}.pdf"; shutil.copy2(f, out)
        elif s in (".docx", ".doc", ".pptx", ".ppt"):
            subprocess.run(["soffice","--headless","--convert-to","pdf","--outdir",
                            str(PDFD), str(f)], capture_output=True, timeout=420)
            made = PDFD / (f.stem + ".pdf")
            out = PDFD / f"{slug}.pdf"
            if made.exists(): made.replace(out)
            else: continue
        else:
            continue
        mb = out.stat().st_size / 1e6
        if mb > 95:
            print(f"   ! {out.name} is {mb:.0f} MB — exceeds GitHub's 100 MB limit")
        return out
    return None


def card(it, pre, thumb, report):
    tags = "".join(f'<span class="tag{" aerial" if a else ""}">{t}</span>' for t, a in it["tags"])
    thumb_html = (f'<div class="proj-thumb"><img src="{pre}{thumb}" alt="{it["title"]}" loading="lazy"></div>'
                  if thumb else f'<div class="proj-thumb empty">{ICONS.get(it["icon"], ICONS["thesis"])}</div>')
    who = "Student" if it.get("degree") else "Team"
    team = f'<strong>{who}:</strong> {it["students"]} &nbsp;·&nbsp; <strong>Supervisor:</strong> Dr. Niaz Ahmed'
    if it.get("cosup"): team += f', {it["cosup"]}'
    meta = f'{it.get("degree","FYP")} Thesis · {it["year"]}' if it.get("degree") else f'FYP · {it["year"]}'
    links = f'            <a href="{pre}{report}">Report (PDF)</a>\n' if report else ""
    if it.get("doi"): links += f'            <a href="{it["doi"]}">Publication</a>\n'
    return f'''      <div class="card proj-card">
        {thumb_html}
        <div class="proj-body">
          <div class="proj-meta">
            <span class="status {it["status"].lower()}">{it["status"]}</span>
            <span class="proj-year">{meta}</span>
          </div>
          <h3>{it["title"]}</h3>
          <p>{it["desc"]}</p>
          <div class="tag-row">{tags}</div>
          <div class="proj-team">{team}</div>
          <div class="proj-links">
{links}          </div>
        </div>
      </div>
'''


def build_industry(assets):
    """Regenerate projects/industry.html cards."""
    items = DATA.get("industry", [])
    if not items: return 0
    cards = ""
    for i in items:
        tags = "".join(f'<span class="tag">{t}</span>' for t, _ in i.get("tags", []))
        th, rp = assets.get(i["slug"], (None, None))
        thumb = (f'<div class="proj-thumb"><img src="../{th}" alt="{i["title"]}" loading="lazy"></div>'
                 if th else f'<div class="proj-thumb empty">{ICONS.get(i["icon"], ICONS["gauge"])}</div>')
        people = f'<strong>Researcher:</strong> {i["researchers"]}' if i.get("researchers") else ""
        if i.get("past_researchers"):
            people += f' &nbsp;·&nbsp; <strong>Previously:</strong> {i["past_researchers"]}'
        people += ' &nbsp;·&nbsp; <strong>Supervisor:</strong> Dr. Niaz Ahmed'
        links = ""
        if i.get("confidential"):
            links = '            <span class="proj-year" style="padding:7px 0">Report not public — industry confidential</span>\n'
        elif rp:
            links = f'            <a href="../{rp}">Report (PDF)</a>\n'
        cards += f'''      <div class="card proj-card">
        {thumb}
        <div class="proj-body">
          <div class="proj-meta">
            <span class="status {i["status"].lower()}">{i["status"]}</span>
            <span class="proj-year">{i.get("partner","")} · {i.get("year","")}</span>
          </div>
          <h3>{i["title"]}</h3>
          <p>{i["desc"]}</p>
          <div class="tag-row">{tags}</div>
          <div class="proj-team">{people}</div>
          <div class="proj-links">
{links}          </div>
        </div>
      </div>
'''
    replace_grid(ROOT/"projects/industry.html", '<div class="eyebrow">Industry</div>', cards)
    return len(items)


def build_people():
    """Regenerate people.html rosters from the project data."""
    p = ROOT / "people.html"; s = p.read_text()

    # --- graduate students (from theses) ---
    grads = ""
    for i in DATA["theses"]:
        for n in [x.strip() for x in i["students"].split(",") if x.strip()]:
            grads += (f'      <div class="name-row"><span class="nr-name">{n}</span>'
                      f'<span class="nr-role">{i.get("degree","MS")} Student</span>'
                      f'<span class="nr-note">{i["title"]}</span></div>\n')
    if not grads:
        grads = '      <p class="section-sub" style="margin:0">No graduate students listed yet.</p>\n'

    # --- research assistants (from industry projects) ---
    ras = ""
    for i in DATA.get("industry", []):
        for n in [x.strip() for x in i.get("researchers", "").split(",") if x.strip()]:
            ras += (f'      <div class="name-row"><span class="nr-name">{n}</span>'
                    f'<span class="nr-role">Research Assistant</span>'
                    f'<span class="nr-note">{i.get("partner","")} — {i["title"]}</span></div>\n')
        for n in [x.strip() for x in i.get("past_researchers", "").split(",") if x.strip()]:
            ras += (f'      <div class="name-row"><span class="nr-name">{n}</span>'
                    f'<span class="nr-role">Former RA</span>'
                    f'<span class="nr-note">{i.get("partner","")} — {i["title"]}</span></div>\n')
    if not ras:
        ras = '      <p class="section-sub" style="margin:0">No research assistants listed yet.</p>\n'

    # --- undergraduates, grouped by project ---
    ug, n_ug = "", set()
    for i in sorted(DATA["fyp"], key=lambda x: x.get("year", ""), reverse=True):
        names = [x.strip() for x in i["students"].split(",") if x.strip()]
        if not names: continue
        n_ug.update(names)
        chips = "".join(f'<span>{n}</span>' for n in names)
        ug += (f'''      <div class="roster-group">
        <h3>{i["title"]}</h3>
        <div class="rg-meta">{i["status"]} · {i.get("year","")}</div>
        <div class="roster-names">{chips}</div>
      </div>
''')

    def swap(marker, html, tag='<div class="name-list">'):
        nonlocal s
        a = s.find(marker)
        a = s.find(tag, a)
        end_tag = '    </div>\n  </div>\n</section>'
        b = s.find(end_tag, a)
        s = s[:a] + tag + "\n" + html + s[b:]

    swap('<div class="eyebrow">Graduate Research</div>', grads)
    swap('<div class="eyebrow">Industry</div>', ras)
    swap('<div class="eyebrow">Undergraduate</div>', ug, '<div class="roster">')
    s = re.sub(r'(<span id="ug-count">)[^<]*(</span>)', rf'\g<1>{len(n_ug)}\g<2>', s)
    p.write_text(s)
    return len(n_ug)


def replace_grid(path: Path, marker: str, html: str):
    """Replace the contents of the grid that follows a given section marker."""
    s = path.read_text()
    i = s.find(marker)
    if i < 0: print(f"   ! marker not found in {path.name}: {marker}"); return
    a = s.find('<div class="grid grid-2">', i)
    b = s.find('    </div>\n  </div>\n</section>', a)
    path.write_text(s[:a] + '<div class="grid grid-2">\n' + html + s[b:])


def main():
    print("=" * 62); print("MARS LAB — SITE UPDATE"); print("=" * 62)

    # --- auto-discover any new project folders -------------------------
    try:
        import extract
        new = extract.discover(DATA)
        if new:
            (ROOT / "scripts/data.json").write_text(json.dumps(DATA, indent=2))
            print(f"   {len(new)} new item(s) added to scripts/data.json — "
                  f"review the wording there if you want to tidy it\n")
    except Exception as e:
        print(f"   ! auto-discovery skipped: {e}")

    assets = {}

    FOLDERS = {"fyp": "1 - FYP Projects", "theses": "2 - MS and PhD Theses",
               "industry": "6 - Industry Projects"}
    for group in ("fyp", "theses", "industry"):
        base = UP / FOLDERS[group]
        for it in DATA.get(group, []):
            d = base / it["folder"]
            if not d.exists():
                print(f" · {it['folder']:<42} FOLDER MISSING"); continue
            th = make_thumb(d, it["slug"])
            rp = copy_report(d, it["slug"])
            if th is None and rp is not None:
                cand = IMGD / f"{it['slug']}.jpg"
                if pdf_page_to_jpg(rp, cand, it["slug"]): th = cand
            assets[it["slug"]] = (
                f"assets/img/projects/{th.name}" if th else None,
                f"assets/pdf/theses/{rp.name}" if rp else None)
            print(f" · {it['folder']:<42} img={'y' if th else '-'} pdf={'y' if rp else '-'}")

    pre = "../"
    ong = "".join(card(i, pre, *assets.get(i["slug"], (None, None)))
                  for i in DATA["fyp"] if i["status"] == "Ongoing")
    com = "".join(card(i, pre, *assets.get(i["slug"], (None, None)))
                  for i in DATA["fyp"] if i["status"] == "Completed")
    replace_grid(ROOT/"projects/fyp.html", '<div class="eyebrow">In Progress</div>', ong)
    replace_grid(ROOT/"projects/fyp.html", '<div class="eyebrow">Delivered</div>', com)

    th = "".join(card(i, pre, *assets.get(i["slug"], (None, None))) for i in DATA["theses"])
    replace_grid(ROOT/"projects/theses.html", '<div class="eyebrow">Graduate Research</div>', th)

    try:
        n_ind = build_industry(assets)
        if n_ind: print(f"\n · industry projects: {n_ind}")
    except Exception as e:
        print(f"\n · industry page skipped ({e})")
    try:
        n_ug = build_people()
        print(f" · people page: {n_ug} undergraduates listed")
    except Exception as e:
        print(f" · people page skipped ({e})")

    n_fyp   = len(DATA["fyp"])
    n_th    = len(DATA["theses"])
    n_ong   = sum(1 for i in DATA["fyp"] + DATA["theses"] if i["status"] == "Ongoing")
    n_done  = sum(1 for i in DATA["fyp"] + DATA["theses"] if i["status"] == "Completed")
    n_stud  = len({s.strip() for i in DATA["fyp"] for s in i["students"].split(",")})
    n_grad  = len({s.strip() for i in DATA["theses"] for s in i["students"].split(",")})

    p = ROOT/"projects.html"; s = p.read_text()
    s = re.sub(r'(href="projects/fyp\.html".*?<b>)[^<]*(</b><span>)[^<]*',
               rf'\g<1>{n_fyp}\g<2>Projects supervised', s, flags=re.S)
    s = re.sub(r'(href="projects/theses\.html".*?<b>)[^<]*(</b><span>)[^<]*',
               rf'\g<1>{n_th}\g<2>{"Thesis" if n_th==1 else "Theses"} supervised', s, flags=re.S)
    p.write_text(s)

    p = ROOT/"index.html"; s2 = p.read_text()
    def stat(label, val, note=None):
        nonlocal s2
        pat = r'(<div class="stat-label">%s</div>\s*<div class="stat-value">)[^<]*(</div>)' % re.escape(label)
        s2 = re.sub(pat, rf'\g<1>{val}\g<2>', s2)
        if note:
            s2 = re.sub(r'(<div class="stat-label">%s</div>.*?<div class="stat-sub">)[^<]*(</div>)' % re.escape(label),
                        rf'\g<1>{note}\g<2>', s2, flags=re.S)
    # homepage project cards: ongoing first, topped up with recent completed
    ong_items = [i for i in DATA["fyp"] + DATA["theses"] if i["status"] == "Ongoing"]
    rest = sorted([i for i in DATA["fyp"] + DATA["theses"] if i["status"] == "Completed"],
                  key=lambda x: x.get("year", ""), reverse=True)
    show = (ong_items + rest)[:3]
    sub = ("What the lab is building right now."
           if len(ong_items) >= 3 else
           "What the lab is building now, and what it recently delivered.")
    cards = ""
    for i in show:
        cat  = i["tags"][0][0] if i.get("tags") else "Research"
        page = "projects/theses.html" if i.get("degree") else "projects/fyp.html"
        short = i["desc"] if len(i["desc"]) < 175 else i["desc"][:172].rsplit(" ", 1)[0] + "…"
        cards += f'''      <div class="card highlight-card">
        <div class="proj-meta" style="margin-bottom:10px">
          <span class="status {i["status"].lower()}">{i["status"]}</span>
          <span class="proj-year">{cat} · {i.get("year","")}</span>
        </div>
        <h3>{i["title"]}</h3>
        <p>{short}</p>
        <a class="more" href="{page}">See project &rarr;</a>
      </div>
'''
    a = s2.find('<div class="eyebrow">Current Work</div>')
    a = s2.find('<div class="grid grid-3">', a)
    b = s2.find('    </div>\n  </div>\n</section>', a)
    s2 = s2[:a] + '<div class="grid grid-3">\n' + cards + s2[b:]
    s2 = re.sub(r'(<h2 class="section-title">Ongoing Projects</h2>\s*<p class="section-sub">)[^<]*',
                rf'\g<1>{sub}', s2)

    stat("Graduate Students", n_grad, "MS &amp; PhD researchers")
    stat("Undergraduates", n_stud, "FYP students supervised")
    stat("Ongoing Projects", n_ong, "currently running")
    stat("Completed Projects", n_done, "delivered")
    p.write_text(s2)

    # --- teaching + talks ----------------------------------------------
    try:
        import teaching
        cs, ts = teaching.courses(), teaching.talks()
        prof = ROOT / "people/niaz-ahmed.html"; ps = prof.read_text()

        def put(marker, tag, html):
            nonlocal_ = None
            a = ps.find(marker); a = ps.find(tag, a)
            b = ps.find('    </div>\n  </div>\n</section>', a)
            return ps[:a] + tag + "\n" + html + ps[b:]

        if cs:
            ps = put('<div class="eyebrow">Teaching</div>', '<div class="grid grid-3">',
                     teaching.render_courses(cs))
        if ts:
            ps = put('<div class="eyebrow">Speaking</div>', '<div class="talks">',
                     teaching.render_talks(ts))
        prof.write_text(ps)

        # keep the profile Keynotes stat honest
        n_key = sum(1 for t in ts if "keynote" in t["role"].lower())
        if n_key:
            ps = prof.read_text()
            ps = re.sub(r'(<div class="stat-label">Keynotes</div>\s*<div class="stat-value">)[^<]*(</div>)',
                        rf'\g<1>{n_key}\g<2>', ps)
            prof.write_text(ps)
        print(f"\n · teaching: {len(cs)} course(s) · talks: {len(ts)} ({n_key} keynotes)")
    except Exception as e:
        print(f"\n · teaching/talks skipped ({e})")

    # --- gallery photos ------------------------------------------------
    try:
        import gallery
        photos = gallery.build()
        if photos:
            gallery.inject(photos)
            print(f"\n · gallery: {len(photos)} photo(s)")
    except Exception as e:
        print(f"\n · gallery skipped ({e})")

    try:
        import build_xlsx; build_xlsx.build(DATA)
        print("\n · spreadsheet refreshed")
    except Exception as e:
        print(f"\n · spreadsheet skipped ({e})")

    print(f"\nFYP {n_fyp} ({n_ong} ongoing, {n_done - n_th if n_th else n_done} completed) · "
          f"theses {n_th} · {n_stud} undergrads · {n_grad} grad students")
    print("Done.")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT/"scripts")); main()
