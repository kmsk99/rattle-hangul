"""lib.rt 의 표를 읽어 disassemble·getChoseong·hasBatchim 을 파이썬으로 흉내 내고,
es-hangul 실물이 만든 기대값(JSON)과 전수 대조한다. 사용: python3 -I check_tables.py lib.rt expected.json"""
import json, re, sys
src = open(sys.argv[1], encoding="utf-8").read()
T = {}
for name, body in re.findall(r"const ([A-Z_]+): \[u32; \d+\] = \[(.*?)\];", src, re.S):
    T[name] = [int(x, 16) if x.startswith("0x") else int(x) for x in re.findall(r"0x[0-9A-Fa-f]+|\d+", body)]
for k, n in [("CHOSEONG",19),("JUNG_FRONT",21),("JUNG_BACK",21),("JONG_FRONT",28),("JONG_BACK",28),("CONS_FRONT",30),("CONS_BACK",30)]:
    assert len(T[k]) == n, (k, len(T[k]))
def pair(a, b): return [x for x in (a, b) if x]
def parts(c):
    if 0xAC00 <= c <= 0xD7A3:
        s = c - 0xAC00; l, v, t = s // 588, s % 588 // 28, s % 28
        return [T["CHOSEONG"][l]] + pair(T["JUNG_FRONT"][v], T["JUNG_BACK"][v]) + pair(T["JONG_FRONT"][t], T["JONG_BACK"][t])
    if 0x3131 <= c <= 0x314E: i = c - 0x3131; return pair(T["CONS_FRONT"][i], T["CONS_BACK"][i])
    if 0x314F <= c <= 0x3163: i = c - 0x314F; return pair(T["JUNG_FRONT"][i], T["JUNG_BACK"][i])
    return [c]
SP = set(range(9, 14)) | {0x20, 0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF} | set(range(0x2000, 0x200B))
def cho(c):
    if 0xAC00 <= c <= 0xD7A3: return [T["CHOSEONG"][(c - 0xAC00) // 588]]
    if 0x1100 <= c <= 0x1112: return [T["CHOSEONG"][c - 0x1100]]
    if c in (0x2000, 0x2001): return [c + 2]
    if 0x3131 <= c <= 0x314E or c in SP: return [c]
    return []
def batchim(c, only):
    if not (0xAC00 <= c <= 0xD7A3): return False
    t = (c - 0xAC00) % 28
    return {"any": t != 0, "single": t != 0 and T["JONG_BACK"][t] == 0, "double": T["JONG_BACK"][t] != 0}[only]
exp = json.load(open(sys.argv[2]))
bad = 0
for row in exp:
    c = row["c"]
    got = {"dis": "".join(map(chr, parts(c))), "cho": "".join(map(chr, cho(c))),
           "any": batchim(c, "any"), "single": batchim(c, "single"), "double": batchim(c, "double")}
    for k, v in got.items():
        if row[k] != v:
            bad += 1
            if bad <= 10: print("MISMATCH", hex(c), k, repr(row[k]), repr(v))
print(f"checked {len(exp)} code points, mismatches {bad}")
# AnTT 명세용 10진 표
for k in ["CHOSEONG","JUNG_FRONT","JUNG_BACK","JONG_FRONT","JONG_BACK","CONS_FRONT","CONS_BACK"]:
    print(f"TABLE {k} = [ " + ", ".join(map(str, T[k])) + " ]")
