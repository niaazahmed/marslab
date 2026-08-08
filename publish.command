#!/bin/bash
# ---------------------------------------------------------------
#  MARS Lab website — publish
#  Double-click this file.
#  It pulls, rebuilds, SHOWS YOU WHAT IT FOUND, waits for your
#  confirmation, then commits and pushes.
# ---------------------------------------------------------------

cd "$(dirname "$0")" || exit 1

B=$(printf '\033[1m'); G=$(printf '\033[32m'); R=$(printf '\033[31m')
Y=$(printf '\033[33m'); C=$(printf '\033[36m'); N=$(printf '\033[0m')

echo ""
echo "${B}=========================================================${N}"
echo "${B}  MARS LAB — PUBLISH WEBSITE${N}"
echo "${B}=========================================================${N}"
echo ""

fail() { echo ""; echo "${R}✗ $1${N}"; echo ""
         echo "Press any key to close."; read -n 1 -s; exit 1; }

command -v git     >/dev/null 2>&1 || fail "git is not installed. Run: xcode-select --install"
command -v python3 >/dev/null 2>&1 || fail "python3 is not installed. Get it from python.org/downloads"
[ -d .git ] || fail "This folder is not connected to GitHub. See 'DEPLOY TO GITHUB.txt'."

# ---- count what is waiting in UPLOAD HERE, before rebuilding ----
U="UPLOAD HERE"
n_gal=$(find "$U/5 - Gallery Photos" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.heic' \) 2>/dev/null | wc -l | tr -d ' ')
# count project folders, skipping templates and anything on the ignore list
count_projects () {
  python3 - "$1" <<'PYEOF' 2>/dev/null || echo 0
import json, sys, pathlib
base = pathlib.Path(sys.argv[1])
try:
    ignore = set(json.loads(pathlib.Path("scripts/data.json").read_text()).get("ignore", []))
except Exception:
    ignore = set()
n = 0
if base.exists():
    for d in base.iterdir():
        if d.is_dir() and not d.name.startswith(("_", ".", "zz-")) and d.name not in ignore:
            n += 1
print(n)
PYEOF
}
n_fyp=$(count_projects "$U/1 - FYP Projects")
n_the=$(count_projects "$U/2 - MS and PhD Theses")
n_ind=$(count_projects "$U/6 - Industry Projects")
n_tlk=$(grep -cE '^(19|20)[0-9]{2} \|' "$U/8 - Talks and Keynotes/talks.txt" 2>/dev/null || echo 0)

echo "${B}[1/5] Pulling latest from GitHub...${N}"
git pull --no-rebase 2>&1 | sed 's/^/      /'
echo ""

echo "${B}[2/5] Rebuilding the site from your files...${N}"
echo ""
python3 scripts/update_site.py 2>&1 | sed 's/^/      /' || fail "The rebuild failed. Read the message above."
echo ""

# ---- what actually ended up on the pages --------------------------
p_gal=$(grep -c 'src: "' gallery.html 2>/dev/null || echo 0)
p_tlk=$(grep -c 'class="talk-row"' people/niaz-ahmed.html 2>/dev/null || echo 0)
p_fyp=$(grep -c 'proj-card' projects/fyp.html 2>/dev/null || echo 0)

echo "${B}[3/5] Checking what made it onto the site...${N}"
echo ""
printf "      %-26s %-14s %s\n" "" "IN FOLDERS" "ON THE SITE"
printf "      %-26s %-14s %s\n" "--------------------------" "----------" "-----------"
chk () { if [ "$2" = "$3" ]; then printf "      %-26s %-14s ${G}%s  ok${N}\n" "$1" "$2" "$3"
         else printf "      %-26s %-14s ${R}%s  MISMATCH${N}\n" "$1" "$2" "$3"; fi }
chk "Gallery photos"     "$n_gal" "$p_gal"
chk "Talks / keynotes"   "$n_tlk" "$p_tlk"
chk "FYP projects"       "$n_fyp" "$p_fyp"
echo ""
printf "      %-26s %s\n" "Theses folders"   "$n_the"
printf "      %-26s %s\n" "Industry folders" "$n_ind"
echo ""

BIG=$(find assets -type f -size +95M 2>/dev/null)
if [ -n "$BIG" ]; then
  echo "${R}      Files over GitHub's 100 MB limit:${N}"
  echo "$BIG" | sed 's/^/        /'
  fail "Remove or compress them, then run this again."
fi

# ---- show the changes and ASK before publishing -------------------
echo "${B}[4/5] Changes ready to publish${N}"
echo ""
git add -A

if git diff --cached --quiet; then
  echo "${Y}      Nothing has changed since the last publish.${N}"
  echo ""
  echo "      The site is already up to date with your files."
  echo ""
  echo "      If you just added something and expected to see it here,"
  echo "      check it is inside the 'UPLOAD HERE' folder — and look at"
  echo "      the table above to see whether the script found it."
  echo ""
  echo "Press any key to close."; read -n 1 -s; exit 0
fi

git diff --cached --name-status | sed 's/^/        /' | head -30
COUNT=$(git diff --cached --name-only | wc -l | tr -d ' ')
echo ""
echo "        ${COUNT} file(s) will be published."
echo ""
echo "${C}      Look at the table above. Do the numbers match what you expect?${N}"
echo ""
echo "${B}      Press  ENTER  to publish,  or  Ctrl+C  to stop.${N}"
read -r

echo ""
echo "${B}[5/5] Publishing...${N}"
git commit -q -m "Update website — $(date '+%d %b %Y %H:%M')" || fail "Commit failed."

if git push 2>&1 | sed 's/^/      /'; then
  echo ""
  echo "${G}=========================================================${N}"
  echo "${G}  PUBLISHED${N}"
  echo "${G}=========================================================${N}"
  echo ""
  echo "  Live in about a minute:"
  echo "  ${B}https://niaazahmed.github.io/marslab/${N}"
  echo ""
  echo "  ${Y}Important:${N} refresh with  ${B}Cmd + Shift + R${N}"
  echo "  A normal refresh often shows the old cached page."
else
  echo ""
  echo "${R}  Push failed.${N}"
  echo ""
  echo "  Asked for a password? It wants a Personal Access Token:"
  echo "    https://github.com/settings/tokens"
  echo "    Generate new token (classic) -> tick 'repo' -> Generate"
  echo ""
  echo "  Said 'Updates were rejected'? In Terminal run:"
  echo "    git pull --rebase"
  echo "  then double-click this file again."
fi

echo ""
echo "Press any key to close."
read -n 1 -s
