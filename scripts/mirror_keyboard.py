"""keyboard.rt 의 표를 읽어 hangul_to_qwerty·qwerty_to_alphabet·qwerty_to_hangul 을 파이썬으로 흉내 내고
es-hangul 과 대조한다. Keyboard.antt 의 표가 keyboard.rt 와 같은지도 확인한다.
사용: python3 -I mirror_keyboard.py <rattle-hangul 루트> <es-hangul node_modules> [무작위 줄 수]"""
import json, os, re, subprocess, sys, tempfile
root, nm = sys.argv[1], sys.argv[2]
n = sys.argv[3] if len(sys.argv) > 3 else "200000"
def rt_tables(path):
    src = open(path, encoding="utf-8").read()
    return {k: [int(x, 16) if x.startswith("0x") else int(x) for x in re.findall(r"0x[0-9A-Fa-f]+|\d+", b)]
            for k, b in re.findall(r"const ([A-Z_]+): \[u32; \d+\] = \[(.*?)\];", src, re.S)}
L = rt_tables(os.path.join(root, "hangul/src/lib.rt"))
K = rt_tables(os.path.join(root, "hangul/src/keyboard.rt"))
assert len(K["JAMO_KEY"]) == 51 and len(K["KEY_LETTER"]) == 58
spec = open(os.path.join(root, "hangul/specs/Keyboard.antt"), encoding="utf-8").read()
for rt_name, antt_name in [("JAMO_KEY", "jamo_key"), ("KEY_LETTER", "key_letter")]:
    body = re.search(antt_name + r" = \[(.*?)\]", spec).group(1)
    assert [int(x) for x in re.findall(r"\d+", body)] == K[rt_name], f"spec table {antt_name} differs from {rt_name}"
print("spec tables == rt tables")
def pair(a, b): return [x for x in (a, b) if x]
def parts(c):
    if 0xAC00 <= c <= 0xD7A3:
        s = c - 0xAC00; l, v, t = s // 588, s % 588 // 28, s % 28
        return [L["CHOSEONG"][l]] + pair(L["JUNG_FRONT"][v], L["JUNG_BACK"][v]) + pair(L["JONG_FRONT"][t], L["JONG_BACK"][t])
    if 0x3131 <= c <= 0x314E: i = c - 0x3131; return pair(L["CONS_FRONT"][i], L["CONS_BACK"][i])
    if 0x314F <= c <= 0x3163: i = c - 0x314F; return pair(L["JUNG_FRONT"][i], L["JUNG_BACK"][i])
    return [c]
def lookup(table, first, last, c):
    if first <= c <= last and table[c - first] != 0: return table[c - first]
    return c
key_of = lambda c: lookup(K["JAMO_KEY"], 0x3131, 0x3163, c)
letter_of = lambda c: lookup(K["KEY_LETTER"], 0x41, 0x7A, c)
def h2q(s): return [key_of(j) for c in s for j in parts(c)]
def q2a(s): return [letter_of(c) for c in s]
text = lambda cps: "".join(map(chr, cps))
with tempfile.TemporaryDirectory() as d:
    exp_path, asm_in, asm_out = (os.path.join(d, x) for x in ("exp.jsonl", "asm_in.jsonl", "asm_out.jsonl"))
    mjs = os.path.join(root, "scripts/expected_keyboard.mjs")
    subprocess.run(["node", mjs, nm, "gen", exp_path, n], check=True)
    rows = [json.loads(l) for l in open(exp_path, encoding="utf-8")]
    alpha = [q2a(r["s"]) for r in rows]
    with open(asm_in, "w") as f:
        for a in alpha: f.write(json.dumps({"cps": a}) + "\n")
    subprocess.run(["node", mjs, nm, "assemble", asm_in, asm_out], check=True)
    assembled = [json.loads(l)["out"] for l in open(asm_out, encoding="utf-8")]
bad = {"h2q": 0, "q2a": 0, "q2h": 0}
for r, a, asm in zip(rows, alpha, assembled):
    for k, got in (("h2q", text(h2q(r["s"]))), ("q2a", text(a)), ("q2h", asm)):
        if got != r[k]:
            bad[k] += 1
            if bad[k] <= 5: print("MISMATCH", k, repr(text(r["s"])), repr(got), repr(r[k]))
bmp = 0x10000 - 0x800
print(f"rows {len(rows)} (single BMP chars {bmp}, random strings {len(rows) - bmp}); mismatches {bad}")
sys.exit(1 if any(bad.values()) else 0)
