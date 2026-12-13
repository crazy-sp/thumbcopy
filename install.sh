#!/usr/bin/env bash
# thumbcopy installer for macOS and Linux.
#   curl -fsSL https://raw.githubusercontent.com/crazy-sp/thumbcopy/main/install.sh | bash
# Options:  --project   install into ./.claude/skills (this folder's project only) instead of ~/.claude/skills
#           --yes       never ask
# It downloads the latest release, puts the skill in Claude's skills folder, and runs setup (about 2 minutes).
set -euo pipefail

REPO="crazy-sp/thumbcopy"
DEST_ROOT="$HOME/.claude/skills"
YES=0
for a in "$@"; do
  case "$a" in
    --project) DEST_ROOT="$(pwd)/.claude/skills" ;;
    --yes|-y) YES=1 ;;
    *) echo "unknown option: $a"; exit 2 ;;
  esac
done
DEST="$DEST_ROOT/thumbcopy"

say()  { printf '\033[1;33m==>\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

# 1. Python 3.9+
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo
  echo "thumbcopy needs Python 3.9 or newer (free). Install it, then run this installer again:"
  if [ "$(uname)" = "Darwin" ]; then
    echo "  macOS:  download it from https://www.python.org/downloads/  (or: brew install python)"
  else
    echo "  Ubuntu/Debian:  sudo apt install python3 python3-venv python3-pip"
    echo "  Fedora:         sudo dnf install python3"
    echo "  Arch:           sudo pacman -S python"
  fi
  exit 1
fi
say "using $("$PY" --version 2>&1) ($(command -v "$PY"))"

# 2. get the skill (latest release zip, or a local folder when THUMBCOPY_SOURCE is set)
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ -n "${THUMBCOPY_SOURCE:-}" ]; then
  SRC="$THUMBCOPY_SOURCE"
  [ -f "$SRC/SKILL.md" ] || die "THUMBCOPY_SOURCE has no SKILL.md: $SRC"
else
  URL="https://github.com/$REPO/releases/latest/download/thumbcopy.zip"
  say "downloading $URL"
  if command -v curl >/dev/null 2>&1; then curl -fsSL "$URL" -o "$TMP/thumbcopy.zip"
  elif command -v wget >/dev/null 2>&1; then wget -q "$URL" -O "$TMP/thumbcopy.zip"
  else "$PY" -c "import urllib.request,sys; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])" "$URL" "$TMP/thumbcopy.zip"
  fi
  # verify the download against the release's published SHA-256 fingerprint
  SUMS_URL="https://github.com/$REPO/releases/latest/download/SHA256SUMS.txt"
  if curl -fsSL "$SUMS_URL" -o "$TMP/SHA256SUMS.txt" 2>/dev/null; then
    WANT="$(awk '/thumbcopy.zip/{print $1}' "$TMP/SHA256SUMS.txt")"
    GOT="$("$PY" -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$TMP/thumbcopy.zip")"
    [ -n "$WANT" ] && [ "$WANT" = "$GOT" ] || die "the download's fingerprint doesn't match (corrupted or tampered). Nothing was installed. Try again."
    say "download verified (SHA-256)"
  fi
  "$PY" -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$TMP/thumbcopy.zip" "$TMP/x"
  SRC="$TMP/x/thumbcopy"
  [ -f "$SRC/SKILL.md" ] || die "the download did not contain the skill; try again or download the zip by hand from https://github.com/$REPO/releases"
fi

# 3. put it in Claude's skills folder (an older copy is kept as a backup)
mkdir -p "$DEST_ROOT"
if [ -L "$DEST" ]; then
  die "$DEST is a symlink (a developer install). Remove it first if you want the released version."
fi
if [ -e "$DEST" ]; then
  BK="${THUMBCOPY_HOME:-$HOME/.thumbcopy}/backups/skill-$(date +%Y%m%d-%H%M%S)"   # outside the skills folder: no duplicate skill
  mkdir -p "$(dirname "$BK")"
  say "updating: the old copy is kept at $BK"
  mv "$DEST" "$BK"
fi
cp -R "$SRC" "$DEST"
say "skill installed: $DEST"

# 4. one-time setup: Python environment, free fonts, face model, map, self-test
say "running setup (about 2 minutes, downloads ~150 MB once)"
"$PY" "$DEST/scripts/setup.py" || die "setup reported a problem (see above). Run the installer again, or open an issue with the output: https://github.com/$REPO/issues"

cat <<MSG

  thumbcopy is ready.
  Open Claude Code in any folder and type, for example:

    /thumbcopy make a thumbnail for my video "I built a game with Claude"
    /thumbcopy copy the thumbnails in ~/Desktop/refs for my video about budgeting

  Problems?  run:  "${THUMBCOPY_HOME:-$HOME/.thumbcopy}/venv/bin/python" "$DEST/scripts/doctor.py"
  and see https://github.com/$REPO#troubleshooting
MSG
