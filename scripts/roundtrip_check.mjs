import { createRequire } from 'module';
const require = createRequire(process.argv[2] + '/');
const { disassemble, assemble } = require('es-hangul');
const S = [];
for (let c = 0xAC00; c <= 0xD7A3; c++) S.push(String.fromCharCode(c));
// 1) 단일 음절 전수
let bad1 = [];
for (const a of S) { const r = assemble([disassemble(a)]); if (r !== a) bad1.push([a, r]); }
console.log('single-syllable failures:', bad1.length, bad1.slice(0,5));
// 2) 두 음절 쌍: 첫 음절 전수 x 둘째 음절 초성·중성 대표(받침 없는 것 + 받침 있는 것 표본)
let bad2 = [], n = 0;
const second = S.filter((_, i) => i % 7 === 0);
for (const a of S) for (const b of second) { n++; const s = a + b; const r = assemble([disassemble(s)]); if (r !== s) { bad2.push([s, r]); if (bad2.length > 20) break; } }
console.log('pairs checked:', n, 'failures:', bad2.length, bad2.slice(0, 10));
