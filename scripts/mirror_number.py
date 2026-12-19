"""number.rt 의 표를 읽어 같은 알고리즘을 파이썬으로 돌리고 es-hangul 기대값과 대조한다.
사용: python3 -I mirror_number.py ../hangul/src/number.rt expected_number.jsonl"""
import json, re, sys
src = open(sys.argv[1], encoding="utf-8").read()
def num(x): return int(x, 16) if x.startswith("0x") else int(x)
A = {n: [num(x) for x in re.findall(r"0x[0-9A-Fa-f]+|\d+", b)]
     for n, b in re.findall(r"const ([A-Z_]+): \[u32; \d+\] = \[(.*?)\];", src, re.S)}
C = {n: num(v) for n, v in re.findall(r"const ([A-Z_]+): u32 = (0x[0-9A-Fa-f]+|\d+);", src)}

def push_some(o, c):
    if c: o.append(c)
def push_unit(o, p):
    for k in range(4): push_some(o, A["UNITS"][p * 4 + k])
def push_word2(o, t, i): push_some(o, A[t][i * 2]); push_some(o, A[t][i * 2 + 1])
def push_digit(o, d, pos):
    if d == 0: return
    if not (d == 1 and pos > 0): o.append(A["NUMBERS"][d])
    if pos > 0: o.append(A["CARDINALS"][pos])
