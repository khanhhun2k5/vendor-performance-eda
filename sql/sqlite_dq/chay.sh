#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
db=outputs/sqlite_dq/staging.db
test -f "$db" || { echo "Hãy chạy nap.sh trước"; exit 1; }
if [ "$#" = 0 ]; then set -- 01 02 03 04 05 06 07 08 test; fi
for step in "$@"; do
 case "$step" in 0[1-8]|test) ;; *) exit 2;; esac
 echo "=== $step ==="
 sqlite3 -bail -header -column "$db" < "sql/sqlite_dq/$step.sql"
done
