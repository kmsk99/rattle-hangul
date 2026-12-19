// 컴파일된 hangul-cli 출력과 es-hangul 실물을 대조한다 (미러가 아니라 실제 Rattle 바이너리).
// node e2e.mjs <node_modules> gen <폴더> [줄 수]     → 폴더/text.in, number.in, text.want, number.want
// node e2e.mjs <node_modules> compare <폴더>         → 폴더/text.got, number.got 과 비교
import { createRequire } from 'module';
import { readFileSync, writeFileSync } from 'fs';
const [nm, mode, dir, nArg] = process.argv.slice(2);
const h = createRequire(nm + '/')('es-hangul');
const N = Number(nArg || 30000);
const KINDS = ['이/가', '을/를', '은/는', '으로/로', '와/과', '이나/나', '이란/란', '아/야', '이랑/랑', '이에요/예요', '으로서/로서', '으로써/로써', '으로부터/로부터', '이라/라'];
const run = f => { try { const r = f(); return r === undefined ? '<undefined>' : String(r); } catch { return '<None>'; } };
let seed = 20261219; const rnd = k => (seed = (seed * 1103515245 + 12345) % 2147483648) % k;

function textFields(s) {
  const f = [h.disassemble(s), h.getChoseong(s), String(h.hasBatchim(s)), String(h.hasBatchim(s, { only: 'single' })),
    String(h.hasBatchim(s, { only: 'double' })), run(() => h.assemble([s])), h.removeLastCharacter(s),
    run(() => h.getJungseong(s)), run(() => h.getJongseong(s)),
    h.convertHangulToQwerty(s), h.convertQwertyToAlphabet(s), run(() => h.convertQwertyToHangul(s)),
    run(() => h.standardizePronunciation(s)), run(() => h.standardizePronunciation(s, { hardConversion: false })),
    run(() => h.romanize(s))];
  for (const k of KINDS) { f.push(run(() => h.josa(s, k))); f.push(run(() => h.josa.pick(s, k))); }
  return f.join('\t');
}
function numberFields(line) {
  const f = [];
  if (/^\d+$/.test(line)) {
    const n = Number(line);
    f.push(h.numberToHangul(n), h.numberToHangul(n, { spacing: true }), h.numberToHangulMixed(n),
      h.numberToHangulMixed(n, { spacing: true }), n >= 1 ? h.seosusa(n) : '<->',
      n >= 1 && n <= 30 ? h.days(n) : '<->', n >= 1 && n <= 100 ? h.susa(n) : '<->', n >= 1 && n <= 100 ? h.susa(n, true) : '<->');
  } else for (let i = 0; i < 8; i++) f.push('<->');
  f.push(run(() => h.amountToHangul(line)));
  return f.join('\t');
}

if (mode === 'gen') {
  const pools = [[0xAC00, 0xD7A3], [0xAC00, 0xD7A3], [0x3131, 0x3163], [0x1100, 0x1112], [0x20, 0x7E], [0x2000, 0x200A]];
  const words = ['닭이', '값어치', '앉아', '읽는', '맑게', '국물', '신라', '같이', '굳이', '좋다', '싫어', '밟고', '넓죠', '몫이', '흙에서'];
  const text = [];
  for (let i = 0; i < N; i++) {
    let s = '';
    if (i % 3 === 0) { const k = 1 + rnd(3); for (let j = 0; j < k; j++) s += (j ? ' ' : '') + words[rnd(words.length)]; }
    else { const len = 1 + rnd(10); for (let j = 0; j < len; j++) { const [a, b] = pools[rnd(pools.length)]; s += String.fromCodePoint(a + rnd(b - a + 1)); } }
    text.push(s);
  }
  const num = [];
  for (let n = 0; n <= 2000; n++) num.push(String(n));
  for (let i = 0; i < N; i++) num.push(String(Math.min(Math.floor(Math.pow(10, rnd(15900) / 1000)), Number.MAX_SAFE_INTEGER)));
  for (let i = 0; i < N / 3; i++) {
    let s = ''; const len = 1 + rnd(20);
    for (let j = 0; j < len; j++) { const r = rnd(14); s += r < 10 ? String(r) : r < 12 ? ',' : r < 13 ? '.' : '0'; }
    // 숫자만 있는 줄은 정수 줄로도 읽히므로 2^53 아래(15자리)로 자른다. 그 위는 es-hangul 이 부동소수점으로 틀린다.
    if (/^\d+$/.test(s) && s.length > 15) s = s.slice(0, 15);
    num.push(s);
  }
  writeFileSync(`${dir}/text.in`, text.join('\n') + '\n');
  writeFileSync(`${dir}/number.in`, num.join('\n') + '\n');
  writeFileSync(`${dir}/text.want`, text.map(textFields).join('\n') + '\n');
  writeFileSync(`${dir}/number.want`, num.map(numberFields).join('\n') + '\n');
  console.log(`text ${text.length} lines, number ${num.length} lines`);
} else {
  for (const kind of ['text', 'number']) {
    const inp = readFileSync(`${dir}/${kind}.in`, 'utf8').split('\n');
    const want = readFileSync(`${dir}/${kind}.want`, 'utf8').split('\n');
    const got = readFileSync(`${dir}/${kind}.got`, 'utf8').split('\n');
    let bad = 0; const byField = {};
    for (let i = 0; i < want.length - 1; i++) {
      if (got[i] === want[i]) continue;
      bad++;
      const g = (got[i] || '').split('\t'), w = want[i].split('\t');
      w.forEach((x, j) => { if (g[j] !== x) { byField[j] = (byField[j] || 0) + 1; if (byField[j] <= 3) console.log(kind, 'field', j, JSON.stringify(inp[i]), 'got', JSON.stringify(g[j]), 'want', JSON.stringify(x)); } });
    }
    console.log(`${kind}: ${want.length - 1} lines, mismatched lines ${bad}, by field ${JSON.stringify(byField)}`);
  }
}