def push_group(o, v):
    push_digit(o, v // 1000, 3); push_digit(o, v // 100 % 10, 2); push_digit(o, v // 10 % 10, 1); push_digit(o, v % 10, 0)
def push_ascii_group(o, v):
    z = C["DIGIT_ZERO"]
    if v >= 1000: o += [z + v // 1000, C["COMMA"], z + v // 100 % 10, z + v // 10 % 10]
    elif v >= 100: o += [z + v // 100, z + v // 10 % 10]
    elif v >= 10: o += [z + v // 10]
    o.append(z + v % 10)
def push_part(o, g, place, spacing, started, mixed):
    if g == 0: return started
    if started and spacing: o.append(C["SPACE"])
    (push_ascii_group if mixed else push_group)(o, g)
    push_unit(o, place); return True
def push_groups(o, n, spacing, mixed):
    assert n < 1 << 64
    g = [n // 10**16, n // 10**12 % 10000, n // 10**8 % 10000, n // 10**4 % 10000, n % 10000]
    s = False
    for i, place in enumerate([4, 3, 2, 1, 0]): s = push_part(o, g[i], place, spacing, s, mixed)
def number_to_hangul(n, sp):
    o = []
    if n == 0: o.append(C["YEONG"])
    else: push_groups(o, n, sp, False)
    return o
def number_to_hangul_mixed(n, sp):
    o = []
    if n == 0: o.append(C["DIGIT_ZERO"])
    else: push_groups(o, n, sp, True)
    return o
def push_amount_step(o, pronun, first, d, place):
    read = d != 0 and (d > 1 or place % 4 == 0 or first)
    if read and d < 10: o.append(A["NUMBERS"][d])
    if (read or pronun) and place % 4 == 0: push_unit(o, place // 4)
    if d != 0 and place % 4 != 0: o.append(A["CARDINALS"][place % 4])
    return (read or pronun) and place % 4 != 0
def push_amount_int(o, ds):
    L = len(ds); pronun = True; i = 0
    while i + 1 < L:
        pronun = push_amount_step(o, pronun, i == 0, ds[i], L - i - 1)
        i += 1
    push_some(o, A["NUMBERS"][ds[L - 1]])
def push_decimals(o, ds):
    for d in ds:
        if d < 10: o.append(A["DECIMALS"][d])
def digits_before_dot(text):
    z = C["DIGIT_ZERO"]; out = []; i = 0
    while i < len(text) and text[i] != C["DOT"]:
        c = text[i]
        if z <= c <= z + 9: out.append(c - z)
        i += 1
    return out
def after_first_dot(text):
    i = 0
    while i < len(text) and text[i] != C["DOT"]: i += 1
    return i + 1 if i < len(text) else len(text)
def leading_zeros(ds):
    i = 0
    while i < len(ds) and ds[i] == 0: i += 1
    return i
def trimmed_len(ds):
    k = len(ds)
    while k > 0 and ds[k - 1] == 0: k -= 1
    return k
def amount_to_hangul(text):
    int_raw = digits_before_dot(text)
    after = after_first_dot(text)
    dec_raw = digits_before_dot(text[after:])
    start = 0 if (len(int_raw) == 1 and int_raw[0] == 0) else leading_zeros(int_raw)
    ints = int_raw[start:]
    if len(ints) > 80: return None
    dec_len = trimmed_len(dec_raw)
    o = []
    if (len(ints) == 1 and ints[0] == 0) or (len(ints) == 0 and len(dec_raw) > 0): o.append(C["YEONG"])
    elif len(ints) > 0: push_amount_int(o, ints)
    if dec_len > 0:
        o.append(C["JEOM"])
        push_decimals(o, dec_raw[:dec_len])
    return o
def days(n):
    assert 1 <= n <= 30
    o = []; tens, ones = n // 10, n % 10
    if ones == 0:
        return list({1: A["YEOLHEUL"], 2: A["SEUMUNAL"], 3: A["SEOREUNNAL"]}[tens])
    if tens == 1: o.append(C["YEOL"])
    elif tens == 2: o += A["SEUMU"]
    k = ones * 3
    for j in range(3): push_some(o, A["DAYS_ONES"][k + j])
    return o
def susa(n, classifier):
    assert 1 <= n <= 100
    o = []
    if classifier and n == 20: return list(A["SEUMU"])
    tens, ones = n // 10, n % 10
    push_word2(o, "TENS", tens)
    if classifier and 1 <= ones <= 4: o.append(A["CLASSIFIERS"][ones])
    else: push_word2(o, "SUSA_ONES", ones)
    return o
def seosusa(n):
    assert n >= 1
    if n >= 100: o = number_to_hangul(n, False)
    else:
        o = []
        if n == 1: o.append(C["CHEOT"])
        elif n == 2: o.append(C["DUL"])
        elif n == 20: o += A["SEUMU"]
        else: push_word2(o, "TENS", n // 10); push_word2(o, "SEOSUSA_ONES", n % 10)
    o.append(C["JJAE"]); return o

S = lambda cps: "".join(map(chr, cps))
bad = 0; count = {}; seen_h = {}; seen_m = {}; collide = 0
def check(kind, got, want, key):
    global bad
    count[kind] = count.get(kind, 0) + 1
    if got != want:
        bad += 1
        if bad <= 15: print("MISMATCH", kind, key, repr(got), repr(want))
for line in open(sys.argv[2], encoding="utf-8"):
    r = json.loads(line)
    if r["k"] == "n":
        n = int(r["n"])
        for kind, got, want in [("numberToHangul", S(number_to_hangul(n, False)), r["h"]),
                                ("numberToHangul+spacing", S(number_to_hangul(n, True)), r["hs"]),
                                ("numberToHangulMixed", S(number_to_hangul_mixed(n, False)), r["m"]),
                                ("numberToHangulMixed+spacing", S(number_to_hangul_mixed(n, True)), r["ms"])]:
            check(kind, got, want, n)
        if "o" in r: check("seosusa", S(seosusa(n)), r["o"], n)
        for seen, f in [(seen_h, number_to_hangul), (seen_m, number_to_hangul_mixed)]:
            t = S(f(n, False))
            if t in seen and seen[t] != n: collide += 1
            seen[t] = n
    elif r["k"] == "s":
        check("susa", S(susa(r["n"], False)), r["a"], r["n"]); check("susa+classifier", S(susa(r["n"], True)), r["c"], r["n"])
    elif r["k"] == "d":
        check("days", S(days(r["n"])), r["a"], r["n"])
    elif r["k"] == "a":
        g = amount_to_hangul([ord(ch) for ch in r["s"]])
        check("amountToHangul", None if g is None else S(g), r["r"], r["s"])
for k, v in count.items(): print(f"{k}: {v}")
print(f"injectivity collisions (numberToHangul, Mixed; no spacing): {collide} over {len(seen_h)}/{len(seen_m)} distinct inputs")
print(f"mismatches {bad}")
sys.exit(1 if bad else 0)
