#!/usr/bin/env bash
# Fast parallel/resumable downloader for large dataset files.
# Splits the remaining byte range into N chunks and fetches them concurrently,
# then concatenates. Requires only curl. Server must support HTTP range (206).
#
# Usage:  ./fast_download.sh <URL> <OUTFILE> [N_CONNECTIONS]
set -euo pipefail

URL="${1:?usage: fast_download.sh <URL> <OUTFILE> [N]}"
OUT="${2:?usage: fast_download.sh <URL> <OUTFILE> [N]}"
N="${3:-12}"

TOTAL=$(curl -sIL "$URL" | awk 'tolower($1)=="content-length:"{v=$2} END{gsub(/\r/,"",v); print v}')
[ -n "$TOTAL" ] || { echo "could not determine size"; exit 1; }
echo "total: $TOTAL bytes"

CUR=0; [ -f "$OUT" ] && CUR=$(stat -c %s "$OUT")
if [ "$CUR" -ge "$TOTAL" ]; then echo "already complete"; exit 0; fi
S0=$(( CUR > 1048576 ? CUR - 1048576 : 0 ))   # rewind 1MB for safety
[ -f "$OUT" ] && python -c "
with open('$OUT','r+b') as f: f.truncate($S0)"
echo "resuming from $S0 with $N connections"

REM=$(( TOTAL - S0 )); CHUNK=$(( (REM + N - 1) / N ))
rm -rf .dlparts; mkdir -p .dlparts
for i in $(seq 0 $((N-1))); do
  start=$(( S0 + i*CHUNK )); end=$(( start + CHUNK - 1 ))
  [ $end -ge $TOTAL ] && end=$(( TOTAL - 1 ))
  [ $start -gt $end ] && continue
  echo "$i $start $end" >> .dlparts/manifest
  curl -sL -f --retry 5 --retry-delay 2 -r ${start}-${end} -o ".dlparts/p$(printf %02d $i)" "$URL" &
done
wait

while read -r i start end; do
  f=".dlparts/p$(printf %02d "$i")"; exp=$(( end - start + 1 ))
  act=$(stat -c %s "$f" 2>/dev/null || echo 0)
  [ "$act" -eq "$exp" ] || { echo "part $i incomplete ($act/$exp); rerun to resume"; exit 1; }
done < .dlparts/manifest

for i in $(seq 0 $((N-1))); do
  f=".dlparts/p$(printf %02d $i)"; [ -f "$f" ] && cat "$f" >> "$OUT"
done
rm -rf .dlparts
FIN=$(stat -c %s "$OUT")
echo "final: $FIN / $TOTAL"
[ "$FIN" -eq "$TOTAL" ] && echo "COMPLETE" || { echo "MISMATCH — rerun to resume"; exit 1; }
