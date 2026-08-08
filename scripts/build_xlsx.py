"""Rebuild MARS-Lab-Content.xlsx from scripts/data.json (called by update_site.py)."""
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
TEAL = "FF105850"; YEL = "FFFFF2CC"
HDR  = Font(name="Arial", size=10, bold=True, color="FFFFFFFF")
BODY = Font(name="Arial", size=10)
NOTE = Font(name="Arial", size=9, italic=True, color="FF6D8481")
TITLE= Font(name="Arial", size=14, bold=True, color=TEAL)
FH   = PatternFill("solid", fgColor=TEAL); FY = PatternFill("solid", fgColor=YEL)
t = Side(style="thin", color="FFCCCCCC"); BOX = Border(t, t, t, t)


def _sheet(wb, name, title, note, cols, widths, rows, blanks=6, dv=None):
    ws = wb.create_sheet(name)
    ws["A1"] = title; ws["A1"].font = TITLE
    ws["A2"] = note;  ws["A2"].font = NOTE
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(cols))
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="top"); ws.row_dimensions[2].height = 28
    for i, c in enumerate(cols, 1):
        x = ws.cell(row=4, column=i, value=c); x.font = HDR; x.fill = FH; x.border = BOX
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = widths[i-1]
    ws.row_dimensions[4].height = 32
    r = 5
    for row in rows:
        for i, v in enumerate(row, 1):
            x = ws.cell(row=r, column=i, value=v); x.font = BODY; x.border = BOX
            x.alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    for rr in range(r, r + blanks):
        for i in range(1, len(cols) + 1):
            x = ws.cell(row=rr, column=i); x.font = BODY; x.fill = FY; x.border = BOX
    if dv:
        col, opts = dv
        v = DataValidation(type="list", formula1='"%s"' % ",".join(opts), allow_blank=True)
        ws.add_data_validation(v); v.add(f"{col}5:{col}{r+blanks}")
    ws.freeze_panes = ws["A5"]
    return ws


def build(DATA):
    wb = Workbook(); wb.remove(wb["Sheet"])

    ws = wb.create_sheet("READ ME FIRST")
    ws["A1"] = "MARS Lab — Website Content"; ws["A1"].font = Font(name="Arial", size=16, bold=True, color=TEAL)
    ws.column_dimensions["A"].width = 104
    for i, line in enumerate([
        "", "This file is generated from the UPLOAD HERE folder. It reflects what is currently on the website.",
        "", "TO CHANGE THE WEBSITE:",
        "   Edit scripts/data.json, or add/edit folders in 'UPLOAD HERE', then run:",
        "        python3 scripts/update_site.py",
        "", "The white rows below are live site content. Yellow rows are free for you to add to —",
        "tell Claude after filling them and it will fold them into the site.",
        "", "STILL NEEDED:",
        "   • Google Scholar citation count and h-index",
        "   • Summer 2026 internship details and intern list",
        "   • People photos and student bios for the People page",
        "   • Gallery photos",
    ], start=2):
        c = ws.cell(row=i, column=1, value=line)
        c.font = Font(name="Arial", size=11, bold=True, color=TEAL) if line.endswith(":") else Font(name="Arial", size=10)

    _sheet(wb, "FYP Projects", "Final Year Projects",
           "Live site content. Add new projects in the yellow rows, or create a folder under 'UPLOAD HERE/1 - FYP Projects'.",
           ["Project Title", "Status", "Year", "Students", "Description", "Tags", "Folder"],
           [40, 12, 8, 34, 62, 24, 30],
           [[i["title"], i["status"], i["year"], i["students"], i["desc"],
             ", ".join(t for t, _ in i["tags"]), i["folder"]] for i in DATA["fyp"]],
           dv=("B", ["Ongoing", "Completed"]))

    _sheet(wb, "MS-PhD Theses", "MS / PhD Theses", "Live site content.",
           ["Thesis Title", "Degree", "Status", "Year", "Student", "Description", "Tags", "Folder"],
           [40, 9, 12, 8, 26, 62, 24, 30],
           [[i["title"], i.get("degree", "MS"), i["status"], i["year"], i["students"], i["desc"],
             ", ".join(t for t, _ in i["tags"]), i["folder"]] for i in DATA["theses"]],
           dv=("C", ["Ongoing", "Completed"]))

    students = []
    for i in DATA["fyp"]:
        for s in i["students"].split(","):
            students.append([s.strip(), "Undergraduate Researcher", i["title"], i["year"], "Alumni", "", ""])
    for i in DATA["theses"]:
        for s in i["students"].split(","):
            students.append([s.strip(), i.get("degree", "MS") + " Student", i["title"], i["year"], "Alumni", "", ""])
    _sheet(wb, "People", "Lab Members",
           "Auto-generated from the project reports. Set Status to Current for anyone still in the lab, and add photos to UPLOAD HERE/4 - People Photos.",
           ["Full Name", "Role", "Project / Thesis", "Year", "Status", "Email", "Photo File"],
           [26, 24, 44, 8, 12, 28, 22], students, blanks=10,
           dv=("E", ["Current", "Alumni"]))

    _sheet(wb, "Internships", "Summer Internship 2026",
           "Not yet filled in. One row per intern.",
           ["Year", "Intern Name", "University", "Degree & Year", "Project", "Outcome"],
           [8, 26, 32, 18, 40, 40], [], blanks=14)

    _sheet(wb, "Gallery", "Gallery Photos",
           "Upload photos to UPLOAD HERE/5 - Gallery Photos, then list captions here.",
           ["Photo File", "Category", "Caption", "Date / Event"],
           [30, 20, 56, 22], [], blanks=16,
           dv=("B", ["Vehicles", "Field Tests", "Lab", "Team", "Events", "Internship"]))

    out = ROOT / "MARS-Lab-Content.xlsx"
    wb.save(out)
    return out
