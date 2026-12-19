"""hangul/src/pronunciation.rt 의 표와 규칙을 파이썬으로 한 줄씩 따라 하고, es-hangul 실물의
기대값과 대조한다. 표는 .rt 파일에서 읽으므로 표를 옮겨 적다 생긴 실수도 잡힌다.

사용: python3 -I mirror_pronunciation.py <lib.rt> <pronunciation.rt> <expected.tsv> [작업자 수]
expected.tsv 한 줄: 입력 \t hard \t soft \t roman (각 칸은 JSON 문자열, 예외는 null). expected_pronunciation.mjs 가 만든다.
"""
import json
import re
import sys
from multiprocessing import Pool


def tables(path):
    src = open(path, encoding="utf-8").read()
    out = {}
    for name, body in re.findall(r"const ([A-Z0-9_]+): \[(?:u32|usize); \d+\] = \[(.*?)\];", src, re.S):
        out[name] = [int(x.replace("_", ""), 16) if x.startswith("0x") else int(x)
                     for x in re.findall(r"0x[0-9A-Fa-f_]+|\d+", body)]
    for name, val in re.findall(r"const ([A-Z0-9_]+): u32 = (0x[0-9A-Fa-f_]+|\d+);", src):
        out[name] = int(val.replace("_", ""), 16) if val.startswith("0x") else int(val)
    return out


T = {}


def lookup(x, keys, values):
    for k, v in zip(keys, values):
        if k == x:
            return v
    return None


def slot_len(s):
    return 0 if s == 0 else (2 if s >= 0x10000 else 1)


def slot_front(s):
    return s >> 16 if s >= 0x10000 else s


def slot_back(s):
    return s & 0xFFFF if s >= 0x10000 else 0


def remove_h(s):
    H = T["H"]
    if s >= 0x10000:
        if s >> 16 == H:
            return s & 0xFFFF
        if s & 0xFFFF == H:
            return s >> 16
        return s
    return 0 if s == H else s


def combine(cho, jung, jong):
    if cho in T["CHOSEONG"] and jung in T["JUNG_SLOT"] and jong in T["JONG_SLOT"]:
        l, v, t = T["CHOSEONG"].index(cho), T["JUNG_SLOT"].index(jung), T["JONG_SLOT"].index(jong)
        return 0xAC00 + (l * 21 + v) * 28 + t
    return None


def hard_conversion(j, c, nt):
    tense = lookup(c, T["TENSE_KEYS"], T["TENSE_VALUES"])
    if tense is None:
        return c
    if nt in T["SIMPLIFY_KEYS"]:
        return c
    if j in T["TENSE_JONG"] or (j in T["STEM_JONG"] and c != T["B"]):
        return tense
    return c


def rule_16(j, c, kind):
    if j == 0 or c != T["NG"]:
        return j, c
    if kind == 1:
        x = lookup(j, T["SPECIAL_SOUND_KEYS"], T["SPECIAL_SOUND_VALUES"])
        return 0, (T["UNDEF"] if x is None else x)
    if kind == 2:
        return (0, j) if j != T["NG"] else (j, j)
    return j, c


def rule_17(j, c, nv):
    if nv != T["I"]:
        return j, c
    if c == T["NG"]:
        x = lookup(j, T["PALATAL_KEYS"], T["PALATAL_VALUES"])
        if x is not None:
            c = x
            j = T["R"] if j == T["RT"] else 0
    if c == T["H"] and j == T["D"]:
        c, j = T["CH"], 0
    return j, c


def rule_19(j, c):
    return T["N"] if (j in T["ASSIM_TO_N"] and c == T["R"]) else c


def rule_nl(cv, j, c, nv, nt):
    applies = j != 0 and c == T["NG"] and nv in T["NL_NEXT_VOWELS"]
    is_i = c == T["NG"] and nv == T["I"] and nt == 0 and j not in T["SIMPLIFY_KEYS"]
    if not applies or is_i:
        return j, c
    if cv in T["NL_VOWELS"]:
        if j in T["NL_TO_N"]:
            if j == T["G"]:
                j = T["NG"]
            c = T["N"]
        if j == T["R"]:
            c = T["R"]
    else:
        x = lookup(j, T["SIMPLIFY_KEYS"], T["SIMPLIFY_VALUES"])
        if x is not None:
            j = x
        else:
            c = j
    return j, c


