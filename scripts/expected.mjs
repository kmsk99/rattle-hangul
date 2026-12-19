import { createRequire } from 'module';
const require = createRequire(process.argv[2] + '/');
const { disassemble, getChoseong, hasBatchim } = require('es-hangul');
const pts = [];
for (let c = 0; c < 0x10000; c++) if (c < 0xD800 || c > 0xDFFF) pts.push(c);
for (let c = 0xAC00; c <= 0xD7AF; c++) pts.push(c);
for (const c of [0xFEFF, 0xFF21, 0x1F600]) pts.push(c);
const rows = pts.map(c => { const s = String.fromCodePoint(c); return { c, dis: disassemble(s), cho: getChoseong(s),
  any: hasBatchim(s), single: hasBatchim(s, { only: 'single' }), double: hasBatchim(s, { only: 'double' }) }; });
process.stdout.write(JSON.stringify(rows));
