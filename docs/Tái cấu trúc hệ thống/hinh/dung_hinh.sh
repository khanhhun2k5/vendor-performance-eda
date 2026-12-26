#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in [5-7]_*.tex; do
  n=${f%.tex}
  xelatex -interaction=nonstopmode -halt-on-error -output-directory="$tmp" "$f" >"$tmp/$n.out" || { tail -25 "$tmp/$n.out"; exit 1; }
  cp "$tmp/$n.pdf" . && pdftoppm -r 200 -png -singlefile "$n.pdf" "$n"
  echo "$n: $(grep -c 'Missing character\|Overfull' "$tmp/$n.log" || true) cảnh báo"
done
