#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
mkdir -p outputs/sqlite_dq
target=outputs/sqlite_dq/staging.db
if [ -e "$target" ]; then echo "Đã có $target. Dùng lại hoặc đổi tên trước khi nạp mới."; exit 1; fi
work=$(mktemp -d outputs/sqlite_dq/tmp.XXXXXX)
sqlite3 -bail "$work/raw.db" < sql/sqlite_dq/00.sql 2>"$work/import.log" || { cat "$work/import.log"; exit 1; }
if [ -s "$work/import.log" ]; then cat "$work/import.log"; exit 1; fi
sqlite3 -bail "$work/raw.db" < sql/sqlite_dq/check.sql
mv "$work/raw.db" "$target"
echo "$target"
