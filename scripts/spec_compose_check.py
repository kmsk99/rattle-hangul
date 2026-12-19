"""specs/Compose.antt 를 글자 그대로 파이썬으로 옮겨(fold·cond 구조 유지) 코드 거울(mirror_compose.py)과 대조한다.
명세 문장 자체의 실수를 잡기 위한 것. 사용: python3 -I spec_compose_check.py <lib.rt> <combine.rt> <expected_compose.jsonl>"""
import json, re, sys, importlib.util
spec_path = sys.argv[0].replace('spec_compose_check.py', 'mirror_compose.py')
sys_argv = list(sys.argv)
# 거울을 모듈로 읽되 대조 부분은 돌리지 않는다
src = open(spec_path, encoding='utf-8').read().split('# ── 대조 ──')[0]
M = {}
exec(compile(src, spec_path, 'exec'), M)
# 명세의 표는 Compose.antt 와 Lib.antt 에서 읽는다
sp = open(sys_argv[2].replace('src/combine.rt', 'specs/Compose.antt'), encoding='utf-8').read()
sl = open(sys_argv[2].replace('src/combine.rt', 'specs/Syllable.antt'), encoding='utf-8').read()
L = {n: [int(x) for x in re.findall(r'\d+', b)] for n, b in re.findall(r'\n(\w+) = \[(.*?)\]', sp + sl, re.S)}
get_or = lambda xs, i, d: xs[i] if 0 <= i < len(xs) else d
sub = lambda a, b: max(a - b, 0)
is_syllable = lambda c: 44032 <= c <= 55203
is_consonant = lambda c: 12593 <= c <= 12622
is_vowel = lambda c: 12623 <= c <= 12643
is_jamo = lambda c: 12593 <= c <= 12643
compose = lambda l, v, t: 44032 + (l * 21 + v) * 28 + t
cho_index = lambda c: sub(c, 44032) // 588
jung_index = lambda c: sub(c, 44032) % 588 // 28
jong_index = lambda c: sub(c, 44032) % 28
jong_of = lambda c: get_or(L['cons_to_jong'], sub(c, 12593), 0) if is_consonant(c) else 0
def vowel_pair(a, b):
    if a == 8: return 9 if b == 0 else 10 if b == 1 else 11 if b == 20 else 21
    if a == 13: return 14 if b == 4 else 15 if b == 5 else 16 if b == 20 else 21
    return 19 if (a == 18 and b == 20) else 21
def jong_pair(a, b):
    if a == 1 and b == 19: return 3
    if a == 4: return 5 if b == 22 else 6 if b == 27 else 0
    if a == 8: return {1: 9, 16: 10, 17: 11, 19: 12, 25: 13, 26: 14, 27: 15}.get(b, 0)
    return 18 if (a == 17 and b == 19) else 0
last_of = lambda xs: get_or(xs, sub(len(xs), 1), 0)
init_of = lambda xs: xs[:sub(len(xs), 1)]
jong_last = lambda t: get_or(L['jong_front'], t, 0) if get_or(L['jong_back'], t, 0) == 0 else get_or(L['jong_back'], t, 0)
jong_rest = lambda t: 0 if get_or(L['jong_back'], t, 0) == 0 else jong_of(get_or(L['jong_front'], t, 0))
def syllable_step(s, j):
    t = jong_index(s)
    if t != 0:
        if is_vowel(j):
            return [compose(cho_index(s), jung_index(s), jong_rest(t)), compose(get_or(L['cons_to_cho'], sub(jong_last(t), 12593), 19), sub(j, 12623), 0)]
        if get_or(L['jong_back'], t, 0) == 0 and jong_pair(t, jong_of(j)) != 0:
            return [compose(cho_index(s), jung_index(s), jong_pair(t, jong_of(j)))]
        return [s, j]
    if is_vowel(j):
        p = vowel_pair(jung_index(s), sub(j, 12623))
        return [compose(cho_index(s), p, 0)] if p != 21 else [s, j]
    return [compose(cho_index(s), jung_index(s), jong_of(j))] if jong_of(j) != 0 else [s, j]
def vowel_step(s, j):
    if get_or(L['jung_back'], sub(s, 12623), 0) != 0:
        return None if jong_of(j) != 0 else [s, j]
    if is_vowel(j) and vowel_pair(sub(s, 12623), sub(j, 12623)) != 21: return [12623 + vowel_pair(sub(s, 12623), sub(j, 12623))]
    return [s, j]
def consonant_step(s, j):
    if not is_vowel(j): return [s, j]
    b = get_or(L['cons_back'], sub(s, 12593), 0)
    if b == 0: return [compose(get_or(L['cons_to_cho'], sub(s, 12593), 19), sub(j, 12623), 0)]
    return [get_or(L['cons_front'], sub(s, 12593), 0), compose(get_or(L['cons_to_cho'], sub(b, 12593), 19), sub(j, 12623), 0)]
pair_step = lambda s, j: syllable_step(s, j) if is_syllable(s) else vowel_step(s, j) if is_vowel(s) else consonant_step(s, j)
joinable = lambda last, j: (is_syllable(last) or is_jamo(last)) and is_jamo(j)
def bin_(acc, j):
    if joinable(last_of(acc), j):
        r = pair_step(last_of(acc), j)
        return None if r is None else init_of(acc) + r
    return acc + [j]
def fold(acc, rest):
    for j in rest:
        if acc is None: return None
        acc = bin_(acc, j)
    return acc
def assemble(text):
    d = M['disassemble'](text)
    return None if not d else fold([d[0]], d[1:])
def form(kind, which):
    return [c for c in L['josa_forms'][kind * 8 + which * 4:][:4] if c != 0]
has_final = lambda last: is_syllable(last) and sub(last, 44032) % 28 != 0
is_ro = lambda k: k in (3, 10, 11, 12)
flips = lambda last, k: k == 4 or (has_final(last) and sub(last, 44032) % 28 == 8 and is_ro(k))
pick_for = lambda last, k: 0 if ((not flips(last, k)) if has_final(last) else flips(last, k)) else 1
pick_index = lambda w, k: 0 if not w else pick_for(last_of(w), k)
caps = lambda w: all(65 <= c <= 90 for c in w)
all_capitals = lambda w: bool(w) and caps(w)
def josa(w, k):
    if not w: return []
    return w + form(k, pick_for(get_or(L['letter_last'], sub(last_of(w), 65), 0), k) if all_capitals(w) else pick_index(w, k))
bad = n = 0
cp = lambda s: [ord(x) for x in s]
for line in open(sys_argv[3], encoding='utf-8'):
    row = json.loads(line); fn, a = row['fn'], row['args']
    if fn == 'assemble': x, y = assemble(cp(a[0])), M['assemble'](cp(a[0]))
    elif fn == 'josa': x, y = josa(cp(a[0]), a[1]), M['josa'](cp(a[0]), a[1])
    elif fn == 'pick': x, y = form(a[1], pick_index(cp(a[0]), a[1])), M['josa_pick'](cp(a[0]), a[1])
    else: continue
    n += 1
    if x != y:
        bad += 1
        if bad < 10: print('SPEC≠CODE', fn, a, x, y)
print(f'spec-vs-code checked {n}, mismatches {bad}')
