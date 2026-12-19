# rattle-hangul &middot; [![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Proved with Rattle](https://img.shields.io/badge/proved%20with-Rattle-8a2be2.svg)](https://github.com/anthropics/rattle) [![es-hangul 2.4.0](https://img.shields.io/badge/es--hangul-2.4.0-3182f6.svg)](https://github.com/toss/es-hangul)

[한국어](README.md) | English

`rattle-hangul` is a port of [es-hangul](https://github.com/toss/es-hangul) to [Rattle](https://github.com/anthropics/rattle).
It covers every public function of es-hangul: initial-consonant search, attaching particles (josa), splitting and composing jamo, Dubeolsik keyboard conversion, reading numbers, standard pronunciation and romanization.

The difference is that **every function comes with a proof**. Each one behaves exactly as its mathematical specification says, and it always terminates without panicking or overflowing. If the compiler can't check a proof, the build fails.

> Rattle is a research preview from Anthropic and has not been security audited. This library is experimental too.

## What it found in es-hangul

While proving es-hangul equal to a second spec written from the official Korean Standard Pronunciation rules, the proofs failed at words es-hangul reads differently from the rules.

| Word | es-hangul | Official rules |
|---|---|---|
| 책값 | [책갑] | [책깝] (Article 23) |
| 닭라면 | [닥라면] | [당나면] (Article 19, note) |
| 값하다 | [갑하다] | [가파다] (Article 12, note 1) |
| 히읗보다 | [히으보다] | [히읃뽀다] (Article 12, commentary) |

The causes and fixes were reported upstream as issue [#417](https://github.com/toss/es-hangul/issues/417) and PR [#418](https://github.com/toss/es-hangul/pull/418). The full list is in [STANDARDS.md](STANDARDS.md) (Korean).

## Examples

All functions take slices of Unicode code points (`u32`).

```rust
use hangul::combine::{josa, JOSA_EUL_REUL, JOSA_I_GA};
use hangul::{get_choseong, keyboard, pronunciation};
// cps: helper turning a string into a Vec<u32> of code points (defined in examples/usage)

// Initial-consonant search
let search_word = cps("라면");
let user_input = cps("ㄹㅁ");
get_choseong(&search_word);                   // ㄹㅁ
get_choseong(&search_word) == user_input;     // true

// Attaching particles
josa(&cps("사과"), JOSA_EUL_REUL);             // 사과를
josa(&cps("바나나"), JOSA_I_GA);               // 바나나가

// Recover text typed with the wrong keyboard layout
keyboard::qwerty_to_hangul(&cps("dkssudgktpdy"));          // Some(안녕하세요)

// Standard pronunciation and romanization
pronunciation::standardize_pronunciation(&cps("굳이"), true); // Some(구지)
pronunciation::romanize(&cps("닭이"));                       // Some(dalgi)
```

The full program is [`examples/usage`](examples/usage/src/main.rt). The results in the comments are its actual output.

## What is proved

The contract of `get_choseong` is one line.

```rust
pub fn get_choseong(text: &[u32]) -> Vec<u32>
    ensures { result ≡ spec_choseongs text.now }
```

`spec_choseongs` is a mathematical definition in [`hangul/specs/Syllable.antt`](hangul/specs/Syllable.antt). It states the Unicode Hangul syllable formula (`U+AC00 + (initial×21 + medial)×28 + final`) directly.

When `bazel build //hangul:hangul` passes:

- **Matches the spec**: every function returns what its definition in `hangul/specs/` says.
- **Safe and terminating**: no panics, integer overflow or out-of-bounds access, and every call returns (`#![total]`).
- **No escape hatches**: no axioms, `proved = False`, unproved markers or `unsafe`.

The same build checks theorems that relate the specs to each other ([`Roundtrip.antt`](hangul/proofs/Roundtrip.antt), [`NumberRead.antt`](hangul/proofs/NumberRead.antt)).

- **Split–compose round trip**: for every non-empty string `s` of complete syllables, `assemble(disassemble(s)) = Some(s)`. The empty string gives `None`, as in es-hangul.
- **Dubeolsik round trip**: for every string `s` of complete syllables, including the empty one, `qwerty_to_hangul(hangul_to_qwerty(s)) = Some(s)`. Hangul typed on Dubeolsik comes back as the same text.
- **Number reading is injective**: with the spacing flag fixed, `number_to_hangul` reads different numbers below 10^20 (all of `u64`) as different text. The proof builds a function that reads the text back into the number. The same method proves `number_to_hangul_mixed` (the 1,234만 5,678 form with Arabic digits) injective as well ([`NumberMixed.antt`](hangul/proofs/NumberMixed.antt)).
- **Syllable indices**: a syllable built by `compose` from in-range initial, medial and final indices `decompose`s back to the same indices, so `compose` is injective.

<details>
<summary>Amount reading and comparison CLI theorems</summary>

- **Amount reading** (`amount_to_hangul` is deprecated in es-hangul; use `number_to_hangul` instead): for positive integers below 10^20, `amount_to_hangul` equals `number_to_hangul` with a leading '일' added (1000 → 일천). The exception is a bug in es-hangul's amountToHangul, copied here: when a group other than the first is of the form 1000, 1100, 1010, 10 …, it drops that group's 만/억/조 (110000000 → 일억천). The theorem excludes exactly that case, and outside it amount reading is proved injective. Because of the bug it is not injective overall, and a proved example shows this (10000001101010 and 10011010100000 both read 일십조백십천십, [`NumberAmount.antt`](hangul/proofs/NumberAmount.antt)).
- **Comparison CLI**: a theorem about the executable's syscall log. `main` only ever reads stdin and writes stdout. If it exits 0, it read stdin to the end (a read that returned 0), and all the bytes it wrote to stdout are the spec output for all the bytes it read (each line's spec result, UTF-8 encoded). The mode is whether the first argument is exactly `number`. For UTF-8 lines every output code point is a Unicode scalar value, so the branch that replaces invalid values with U+FFFD is never used and the output is always valid UTF-8 ([`cli/proofs/Scalars.antt`](cli/proofs/Scalars.antt)). If it exits 1, one of three things happened: a stdin read failed and nothing was written; stdin was read to the end but a line is not UTF-8, and nothing was written; or a write to stdout moved no bytes, after only a proper prefix of the spec output had been written. Rattle's Linux I/O model and the std and core contracts are trusted ([`cli/specs/Io.antt`](cli/specs/Io.antt)).

</details>

The official rules of the National Institute of Korean Language are also written down, article by article, as a second spec ([`specs/Standard/`](hangul/specs/Standard/)). Theorems show where es-hangul's behaviour agrees with them; where it does not, [STANDARDS.md](STANDARDS.md) (Korean) lists the article and an example.

- **Romanization**: for any text without standalone jamo (ㄱ–ㅣ), `romanize` writes es-hangul's pronunciation exactly as a spec copied from Chapter 2 of the Revised Romanization of Korean would. A companion theorem shows es-hangul's pronunciation is always in standard form (only the seven final sounds of Article 8, and no final ㄱ·ㄷ·ㅂ·ㄹ left before a vowel).
- **Final consonants (Standard Pronunciation, Articles 8–16)**: the final consonant of a word is its representative sound (Articles 9–11), except a final 'ㅎ'. Before a particle or ending that starts with a vowel, finals carry over as the rules say (Article 12-4 and Articles 13, 14 and 16), except where es-hangul guesses an inserted 'ㄴ'. That guess reads 금요일 as [금묘일] instead of [그묘일].
- **Assimilation and tensing (Standard Pronunciation, Articles 17–23)**: palatalization (Article 17), nasalization (Articles 18–19), lateralization (Article 20), 'ㅎ' contraction (Article 12) and tensing after ㄱ, ㄷ, ㅂ (Article 23) agree with the rules except for seven differences, which are explicit conditions of the theorem. For example, es-hangul reads 책값 as [책갑], 감기 as [감끼] and 넓네 as [넘네], where the rules give [책깝], [감기] and [널레].
- **Whole text**: the final-consonant and assimilation theorems are about one pair of neighbouring syllables. A further theorem lifts them to whole text: for text of syllables and spaces where no position falls in the list of differences, `standardize_pronunciation` gives exactly the pronunciation the official-rule spec computes.
- **Articles that need morphology (Article 11 proviso, Articles 24, 25, 29, 30)**: a separate spec takes a morpheme mark at each boundary, such as "verb stem + ending" or "sai-siot", and whole-text theorems pin down which marks es-hangul implicitly assumes. When a word's real boundaries match that assumption es-hangul follows the rules; where they don't, the mismatch is one of the differences in [STANDARDS.md](STANDARDS.md).

<details>
<summary>Morphology theorems in detail</summary>

a separate spec takes a mark at each boundary, such as "verb stem + ending", "compound boundary where 'ㄴ' is inserted" or "sai-siot". es-hangul's tensing equals Articles 24–25 when every boundary is taken as stem + ending (right for 신고 [신꼬], wrong for 감기 [감끼], where that assumption fails). For 'ㄴ' insertion, the preceding vowel and final decide where es-hangul matches Article 29 (막일 [망닐]) and where it does not (꽃잎 [꼬칩]); a third branch (금요일 [금묘일], 집일 [집빌]) is proved to match no morpheme mark at all. For sai-siot it gives the permitted reading [낻까], not the principal one [내까]. The tensing and 'ㄴ'-insertion theorems are lifted to whole text: for text of syllables and spaces, es-hangul's output equals the rule spec with the marks es-hangul implicitly assumes at each boundary (stem + ending before a consonant, compound boundary where it inserts 'ㄴ', grammatical morpheme otherwise). So when a word's real boundaries match that assumption es-hangul follows the rules, and where they don't, the mismatch is one of the differences in [STANDARDS.md](STANDARDS.md). Sai-siot is lifted to whole text as well: whichever 'ㅅ' finals the writer marks as sai-siot, es-hangul's output equals the rule spec with Article 30.1's permitted reading (냇가 [낻까]) and Article 30.2 (콧날 [콘날]) at those boundaries. Article 30.3 (깻잎 [깬닙]) matches only for the five words in es-hangul's exception table.

</details>

Not proved yet:

- Amount reading for decimal parts and integer parts of 10^20 or more. `amount_to_hangul` is deprecated in es-hangul, so this is intentionally not pursued.
- Round trips for text with standalone jamo. They do not hold: `ㅗㅏ` becomes `ㅘ`.
- The pronunciation spec follows es-hangul's rule pipeline, so "behaves as specified" does not by itself mean "follows the official standard pronunciation rules". The proved agreement with the official rules, and the known differences, are in [STANDARDS.md](STANDARDS.md).

See [SPEC.md](SPEC.md) (Korean) for the details.

## Functions

| Module | Functions | es-hangul |
|---|---|---|
| `hangul` | `disassemble` `get_choseong` `has_batchim` `compose` `decompose` `is_syllable` | `disassemble` `getChoseong` `hasBatchim` |
| `hangul::combine` | `assemble` `combine_character` `combine_vowels` `can_be_choseong` `can_be_jungseong` `can_be_jongseong` `get_jungseong` `get_jongseong` `remove_last_character` `josa` `josa_pick` | `assemble` `combineCharacter` `combineVowels` `canBe*` `getJungseong` `getJongseong` `removeLastCharacter` `josa` `josa.pick` |
| `hangul::keyboard` | `hangul_to_qwerty` `qwerty_to_alphabet` `qwerty_to_hangul` | `convertHangulToQwerty` `convertQwertyToAlphabet` `convertQwertyToHangul` |
| `hangul::number` | `number_to_hangul` `number_to_hangul_mixed` `amount_to_hangul` (deprecated in es-hangul; use `number_to_hangul`) `days` `susa` `seosusa` | same names |
| `hangul::pronunciation` | `standardize_pronunciation` `romanize` | same names |

Where es-hangul throws, these functions return `None`. Particles are chosen with 14 constants, from `JOSA_I_GA` (이/가) to `JOSA_IRA_RA` (이라/라).

## Does it match es-hangul?

The compiled binary was compared with es-hangul 2.4.0 directly.

| Comparison | Size | Mismatches |
|---|---|---|
| The real binary, [`scripts/e2e.mjs`](scripts/e2e.mjs) | 30,000 text lines × 43 outputs, 42,001 number lines × 9 outputs | 0 |
| A Python copy of the same logic, [`scripts/check_all.sh`](scripts/check_all.sh) | every BMP character, every syllable × jamo pair, every number 0–1,000,000, 4.3M pronunciation pairs | 0 |

A few behaviours differ on purpose:

- With a compound vowel letter, `combineCharacter('ㄱ', 'ㅘ')` returns a stray character (U+ABE4) in es-hangul. Here it returns `과`. A fix is open upstream ([#407](https://github.com/toss/es-hangul/pull/407)).
- Above 2^53, es-hangul reads numbers through floating point and gets some wrong. Here `u64` values are read exactly.
- Removing a character outside the BMP, such as an emoji, removes half a UTF-16 pair in es-hangul. Here it removes the whole character.

## Building

You need x86-64 Linux with AVX2 and at least 16 GiB of memory. Rattle has no prebuilt compiler, so you bootstrap it once. This takes 4–6 hours on 12 cores with 32 GiB.

```sh
git clone https://github.com/anthropics/rattle.git
cd rattle && git checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
cd rattle && (cd ../antt && rustup target add x86_64-unknown-linux-musl) && ./bootstrap.sh
cd ../..

git clone https://github.com/kmsk99/rattle-hangul.git    # next to the rattle folder
cd rattle-hangul
bazel build //hangul:hangul          # check the proofs
bazel run //examples/usage           # run the example
```

## Contact

Please report bugs and ask questions in [Issues](https://github.com/kmsk99/rattle-hangul/issues). For anything else, email mason@masonkim.kr.

## Thanks to

- [es-hangul](https://github.com/toss/es-hangul): this library's behaviour, tables and algorithms all follow es-hangul. Thanks to Toss and the es-hangul contributors.
- [Rattle](https://github.com/anthropics/rattle): thanks to Anthropic for releasing a language whose proofs reach the executable.

## License

MIT © kmsk99. See [LICENSE](LICENSE).
The notice for es-hangul (MIT © Viva Republica, Inc) is in [NOTICE](NOTICE).
