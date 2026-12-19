// es-hangul 실물로 compose 모듈 함수들의 기대값을 만든다. 한 줄에 하나씩 JSON.
// 사용: node expected_compose.mjs <es-hangul 이 있는 node_modules> > expected_compose.jsonl
import { createRequire } from 'module';
const require = createRequire(process.argv[2] + '/');
const h = require('es-hangul');
const out = [];
const run = (fn, args, f) => {
  let r;
  try { r = f(); } catch (e) { r = { throw: true }; }
  process.stdout.write(JSON.stringify({ fn, args, r }) + '\n');
};
const S = []; for (let c = 0xAC00; c <= 0xD7A3; c++) S.push(String.fromCharCode(c));
const J = []; for (let c = 0x3131; c <= 0x3163; c++) J.push(String.fromCharCode(c));
const BMP = []; for (let c = 0; c < 0x10000; c++) if (c < 0xD800 || c > 0xDFFF) BMP.push(String.fromCharCode(c));
const SPLIT_V = ['ㅗㅏ', 'ㅗㅐ', 'ㅗㅣ', 'ㅜㅓ', 'ㅜㅔ', 'ㅜㅣ', 'ㅡㅣ'];
const SPLIT_C = ['ㄱㅅ', 'ㄴㅈ', 'ㄴㅎ', 'ㄹㄱ', 'ㄹㅁ', 'ㄹㅂ', 'ㄹㅅ', 'ㄹㅌ', 'ㄹㅍ', 'ㄹㅎ', 'ㅂㅅ'];
const KINDS = ['이/가', '을/를', '은/는', '으로/로', '와/과', '이나/나', '이란/란', '아/야', '이랑/랑', '이에요/예요', '으로서/로서', '으로써/로써', '으로부터/로부터', '이라/라'];

// (a) 한 글자 전수
for (const c of BMP) {
  run('removeLast', [c], () => h.removeLastCharacter(c));
  run('removeLast', ['가' + c], () => h.removeLastCharacter('가' + c));
  run('jung', [c], () => h.getJungseong(c));
  run('jong', [c], () => h.getJongseong(c));
  run('canCho', [c], () => h.canBeChoseong(c));
  run('canJung', [c], () => h.canBeJungseong(c));
  run('canJong', [c], () => h.canBeJongseong(c));
}
for (const w of ['', 'ab', '가나다', ...SPLIT_V, ...SPLIT_C]) {
  run('canCho', [w], () => h.canBeChoseong(w)); run('canJung', [w], () => h.canBeJungseong(w)); run('canJong', [w], () => h.canBeJongseong(w));
}
for (const a of J) for (const b of J) {
  const w = a + b;
  run('canCho', [w], () => h.canBeChoseong(w)); run('canJung', [w], () => h.canBeJungseong(w)); run('canJong', [w], () => h.canBeJongseong(w));
  run('combineVowels', [a, b], () => h.combineVowels(a, b));
}
for (const [a, b] of [['', 'ㅏ'], ['ㅏ', ''], ['ㅗㅏ', ''], ['', 'ㅗㅏ'], ['a', 'b'], ['ㅗ', 'ㅏㅏ'], ['', '']]) run('combineVowels', [a, b], () => h.combineVowels(a, b));
// combineCharacter: 초성 × 중성 × 종성 후보
const CHO = ['', 'a', '가', ...J];
const JUNG = ['', 'a', 'ㄱ', '가', ...J.slice(19), ...SPLIT_V, 'ㅏㅏ'];
const JONG = ['', 'a', 'ㅏ', '가', ...J.slice(0, 30), ...SPLIT_C, 'ㄲㅅ', 'ㄱㄱ'];
for (const a of CHO) for (const b of JUNG) for (const c of JONG) run('combineCharacter', [a, b, c], () => h.combineCharacter(a, b, c));

// (b) assemble: 음절 × 자모 전수, 자모 × 자모 전수, 무작위 20만
for (const s of S) for (const j of J) run('assemble', [s + j], () => h.assemble([s, j]));
for (const a of J) for (const b of J) run('assemble', [a + b], () => h.assemble([a + b]));
run('assemble', [''], () => h.assemble(['']));
let seed = 987654; const rnd = k => (seed = (seed * 1103515245 + 12345) % 2147483648) % k;
const pools = [[0xAC00, 0xD7A3], [0xAC00, 0xD7A3], [0x3131, 0x3163], [0x3131, 0x3163], [0x3131, 0x3163], [0x20, 0x20], [0x41, 0x7A], [0x1100, 0x1175]];
for (let i = 0; i < 200000; i++) {
  let s = ''; const len = 1 + rnd(10);
  for (let k = 0; k < len; k++) { const [a, b] = pools[rnd(pools.length)]; s += String.fromCharCode(a + rnd(b - a + 1)); }
  run('assemble', [s], () => h.assemble([s]));
  if (i < 50000) { run('removeLast', [s], () => h.removeLastCharacter(s)); run('jung', [s], () => h.getJungseong(s)); run('jong', [s], () => h.getJongseong(s)); }
}

// (c) josa: 음절 전수 × 14, pick 포함
for (const s of S) for (let k = 0; k < KINDS.length; k++) {
  run('josa', [s, k], () => h.josa(s, KINDS[k]));
  run('pick', [s, k], () => h.josa.pick(s, KINDS[k]));
}
const words = ['', 'A', 'ABC', 'AbC', 'abc', 'IBM', 'SKT', 'LG', '1', '사과1', 'ㄱ', 'ㄹ', 'a가', '가a', '물', '쌀', '닭', ' '];
for (let c = 0x41; c <= 0x5A; c++) words.push(String.fromCharCode(c), 'X' + String.fromCharCode(c));
for (const w of words) for (let k = 0; k < KINDS.length; k++) { run('josa', [w, k], () => h.josa(w, KINDS[k])); run('pick', [w, k], () => h.josa.pick(w, KINDS[k])); }
