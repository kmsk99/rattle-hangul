"""hangul/src/combine.rt 를 파이썬으로 그대로 따라 한 것(표는 .rt 파일에서 읽는다)을
es-hangul 기대값과 대조한다.
사용: python3 -I mirror_compose.py <lib.rt> <combine.rt> <expected_compose.jsonl>"""
import json, re, sys
from collections import Counter

T = {}
for path in sys.argv[1:3]:
    src = open(path, encoding="utf-8").read()
    for name, body in re.findall(r"const ([A-Z_]+): \[u32; \d+\] = \[(.*?)\];", src, re.S):
        body = re.sub(r"//[^\n]*", "", body)
        T[name] = [int(x, 16) if x.startswith("0x") else int(x) for x in re.findall(r"0x[0-9A-Fa-f]+|\d+", body)]
for k, n in [("CONS_TO_CHO", 30), ("CONS_TO_JONG", 30), ("JONG_COMPAT", 28), ("JOSA_FORMS", 112), ("LETTER_LAST", 26)]:
    assert len(T[k]) == n, (k, len(T[k]))
CHOSEONG, JUNG_FRONT, JUNG_BACK = T["CHOSEONG"], T["JUNG_FRONT"], T["JUNG_BACK"]
JONG_FRONT, JONG_BACK, CONS_FRONT, CONS_BACK = T["JONG_FRONT"], T["JONG_BACK"], T["CONS_FRONT"], T["CONS_BACK"]
CONS_TO_CHO, CONS_TO_JONG, JONG_COMPAT, JOSA_FORMS, LETTER_LAST = (T[k] for k in ["CONS_TO_CHO", "CONS_TO_JONG", "JONG_COMPAT", "JOSA_FORMS", "LETTER_LAST"])
CF, CL, VF, VL = 0x3131, 0x314E, 0x314F, 0x3163

# ── lib.rt 에서 쓰는 것 ──
def is_syllable(c): return 0xAC00 <= c <= 0xD7A3
def compose(l, v, t):
    assert l < 19 and v < 21 and t < 28, (l, v, t)
    return 0xAC00 + (l * 21 + v) * 28 + t
def decompose(c):
    assert is_syllable(c); s = c - 0xAC00; return s // 588, s % 588 // 28, s % 28
SP = set(range(9, 14)) | {0x20, 0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF} | set(range(0x2000, 0x200B))
def is_js_space(c): return c in SP
def pair(a, b): return [x for x in (a, b) if x]
def disassemble(text):
    out = []
    for c in text:
        if is_syllable(c):
            l, v, t = decompose(c)
            out += [CHOSEONG[l]] + pair(JUNG_FRONT[v], JUNG_BACK[v]) + pair(JONG_FRONT[t], JONG_BACK[t])
        elif CF <= c <= CL: out += pair(CONS_FRONT[c - CF], CONS_BACK[c - CF])
        elif VF <= c <= VL: out += pair(JUNG_FRONT[c - VF], JUNG_BACK[c - VF])
        else: out.append(c)
    return out

# ── compose.rt ──
def is_jamo(c): return CF <= c <= VL
def is_vowel(c): return VF <= c <= VL
def is_consonant(c): return CF <= c <= CL
def jong_of(c): return CONS_TO_JONG[c - CF] if is_consonant(c) else 0
def vowel_pair(a, b):
    if a == 8: return {0: 9, 1: 10, 20: 11}.get(b, 21)
    if a == 13: return {4: 14, 5: 15, 20: 16}.get(b, 21)
    if a == 18 and b == 20: return 19
    return 21
def jong_pair(a, b):
    if a == 1 and b == 19: return 3
    if a == 4: return {22: 5, 27: 6}.get(b, 0)
    if a == 8: return {1: 9, 16: 10, 17: 11, 19: 12, 25: 13, 26: 14, 27: 15}.get(b, 0)
    if a == 17 and b == 19: return 18
    return 0
def can_be_choseong(s): return len(s) == 1 and is_consonant(s[0]) and CONS_TO_CHO[s[0] - CF] != 19
def can_be_jungseong(s):
    if len(s) == 1: return is_vowel(s[0])
    if len(s) == 2: return is_vowel(s[0]) and is_vowel(s[1]) and vowel_pair(s[0] - VF, s[1] - VF) != 21
    return False