def rule_18(j, c):
    if j == 0 or not (c == T["N"] or c == T["M"]):
        return j
    if j in T["NASAL_TO_NG"]:
        j = T["NG"]
    if j in T["NASAL_TO_N"]:
        j = T["N"]
    if j in T["NASAL_TO_M"]:
        j = T["M"]
    return j


def rule_20(j, c):
    j = T["R"] if (j == T["N"] and c == T["R"]) else j
    c = T["R"] if (c == T["N"] and (j == T["R"] or j == T["RH"] or j == T["RT"])) else c
    return j, c


def rule_12(j, has_next, c):
    if j == 0:
        return j, c
    if j in T["H_JONG"]:
        if has_next:
            x = lookup(c, T["H_JONG_SOUND_KEYS"], T["H_JONG_SOUND_VALUES"])
            if x is not None:
                c = x
                j = remove_h(j)
            if c == T["N"] and (j == T["NH"] or j == T["RH"]):
                j = remove_h(j)
            if c == T["NG"]:
                j = remove_h(j) if (j == T["NH"] or j == T["RH"]) else 0
            else:
                j = remove_h(j)
        else:
            j = remove_h(j)
    if has_next and c == T["H"]:
        x = lookup(j, T["H_FIRST_KEYS"], T["H_FIRST_VALUES"])
        if x is not None:
            c = x
            j = 0 if slot_len(j) == 1 else slot_front(j)
        elif j in T["H_FIRST_D"]:
            c, j = T["T"], 0
    return j, c


def rule_13_14(j, c):
    if j == 0 or c != T["NG"]:
        return j, c
    ln = slot_len(j)
    same = slot_front(j) == slot_back(j)
    if j != T["NG"] and j != 0 and (ln == 1 or (ln == 2 and same)):
        c, j = j, 0
    if slot_len(j) == 2 and slot_front(j) != slot_back(j):
        back = slot_back(j)
        c = T["SS"] if back == T["S"] else back
        j = slot_front(j)
    return j, c


def rule_9_11(j, has_next, c):
    if j == 0 or (has_next and c == T["NG"]):
        return j
    x = lookup(j, T["REPRESENT_KEYS"], T["REPRESENT_VALUES"])
    return j if x is None else x


def step(hard, kind, cv, j, has_next, c, nv, nt):
    if has_next and hard:
        c = hard_conversion(j, c, nt)
    if has_next:
        j, c = rule_16(j, c, kind)
        j, c = rule_17(j, c, nv)
        c = rule_19(j, c)
        j, c = rule_nl(cv, j, c, nv, nt)
        j = rule_18(j, c)
        j, c = rule_20(j, c)
    j, c = rule_12(j, has_next, c)
    if has_next:
        j, c = rule_13_14(j, c)
    j = rule_9_11(j, has_next, c)
    return j, c


def utf16_unit_at(phrase, k):
    at = 0
    for c in phrase:
        if c >= 0x10000:
            v = c - 0x10000
            if at == k:
                return 0xD800 + (v >> 10)
            if at + 1 == k:
                return 0xDC00 + (v & 0x3FF)
            at += 2
        else:
            if at == k:
                return c
            at += 1
    return 0


def combined_kind(phrase, index):
    if index == 0:
        return 0
    a, b = utf16_unit_at(phrase, index - 1), utf16_unit_at(phrase, index)
    for k in range(7):
        if T["SPECIAL_NAME_FRONT"][k] == a and T["SPECIAL_NAME_BACK"][k] == b:
            return 1
        if T["NAME_FRONT"][k] == a and T["NAME_BACK"][k] == b:
            return 2
    return 0


def is_syllable(c):
    return 0xAC00 <= c <= 0xD7A3


def decompose(c):
    s = c - 0xAC00
    return s // 588, s % 588 // 28, s % 28


