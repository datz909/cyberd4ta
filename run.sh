#!/usr/bin/env sh
# CYBERD4TA - lanceur Linux / macOS (aucune installation requise : Python 3.8+ suffit)
cd "$(dirname "$0")" || exit 1
for py in python3 python py; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(0 if sys.version_info>=(3,8) else 1)' 2>/dev/null; then
    exec "$py" cyberd4ta.py "$@"
  fi
done
echo "[x] Python 3.8+ introuvable."
echo "    Debian/Ubuntu : sudo apt install python3"
echo "    macOS         : brew install python   (ou https://www.python.org/downloads/)"
exit 1
