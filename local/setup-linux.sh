#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -f trainer.db ]; then gzip -dk trainer.db.gz; fi
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
if ! command -v stockfish >/dev/null && ! test -x sf/usr/games/stockfish; then
  curl -fSs https://deb.debian.org/debian/pool/main/s/stockfish/stockfish_17-1_amd64.deb -o stockfish.deb
  echo '05a3fc698931f7b8c5faf8cdf3e2212e2bb971ce35d468085570d6f025e57ea1  stockfish.deb' | sha256sum -c -
  dpkg-deb -x stockfish.deb sf
fi
exec .venv/bin/python app.py