def phrase_into(phrase, hard, out):
    cho, jung, jong = [], [], []
    for c in phrase:
        if is_syllable(c):
            l, v, t = decompose(c)
            cho.append(T["CHOSEONG"][l]); jung.append(T["JUNG_SLOT"][v]); jong.append(T["JONG_SLOT"][t])
    n = len(cho)
    for i in range(n):
        has_next = i + 1 < n
        nc, nv, nt = (cho[i + 1], jung[i + 1], jong[i + 1]) if has_next else (0, 0, 0)
        kind = combined_kind(phrase, i) if has_next else 0
        j, c = step(hard, kind, jung[i], jong[i], has_next, nc, nv, nt)
        jong[i] = j
        if has_next:
            cho[i + 1] = c
    k = 0
    for c in phrase:
        if is_syllable(c):
            s = combine(cho[k], jung[k], jong[k])
            if s is None:
                return False
            out.append(s)
            k += 1
        else:
            out.append(c)
    return True


def exception(text):
    st = T["EXCEPTION_START"]
    for k in range(6):
        if text == T["EXCEPTION_FROM"][st[k]:st[k + 1]]:
            return T["EXCEPTION_TO"][st[k]:st[k + 1]]
    return None


def standardize(text, hard):
    if not text:
        return []
    w = exception(text)
    if w is not None:
        return list(w)
    out, start = [], 0
    for i in range(len(text) + 1):
        if i == len(text) or text[i] == 0x20:
            if not phrase_into(text[start:i], hard, out):
                return None
            if i < len(text):
                out.append(0x20)
            start = i + 1
    return out


def romanize(text):
    said = standardize(text, False)
    if said is None:
        return None
    out, prev = [], 0

    def nz(x):
        if x:
            out.append(x)
    for c in said:
        if is_syllable(c):
            l, v, t = decompose(c)
            follows_r = False
            if l == 5 and is_syllable(prev):
                follows_r = decompose(prev)[2] == 8
            if follows_r:
                out.append(0x6C)
            else:
                nz(T["ROMAN_CHO_1"][l]); nz(T["ROMAN_CHO_2"][l])
            nz(T["ROMAN_JUNG_1"][v]); nz(T["ROMAN_JUNG_2"][v]); nz(T["ROMAN_JUNG_3"][v])
            if T["ROMAN_JONG_DEFINED"][t] == 1:
                nz(T["ROMAN_JONG_1"][t]); nz(T["ROMAN_JONG_2"][t])
            else:
                out.extend(T["UNDEFINED_TEXT"])
        elif 0x314F <= c <= 0x3163:
            v = c - 0x314F
            nz(T["ROMAN_JUNG_1"][v]); nz(T["ROMAN_JUNG_2"][v]); nz(T["ROMAN_JUNG_3"][v])
        elif c in T["CHOSEONG"]:
            l = T["CHOSEONG"].index(c)
            nz(T["ROMAN_CHO_1"][l]); nz(T["ROMAN_CHO_2"][l])
        else:
            out.append(c)
        prev = c
    return out


def text(cps):
    return None if cps is None else "".join(map(chr, cps))


def init(lib_path, pron_path):
    T.update(tables(lib_path))
    T.update(tables(pron_path))


def check(lines):
    bad, samples = 0, []
    for line in lines:
        inp, hard, soft, roman = (json.loads(x) for x in line.rstrip("\n").split("\t"))
        cps = [ord(ch) for ch in inp]
        got = (text(standardize(cps, True)), text(standardize(cps, False)), text(romanize(cps)))
        for name, g, w in zip(("hard", "soft", "roman"), got, (hard, soft, roman)):
            if g != w:
                bad += 1
                if len(samples) < 10:
                    samples.append((inp, name, g, w))
    return len(lines), bad, samples


def chunks(path, size=20000):
    buf = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            buf.append(line)
            if len(buf) == size:
                yield buf
                buf = []
    if buf:
        yield buf


if __name__ == "__main__":
    lib_path, pron_path, expected = sys.argv[1:4]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    init(lib_path, pron_path)
    total = bad = 0
    samples = []
    with Pool(workers, initializer=init, initargs=(lib_path, pron_path)) as pool:
        for n, b, s in pool.imap_unordered(check, chunks(expected)):
            total += n
            bad += b
            samples.extend(s)
    for s in samples[:10]:
        print("MISMATCH", json.dumps(s, ensure_ascii=False))
    print(f"checked {total} inputs x 3 outputs, mismatches {bad}")
    sys.exit(1 if bad else 0)
