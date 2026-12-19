// es-hangul 실물로 standardizePronunciation(hard/soft)·romanize 기대값을 만든다.
// 사용: node expected_pronunciation.mjs <es-hangul 이 있는 node_modules> <set> > out.tsv
// set: single | pairs | pairjong | random | crafted
// 한 줄: 입력 \t hard \t soft \t roman (JSON 문자열, es-hangul 이 예외를 던지면 null)
import { createRequire } from 'module';
const require = createRequire(process.argv[2] + '/');
const { standardizePronunciation, romanize } = require('es-hangul');
const set = process.argv[3];

const out = [];
const flush = () => { if (out.length) { process.stdout.write(out.join('')); out.length = 0; } };
const run = f => { try { const r = f(); return typeof r === 'string' ? r : null; } catch { return null; } };
const emit = s => {
  out.push([s, run(() => standardizePronunciation(s)), run(() => standardizePronunciation(s, { hardConversion: false })),
    run(() => romanize(s))].map(x => JSON.stringify(x)).join('\t') + '\n');
  if (out.length >= 10000) flush();
};
const syl = (l, v, t) => String.fromCharCode(0xac00 + (l * 21 + v) * 28 + t);

let seed = 20261219;
const rnd = k => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % k; };

if (set === 'single') {
  for (let c = 0xac00; c <= 0xd7a3; c++) emit(String.fromCharCode(c));
} else if (set === 'pairs') {
  // 받침 있는 첫 음절 전부 × 초성·중성 조합 399 개 (받침 없음)
  for (let c = 0xac00; c <= 0xd7a3; c++) {
    if ((c - 0xac00) % 28 === 0) continue;
    const a = String.fromCharCode(c);
    for (let l = 0; l < 19; l++) for (let v = 0; v < 21; v++) emit(a + syl(l, v, 0));
  }
} else if (set === 'pairjong') {
  // 받침 있는 첫 음절 전부 × 받침 27 종 (초성·중성은 무작위)
  for (let c = 0xac00; c <= 0xd7a3; c++) {
    if ((c - 0xac00) % 28 === 0) continue;
    const a = String.fromCharCode(c);
    for (let t = 1; t < 28; t++) emit(a + syl(rnd(19), rnd(21), t));
  }
} else if (set === 'random') {
  // 1~6 음절. 받침 있는 음절을 자주, ㅇ·ㅎ·ㄹ 초성과 ㅣ 계열 모음을 자주 섞고, 공백·ASCII·자모·비BMP 도 넣는다.
  const hotCho = [11, 18, 5, 2, 6, 0, 3, 7, 9, 12];
  const hotJung = [20, 2, 6, 12, 17, 3, 7, 0, 4];
  for (let i = 0; i < 400000; i++) {
    let s = '';
    const len = 1 + rnd(6);
    for (let j = 0; j < len; j++) {
      const r = rnd(20);
      if (r < 12) s += syl(rnd(19), rnd(21), rnd(28));
      else if (r < 16) s += syl(hotCho[rnd(hotCho.length)], hotJung[rnd(hotJung.length)], rnd(28));
      else if (r === 16) s += ' ';
      else if (r === 17) s += String.fromCharCode(0x21 + rnd(94));
      else if (r === 18) s += String.fromCharCode(0x3131 + rnd(51));
      else s += ['😀', ' ', '\t', '가', '이'][rnd(5)];
    }
    emit(s);
  }
} else if (set === 'crafted') {
  const words = ['', ' ', '  ', '베갯잇', '깻잎', '나뭇잎', '도리깻열', '뒷윷', '전역', '전역 ', ' 전역', '깻잎 나뭇잎',
    '디귿이', '지읒이', '치읓이', '키읔이', '티읕이', '피읖이', '히읗이', '기역이', '니은이', '리을이', '미음이', '비읍이', '시옷이', '이응이',
    '디귿을', '히읗에', '기역을', 'x디귿이', 'x디귿각오', 'x기역각오', 'ab기역닭이', '😀디귿이', '😀😀기역이', 'a디귿읽어',
    '굳이', '같이', '맏이', '해돋이', '닫히다', '좋고', '놓는', '않네', '닳는', '싫어', '많아', '좋아', '숱하다', '옷 한 벌',
    '맞히다', '밟는', '넓다', '읊고', '값어치', '닭을', '흙이', '삯을', '앉아', '여덟을', '솜이불', '막일', '색연필', '들일',
    '신라', '칼날', '울릉', '대관령', '종로', '백마', '국물', '신문로', '알약', '물엿', '서울역', '한여름', '맨입', '꽃잎',
    '안기다', '신고', '삼고', '닮고', '젊지', '없다', '넋', '닭', '앉다', '외곬', '핥다', '읊다', '잃다', '값',
    'ㄱ', 'ㅏ', 'ㅘ', 'ㄳ', '가ㅏ', 'hello 세계', '한글.', '1월 1일', '\t한글', '한 글'];
  for (const w of words) emit(w);
}
flush();
