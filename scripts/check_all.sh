#!/usr/bin/env bash
# 모든 미러 대조를 다시 돌린다. 컴파일러 없이 로직이 es-hangul 과 같은지 본다.
# 사용: scripts/check_all.sh <es-hangul 이 있는 node_modules> [작업 폴더]
set -euo pipefail
NM=$1; O=${2:-$(mktemp -d)}; ROOT=$(cd "$(dirname "$0")/.." && pwd); R=$ROOT/hangul/src; S=$ROOT/scripts
node "$S/expected.mjs" "$NM" > "$O/expected.json"
python3 -I "$S/check_tables.py" "$R/lib.rt" "$O/expected.json" | grep -v ^TABLE
node "$S/expected_compose.mjs" "$NM" > "$O/compose.jsonl"
python3 -I "$S/mirror_compose.py" "$R/lib.rt" "$R/combine.rt" "$O/compose.jsonl" | tail -1
python3 -I "$S/spec_compose_check.py" "$R/lib.rt" "$R/combine.rt" "$O/compose.jsonl" | tail -1
python3 -I "$S/mirror_keyboard.py" "$ROOT" "$NM" | tail -1
node "$S/expected_number.mjs" "$NM" > "$O/number.jsonl"
python3 -I "$S/mirror_number.py" "$R/number.rt" "$O/number.jsonl" | tail -1
for s in crafted single random; do
  node "$S/expected_pronunciation.mjs" "$NM" $s > "$O/pron_$s.tsv"
  python3 -I "$S/mirror_pronunciation.py" "$R/lib.rt" "$R/pronunciation.rt" "$O/pron_$s.tsv" 8 | tail -1
done