def can_be_jongseong(s):
    if len(s) == 0: return True
    if len(s) == 1: return jong_of(s[0]) != 0
    if len(s) == 2: return jong_pair(jong_of(s[0]), jong_of(s[1])) != 0
    return False
def combine_character(cho, jung, jong):
    if not can_be_choseong(cho) or not can_be_jungseong(jung) or not can_be_jongseong(jong): return None
    l = CONS_TO_CHO[cho[0] - CF]
    v = jung[0] - VF if len(jung) == 1 else vowel_pair(jung[0] - VF, jung[1] - VF)
    t = 0 if len(jong) == 0 else jong_of(jong[0]) if len(jong) == 1 else jong_pair(jong_of(jong[0]), jong_of(jong[1]))
    return compose(l, v, t)
def combine_vowels(a, b):
    joined = list(a) + list(b)
    if len(joined) == 2 and is_vowel(joined[0]) and is_vowel(joined[1]):
        p = vowel_pair(joined[0] - VF, joined[1] - VF)
        if p != 21: return [VF + p]
    return joined
def assemble_pair(s, j):
    assert (is_syllable(s) or is_jamo(s)) and is_jamo(j)
    if is_syllable(s):
        l, v, t = decompose(s)
        if t != 0:
            if is_vowel(j):
                back, front = JONG_BACK[t], JONG_FRONT[t]
                last, rest = (back, jong_of(front)) if back != 0 else (front, 0)
                return (2, compose(l, v, rest), compose(CONS_TO_CHO[last - CF], j - VF, 0))
            if JONG_BACK[t] == 0:
                p = jong_pair(t, jong_of(j))
                if p != 0: return (1, compose(l, v, p), 0)
            return (2, s, j)
        if is_vowel(j):
            p = vowel_pair(v, j - VF)
            if p != 21: return (1, compose(l, p, 0), 0)
        else:
            jj = jong_of(j)
            if jj != 0: return (1, compose(l, v, jj), 0)
        return (2, s, j)
    if is_vowel(s):
        v = s - VF
        if JUNG_BACK[v] != 0:
            if jong_of(j) != 0: return (0, 0, 0)
            return (2, s, j)
        if is_vowel(j):
            p = vowel_pair(v, j - VF)
            if p != 21: return (1, VF + p, 0)
        return (2, s, j)
    i = s - CF
    if is_vowel(j):
        back = CONS_BACK[i]
        if back == 0: return (1, compose(CONS_TO_CHO[i], j - VF, 0), 0)
        return (2, CONS_FRONT[i], compose(CONS_TO_CHO[back - CF], j - VF, 0))
    return (2, s, j)
def assemble(text):
    parts = disassemble(text)
    if not parts: return None
    done, last = [], parts[0]
    for i in range(1, len(parts)):
        nxt = parts[i]
        if (is_syllable(last) or is_jamo(last)) and is_jamo(nxt):
            count, a, b = assemble_pair(last, nxt)
            if count == 0: return None
            if count == 1: last = a
            else: done.append(a); last = b
        else:
            done.append(last); last = nxt
    done.append(last)
    return done
def shorten(c):
    if is_syllable(c):
        l, v, t = decompose(c)
        if t != 0:
            rest = jong_of(JONG_FRONT[t]) if JONG_BACK[t] != 0 else 0
            return (1, compose(l, v, rest))
        if JUNG_BACK[v] != 0: return (1, compose(l, JUNG_FRONT[v] - VF, 0))
        return (1, CHOSEONG[l])
    if is_consonant(c):
        i = c - CF
        return (1, CONS_FRONT[i]) if CONS_BACK[i] != 0 else (0, 0)
    if is_vowel(c):
        i = c - VF
        if JUNG_BACK[i] != 0: return (1, JUNG_FRONT[i])
    return (0, 0)
def remove_last_character(word):
    if not word: return []
    count, c = shorten(word[-1])
    return list(word[:-1]) + ([c] if count == 1 else [])
def get_jungseong(text):
    out = []
    for c in text:
        if is_syllable(c): out.append(VF + decompose(c)[1])
        elif 0x1161 <= c <= 0x1175: out.append(VF + (c - 0x1161))
        elif c in (0x2000, 0x2001): out.append(c + 2)
        elif is_vowel(c) or is_js_space(c): out.append(c)
    return out
