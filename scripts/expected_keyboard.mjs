// es-hangul keyboard 기대값 생성기.
// node expected_keyboard.mjs <node_modules> gen <출력.jsonl> [무작위 줄 수]
//   → BMP 한 글자씩 + 무작위 문자열마다 {s, h2q, q2a, q2h} 한 줄
// node expected_keyboard.mjs <node_modules> assemble <입력.jsonl> <출력.jsonl>
//   → 입력 줄마다 {cps:[...]} 를 es-hangul assemble 에 넣은 결과 {out}
// node expected_keyboard.mjs <node_modules> roundtrip
//   → 정리 후보를 es-hangul 로 실험
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(process.argv[2] + '/');
const { convertHangulToQwerty, convertQwertyToAlphabet, convertQwertyToHangul, assemble, disassemble } = require('es-hangul');
const mode = process.argv[3];
let seed = 20261219; const rnd = k => (seed = (seed * 1103515245 + 12345) % 2147483648) % k;
if (mode === 'gen') {
  const fd = fs.openSync(process.argv[4], 'w');
  const n = Number(process.argv[5] || 200000);
  const emit = s => fs.writeSync(fd, JSON.stringify({ s: [...s].map(c => c.codePointAt(0)),
    h2q: convertHangulToQwerty(s), q2a: convertQwertyToAlphabet(s), q2h: (() => { try { return convertQwertyToHangul(s); } catch { return null; } })() }) + '\n');
  for (let c = 0; c < 0x10000; c++) if (c < 0xD800 || c > 0xDFFF) emit(String.fromCharCode(c));
  for (const s of ['hkr', 'hkrk', 'mlr', 'nlf', 'hor', 'njr', 'npr', 'ml', 'hk', 'dkssud', 'rkqt', 'Rkrk']) emit(s);
  const pools = [[0xAC00, 0xD7A3], [0x3131, 0x3163], [0x41, 0x5A], [0x61, 0x7A], [0x61, 0x7A], [0x20, 0x40], [0x5B, 0x60], [0x1100, 0x11FF]];
  for (let i = 0; i < n; i++) {
    let s = ''; const len = 1 + rnd(14);
    for (let j = 0; j < len; j++) { const [a, b] = pools[rnd(pools.length)]; s += String.fromCodePoint(a + rnd(b - a + 1)); }
    emit(s);
  }
  fs.closeSync(fd);
} else if (mode === 'assemble') {
  const out = fs.readFileSync(process.argv[4], 'utf8').trim().split('\n').map(l =>
    JSON.stringify({ out: (() => { const cps = JSON.parse(l).cps; if (cps.length === 0) return ''; try { return assemble(cps.map(c => String.fromCodePoint(c))); } catch { return null; } })() }));
  fs.writeFileSync(process.argv[5], out.join('\n') + '\n');
} else if (mode === 'roundtrip') {
  const syl = c => String.fromCharCode(0xAC00 + c);
  // 1) 음절만: q2h(h2q(s)) == s
  let bad = [], n = 0;
  for (let a = 0; a < 11172; a++) { n++; const s = syl(a); if (convertQwertyToHangul(convertHangulToQwerty(s)) !== s) bad.push(s); }
  for (let i = 0; i < 2000000; i++) {
    let s = ''; const len = 2 + rnd(4); for (let j = 0; j < len; j++) s += syl(rnd(11172));
    n++; if (convertQwertyToHangul(convertHangulToQwerty(s)) !== s) { bad.push(s); if (bad.length > 20) break; }
  }
  console.log('q2h(h2q(s)) == s, syllables only: checked', n, 'failures', bad.length, bad.slice(0, 10));
  // 2) 키 → 자모 → 키: h2q(q2a(s)) 는 대소문자 때문에 항등이 아니다. 소문자+Shift 7키만이면?
  const keys = 'qwertyuiopasdfghjklzxcvbnmQWERTOP';
  let bad2 = [], n2 = 0;
  for (let i = 0; i < 500000; i++) {
    let s = ''; const len = 1 + rnd(10); for (let j = 0; j < len; j++) s += keys[rnd(keys.length)];
    n2++; const a = convertQwertyToAlphabet(s); if (convertHangulToQwerty(a) !== s) { bad2.push(s); if (bad2.length > 5) break; }
  }
  console.log('h2q(q2a(s)) == s, canonical keys only: checked', n2, 'failures', bad2.length, bad2.slice(0, 5));
  // 3) 자판 모양: q2a 는 글자 수를 보존 (길이 보존)
  // 4) h2q(s) == h2q(assemble(disassemble(s)))? (disassemble 에 대해 불변)
  let bad4 = 0, n4 = 0;
  for (let i = 0; i < 300000; i++) {
    let s = ''; const len = 1 + rnd(6); for (let j = 0; j < len; j++) s += syl(rnd(11172));
    n4++; if (convertHangulToQwerty(s) !== convertHangulToQwerty(disassemble(s))) bad4++;
  }
  console.log('h2q(s) == h2q(disassemble(s)): checked', n4, 'failures', bad4);
}
