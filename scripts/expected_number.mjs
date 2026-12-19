// es-hangul 숫자 함수의 기대값을 JSON Lines 로 낸다. mirror_number.py 가 대조한다.
// 사용: node expected_number.mjs <es-hangul 이 있는 node_modules> > expected_number.jsonl
import { createRequire } from 'module';
const require = createRequire(process.argv[2] + '/');
const h = require('es-hangul');
const out = [];
const flush = () => { if (out.length) { process.stdout.write(out.join('\n') + '\n'); out.length = 0; } };
const emit = o => { out.push(JSON.stringify(o)); if (out.length >= 10000) flush(); };
const ints = n => { // n: BigInt, String(Number(n)) === n.toString() 인 것만
  const x = Number(n);
  const row = { k: 'n', n: n.toString(), h: h.numberToHangul(x), hs: h.numberToHangul(x, { spacing: true }),
    m: h.numberToHangulMixed(x), ms: h.numberToHangulMixed(x, { spacing: true }) };
  if (n >= 1n) row.o = h.seosusa(x);
  emit(row);
};
// 1) 0..1,000,000 전수
for (let n = 0n; n <= 1000000n; n++) ints(n);
// 2) u64 무작위(로그 균등). 부동소수점으로 정확히 표현되고 toString 이 정확한 값만 쓴다.
let seed = 0x2545F491n;
const next = () => { seed ^= seed << 13n; seed &= (1n << 64n) - 1n; seed ^= seed >> 7n; seed ^= seed << 17n; seed &= (1n << 64n) - 1n; return seed; };
let kept = 0;
while (kept < 250000) {
  const bits = Number(next() % 64n) + 1;           // 1..64 비트
  let n = next() & ((1n << BigInt(bits)) - 1n);
  const exact = BigInt(Number(n)) === n && String(Number(n)) === n.toString();
  if (!exact) { // 2^53 위에서는 가까운 정확 표현으로 옮긴다
    n = BigInt(Number(n));
    if (n >= (1n << 64n) || String(Number(n)) !== n.toString()) continue;
  }
  ints(n); kept++;
}
// 3) susa·days 전 범위
for (let n = 1; n <= 100; n++) emit({ k: 's', n, a: h.susa(n), c: h.susa(n, true) });
for (let n = 1; n <= 30; n++) emit({ k: 'd', n, a: h.days(n) });
// 4) amountToHangul 무작위 문자열
const pick = s => s[Number(next() % BigInt(s.length))];
let amounts = 0;
const fixed = ['', '0', '00', '000', '.', '..', '0.', '.0', '0.0', '00.', '1..2', '1.2.3', '1e5', '007', 'abc',
  '1,234,567.890', '０１', '1'.repeat(80), '1'.repeat(81), '0'.repeat(90) + '1', '1' + '0'.repeat(79), '1' + '0'.repeat(80)];
const amount = s => { let r; try { r = h.amountToHangul(s); } catch (e) { r = null; } emit({ k: 'a', s, r }); amounts++; };
for (const s of fixed) amount(s);
while (amounts < 250000) {
  const len = Number(next() % 30n) + (next() % 10n === 0n ? Number(next() % 130n) : 0);
  let s = '';
  for (let i = 0; i < len; i++) {
    const r = Number(next() % 100n);
    s += r < 70 ? pick('0123456789') : r < 78 ? ',' : r < 84 ? '.' : r < 88 ? '0' : r < 92 ? ' ' : pick(['원', 'a', '-', '+', 'e', ' ', '１', '😀']);
  }
  amount(s);
}
flush();
