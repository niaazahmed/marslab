HOW TO UPDATE THE MARS LAB WEBSITE
==================================

THE SHORT VERSION
-----------------
  1. Put your files in the folders here
  2. Run this one command:

        cd "path/to/WebPage"
        python3 scripts/update_site.py

  That's it. The website updates itself.


ADDING A NEW FYP OR THESIS
--------------------------
  1. Copy the "_TEMPLATE (copy me)" folder
  2. Rename it to the project name
  3. Put the report in  report/   (PDF, Word or PowerPoint - all fine)
  4. Put any photos in  photos/   (or videos, or a poster PDF)
  5. Run the command above

  The script reads the report and works out the title, the student names,
  the year, and a short description from the abstract. It also picks a
  cover image - a real photo if there is one, otherwise the first page of
  a poster, otherwise a frame from a video, otherwise the report's own
  first page.

  Nothing needs renaming. Nothing needs resizing.


WHAT THE SCRIPT UPDATES AUTOMATICALLY
-------------------------------------
  · projects/fyp.html          all FYP cards
  · projects/theses.html       all thesis cards
  · projects.html              the counts on the three big cards
  · index.html                 the four numbers on the homepage
  · MARS-Lab-Content.xlsx      the spreadsheet
  · assets/                    reports converted to PDF, photos resized


IF YOU WANT TO CHANGE THE WORDING
---------------------------------
  Everything the script wrote lives in   scripts/data.json
  Edit the title, description, tags, status or year there, then run the
  command again. Your edits are kept - the script never overwrites an
  entry that already exists.

  Useful fields:
      "status"   "Ongoing" or "Completed"   (drives the green/grey badge)
      "year"     shown on the card
      "desc"     the paragraph on the card
      "doi"      add a link to a paper, and a Publication button appears


TO HIDE A PROJECT
-----------------
  Add its folder name to the "ignore" list at the top of
  scripts/data.json. It will be skipped from then on.


THINGS THE SCRIPT DOES NOT DO YET
---------------------------------
  These still need Claude, because there is no data for them yet:
      · Internship page details and the intern list
      · People page student profiles
      · Gallery captions
      · Your Google Scholar citation count and h-index

  Put the files in folders 3, 4 and 5 and ask Claude to wire them up.
