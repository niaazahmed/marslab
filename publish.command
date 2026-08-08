#!/bin/bash
# ---------------------------------------------------------------
#  MARS Lab website — one-click publish
#  Double-click this file. It pulls, rebuilds, commits and pushes.
# ---------------------------------------------------------------

cd "$(dirname "$0")" || exit 1

B=$(printf '\033[1m'); G=$(printf '\033[32m'); R=$(printf '\033[31m')
Y=$(printf '\033[33m'); N=$(printf '\033[0m')

echo ""
echo "${B}=====================================================${N}"
echo "${B}  MARS LAB — PUBLISH WEBSITE${N}"
echo "${B}=====================================================${N}"
echo "  Folder: $(pwd)"
echo ""

fail() { echo ""; echo "${R}✗ $1${N}"; echo ""
         echo "Press any key to close."; read -n 1 -s; exit 1; }

# ---- checks -----------------------------------------------------
command -v git >/dev/null 2>&1 || fail "git is not installed. Install Xcode tools: xcode-select --install"
command -v python3 >/dev/null 2>&1 || fail "python3 is not installed. Get it from python.org/downloads"
[ -d .git ] || fail "This folder is not connected to GitHub. See 'DEPLOY TO GITHUB.txt'."

# ---- 1. pull ----------------------------------------------------
echo "${B}[1/4] Pulling latest from GitHub...${N}"
if git pull --no-rebase 2>&1 | sed 's/^/      /'; then
  echo "${G}      done${N}"
else
  echo "${Y}      pull had trouble — continuing anyway${N}"
fi
echo ""

# ---- 2. rebuild -------------------------------------------------
echo "${B}[2/4] Rebuilding the site from your files...${N}"
echo ""
python3 scripts/update_site.py 2>&1 | sed 's/^/      /' || fail "The rebuild failed. Read the message above."
echo ""

# ---- 3. safety: oversized files ---------------------------------
echo "${B}[3/4] Checking file sizes...${N}"
BIG=$(find assets -type f -size +95M 2>/dev/null)
if [ -n "$BIG" ]; then
  echo "${R}      These files are over GitHub's 100 MB limit:${N}"
  echo "$BIG" | sed 's/^/        /'
  fail "Remove or compress them, then run this again."
fi
echo "${G}      all files within limits${N}"
echo ""

# ---- 4. commit and push -----------------------------------------
echo "${B}[4/4] Publishing...${N}"
git add -A

if git diff --cached --quiet; then
  echo "${Y}      Nothing changed — site is already up to date.${N}"
  echo ""
  echo "      If you added files, check they are inside 'UPLOAD HERE'."
  echo ""
  echo "Press any key to close."; read -n 1 -s; exit 0
fi

echo "      Changes to publish:"
git diff --cached --name-status | head -25 | sed 's/^/        /'
COUNT=$(git diff --cached --name-only | wc -l | tr -d ' ')
echo "        (${COUNT} file(s) total)"
echo ""

git commit -q -m "Update website — $(date '+%d %b %Y')" || fail "Commit failed."

echo "      Uploading to GitHub..."
if git push 2>&1 | sed 's/^/      /'; then
  echo ""
  echo "${G}=====================================================${N}"
  echo "${G}  PUBLISHED${N}"
  echo "${G}=====================================================${N}"
  echo ""
  echo "  Your site updates in about a minute:"
  echo "  ${B}https://niaazahmed.github.io/marslab/${N}"
  echo ""
  echo "  Refresh with Cmd+Shift+R to see changes immediately."
else
  echo ""
  echo "${R}  Push failed.${N}"
  echo ""
  echo "  If it asked for a password, it wants a Personal Access Token:"
  echo "    https://github.com/settings/tokens"
  echo "    Generate new token (classic) -> tick 'repo' -> Generate"
  echo ""
  echo "  If it said 'Updates were rejected', run in Terminal:"
  echo "    git pull --rebase    then double-click this file again."
fi

echo ""
echo "Press any key to close."
read -n 1 -s
