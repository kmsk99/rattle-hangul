// es-hangul 과 hangul-cli 출력을 대조한다.
// 사용: node diff_cli.mjs <es-hangul 이 있는 node_modules> <hangul-cli 경로> [입력 줄 수]
import { createRequire } from 'module';
import { spawnSync } from 'child_process';
const require = createRequire(process.argv[2] + '/');
const { disassemble, getChoseong, hasBatchim } = require('es-hangul');
const cli = process.argv[3];
const n = Number(process.argv[4] || 20000);
// 무작위 줄: 완성형 음절·호환 자모·NFD 초성·공백·ASCII 를 섞는다
const pools = [[0xAC00, 0xD7A3], [0x3131, 0x3163], [0x1100, 0x1112], [0x20, 0x7E], [0x2000, 0x200A]];
let seed = 12345; const rnd = k => (seed = (seed * 1103515245 + 12345) % 2147483648) % k;
const lines = [];
for (let i = 0; i < n; i++) {
  let s = ''; const len = 1 + rnd(12);
  for (let j = 0; j < len; j++) { const [a, b] = pools[rnd(pools.length)]; s += String.fromCodePoint(a + rnd(b - a + 1)); }
  lines.push(s);
}
const r = spawnSync(cli, { input: lines.join('\n') + '\n', encoding: 'utf8', maxBuffer: 1 << 28 });
if (r.status !== 0) { console.error('cli failed', r.status, r.stderr); process.exit(1); }
const got = r.stdout.split('\n');
let bad = 0;
lines.forEach((s, i) => {
  const want = [disassemble(s), getChoseong(s), hasBatchim(s), hasBatchim(s, { only: 'single' }), hasBatchim(s, { only: 'double' })].join('\t');
  if (got[i] !== want) { bad++; if (bad <= 10) console.log('MISMATCH', JSON.stringify(s), JSON.stringify(got[i]), JSON.stringify(want)); }
});
console.log(`lines ${lines.length}, mismatches ${bad}`);
process.exit(bad ? 1 : 0);