def get_jongseong(text):
    out = []
    for c in text:
        if is_syllable(c):
            t = decompose(c)[2]
            if t != 0: out.append(JONG_COMPAT[t])
        elif 0x11A8 <= c <= 0x11C2: out.append(JONG_COMPAT[c - 0x11A8 + 1])
        elif c in (0x2000, 0x2001): out.append(c + 2)
        elif is_js_space(c): out.append(c)
    return out
def form(kind, which):
    base = kind * 8 + which * 4
    return [c for c in JOSA_FORMS[base:base + 4] if c != 0]
def pick_index(word, kind):
    if not word: return 0
    return pick_for(word[-1], kind)
def pick_for(last, kind):
    has = is_syllable(last) and (last - 0xAC00) % 28 != 0
    rieul = has and (last - 0xAC00) % 28 == 8
    ro = kind in (3, 10, 11, 12)
    flip = kind == 4 or (rieul and ro)
    return 0 if has != flip else 1
def josa_pick(word, kind): return form(kind, pick_index(word, kind))
def all_capitals(word): return len(word) > 0 and all(0x41 <= c <= 0x5A for c in word)
def josa(word, kind):
    if not word: return []
    if all_capitals(word): return list(word) + form(kind, pick_for(LETTER_LAST[word[-1] - 0x41], kind))
    return list(word) + form(kind, pick_index(word, kind))

# ── 대조 ──
cp = lambda s: [ord(x) for x in s]
st = lambda xs: "".join(map(chr, xs))
stats, bad, quirks = Counter(), Counter(), Counter()
samples = []
for line in open(sys.argv[3], encoding="utf-8"):
    row = json.loads(line); fn, a, want = row["fn"], row["args"], row["r"]
    threw = isinstance(want, dict) and want.get("throw")
    if fn == "removeLast":
        if any(ord(x) > 0xFFFF for x in a[0]) or any(0xD800 <= ord(x) <= 0xDFFF for x in a[0]): continue
        got = st(remove_last_character(cp(a[0])))
    elif fn == "jung": got = st(get_jungseong(cp(a[0])))
    elif fn == "jong": got = st(get_jongseong(cp(a[0])))
    elif fn == "canCho": got = can_be_choseong(cp(a[0]))
    elif fn == "canJung": got = can_be_jungseong(cp(a[0]))
    elif fn == "canJong": got = can_be_jongseong(cp(a[0]))
    elif fn == "combineVowels": got = st(combine_vowels(cp(a[0]), cp(a[1])))
    elif fn == "combineCharacter":
        r = combine_character(cp(a[0]), cp(a[1]), cp(a[2]))
        got = {"throw": True} if r is None else chr(r)
        if len(a[1]) == 1 and r is not None and JUNG_BACK[ord(a[1]) - VF] != 0:
            # es-hangul 버그: 겹모음 한 글자 중성은 번호 -1 로 계산된다
            l = CONS_TO_CHO[ord(a[0]) - CF]; t = 0 if not a[2] else (jong_of(ord(a[2])) if len(a[2]) == 1 else jong_pair(jong_of(ord(a[2][0])), jong_of(ord(a[2][1]))))
            if want == chr(0xAC00 + l * 588 - 28 + t): quirks["combineCharacter compound-vowel bug (es-hangul wrong)"] += 1; stats[fn] += 1; continue
    elif fn == "assemble":
        r = assemble(cp(a[0])); got = {"throw": True} if r is None else st(r)
    elif fn == "josa": got = st(josa(cp(a[0]), a[1]))
    elif fn == "pick": got = st(josa_pick(cp(a[0]), a[1]))
    else: raise SystemExit("unknown " + fn)
    stats[fn] += 1
    if threw: quirks[fn + " throws -> None"] += 1
    if got != want:
        bad[fn] += 1
        if len(samples) < 15: samples.append((fn, a, want, got))
for s in samples: print("MISMATCH", s)
for fn in sorted(stats): print(f"{fn:18} checked {stats[fn]:>8}  mismatches {bad[fn]}")
for q, n in quirks.items(): print(f"quirk: {q}: {n}")
print("TOTAL mismatches", sum(bad.values()))
