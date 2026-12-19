# rattle-hangul 명세 초안

es-hangul(toss, MIT, v2.4.0 / 커밋 0ecc91e)을 Rattle로 옮기고, 핵심 성질을
x86 바이트까지 증명한다. 작성일 2026-12-19. 대상 Rattle 커밋 `3237c149`.

## 설계 원칙

1. **명세는 유니코드, 동작 일치는 테스트.** 정리는 유니코드 한글 음절 공식
   (U+AC00 + (초성×21 + 중성)×28 + 종성)으로 세운다. es-hangul과 같은 결과를
   내는지는 JS 원본과 대조 테스트로 확인한다. es-hangul의 세부 동작은 명세가 아니다.
2. **두 층.** Rattle 표준 라이브러리는 대부분 기능 계약이 없다(GUIDE "What is
   missing": 반복자가 무엇을 내놓는지에 기대는 증명 불가). 그래서
   - 핵심 층: 코드포인트 `u32` 슬라이스 위의 순수 함수. 계약·증명은 여기서 한다.
   - 바깥 층: UTF-8 ↔ 코드포인트 변환. 직접 작성하고 따로 증명하거나, 1차에서는 신뢰 경계로 둔다.
3. **FFI 없음.** 외부 C 호출이 들어가면 정리가 실행 파일을 덮지 못한다.

## 1차 범위 (core · keyboard · number)

| 함수 | 증명할 성질 (초안) |
|---|---|
| `compose(cho, jung, jong)` / `decompose(syllable)` | 음절 범위(가–힣) 안에서 서로 역함수. 11,172개 전부에 대한 전단사 |
| `has_batchim(c, only)` | 종성 인덱스 ≠ 0 과 동치, 홑/겹받침 구분이 표와 일치 |
| `get_choseong(s)` | 출력 길이 = 완성형 음절·자음 수, 각 출력이 해당 음절의 초성 |
| `disassemble(s)` / `assemble(parts)` | **완성형 음절만으로 된 문자열이면 `assemble(disassemble(s)) == s`** |
| `josa(word, pair)` | 받침 유무(및 ㄹ 받침 예외: 으로/로)에 따라서만 고른다 |
| `convert_hangul_to_qwerty` / `convert_qwerty_to_hangul` | 완성형 음절 문자열에서 왕복 시 원래대로 |
| `number_to_hangul(n)` | 결과가 단사(서로 다른 수 → 서로 다른 문자열), 범위 안 전부 정의됨 |

`pronunciation`(romanize · standardizePronunciation)은 표준 발음법 예외가 많아 1차에서 뺀다.

## 확인된 사실

- **왕복 정리는 조건이 필요하다.** 낱자가 섞이면 깨진다: `"ㅗㅏ"` → 재조합 `"ㅘ"`,
  `"으ㅣ"` → `"의"`. es-hangul의 탐욕적 조합 때문이다.
- **완성형 음절만이면 반례 0건** (es-hangul 2.4.0 실물, 2026-12-19):
  단일 음절 11,172개 전수, 두 음절 쌍 17,830,512개(둘째 음절은 7개 간격 표본). 검사 스크립트는 `scripts/`로 옮길 것.

## 코드 현황 (2026-12-19, `bazel build //hangul:hangul` 통과 — 모든 함수의 계약이 증명됨)

증명은 원격 x86-64 Linux 빌드 머신에서 돌렸다. 공리·`proved = False`·미증명 표시는 없다. 각 모듈은 일부러 코드를 깨뜨려
검사기가 거부하는지 확인했다(뮤테이션 시험).

### 증명하며 바꾼 것 (동작은 es-hangul 대조 불일치 0 그대로)

- `qwerty_to_hangul` 은 `Option` 을 돌려준다. 조합에 실패하면(es-hangul 은 예외) `None`.
- 표 상수는 `pub const` 이고, 명세에는 같은 표를 10진 목록으로 적은 뒤 `proofs/Lib.antt` 에서 `refl` 로
  같음을 보인다(명세에서 `types` 의 상수를 이름으로 가져올 수 없어서). 발음 모듈의 표 43개도 이렇게 옮겼다.
- 명세의 `form`(조사)은 같은 값을 내는 `nz_range` 로 다시 적었다.
- 루프가 긴 함수는 명세의 구조대로 작은 함수로 나눴다: 금액 읽기(`digits_before_dot`·`after_first_dot`·
  `leading_zeros`·`trimmed_len`·`push_amount_step`), 발음(`index_in`·`split_syllables`·`process_all`·
  `phrase_end`·`list_eq`·`exception_word`·로마자 도우미들).
- `push_decimals`·`push_amount_step` 은 숫자가 10 미만일 때만 표를 읽는다. `requires` 로 이미 막힌 경우라
  동작은 같고, 증명에서 범위 사실을 끌어올 필요가 없어졌다.

es-hangul 2.4.0 의 공개 함수 전부를 옮겼다 (`convertAlphabetToQwerty` 는 원본에 구현이 없어 제외).

| 모듈 | 파일 | 함수 |
|---|---|---|
| 음절 | `src/lib.rt`, `specs/Syllable.antt` | is_syllable, compose, decompose, has_batchim, disassemble, get_choseong, is_js_space |
| 조합 | `src/combine.rt`, `specs/Compose.antt` | assemble, combine_character, combine_vowels, can_be_*, get_jungseong, get_jongseong, remove_last_character, josa, josa_pick |
| 키보드 | `src/keyboard.rt`, `specs/Keyboard.antt` | hangul_to_qwerty, qwerty_to_alphabet, qwerty_to_hangul |
| 숫자 | `src/number.rt`, `specs/Number.antt` | number_to_hangul(_mixed), amount_to_hangul, days, susa, seosusa |
| 발음 | `src/pronunciation.rt`, `specs/Pronunciation.antt` | standardize_pronunciation (규칙별 함수), romanize |

루프 불변식은 `proofs/Invariants.antt` 하나에 모았다 (exprc 이름 규칙: 모듈 m 의 함수 f 는 `m-f`).

### 증명된 것과 아닌 것 (2026-12-19 조정자 확인)

- **증명됨**: `hangul` 크레이트의 모든 함수가 각자의 AnTT 명세와 같은 값을 내고, 패닉·오버플로 없이 끝난다(`#![total]`).
  `proved = False`·axiom·`unproved`·`#[partial]`·`unsafe` 없음. `bazel build //hangul:hangul` 통과.
  일부러 틀린 코드(lib.rt `has_batchim`, number.rt `push_amount_step`)는 빌드가 거부했다.
- **명세끼리의 정리** (`proofs/Roundtrip.antt`, 같은 빌드에서 검사):
  - 분해·조합 왕복 `assemble-syllables`: `all_syllables (c ∷ rest) ≡ true → assemble (c ∷ rest) ≡ Some (c ∷ rest)`.
    코드 수준 합성 `assemble-disassemble`: `assemble (disassemble s) ≡ Some s` (s 는 비어 있지 않은 완성형 음절 글).
    빈 글은 `assemble [] ≡ None`. 증명 방법: 음절 11,172개 각각의 사실은 계산(`of_all_below … refl`)으로,
    앞 음절 받침과 다음 초성이 겹받침을 만들었다가 모음에서 다시 갈라지는 두 걸음은 받침 28 × 초성 19 표 계산과
    `grind_qf` 로, 누적값의 앞부분이 바뀌지 않는다는 것(`fold-local`)은 귀납으로 보였다.
    가정을 "음절 또는 자모"로 넓히면 빌드가 거부한다.
  - 두벌식 왕복 `qwerty-roundtrip`: `all_syllables s ≡ true → qwerty_to_hangul (keys (disassemble s)) ≡ Some s`
    (빈 글 포함). `keys (disassemble s)` 는 `hangul_to_qwerty` 의 계약, `qwerty_to_hangul` 은 그 함수의 계약 명세다.
    음절을 푼 홑자모마다 `letter_of (key_of x) ≡ x` 이고 `parts x ≡ [ x ]` 임을 11,172개 계산으로 보이고,
    분해·조합 왕복으로 넘겼다.
  - 숫자 읽기 단사 `hangul_number-injective` (`proofs/NumberRead.antt`):
    `n < 10^20 → m < 10^20 → hangul_number n s ≡ hangul_number m s → n ≡ m` (띄어쓰기 s 고정, u64 전체 포함).
    읽은 글을 수로 되돌리는 `parse_number` 를 명세 쪽에 만들고 `parse_number (hangul_number n s) ≡ n` 을 보였다.
    0..9999 묶음과 단위(만·억·조·경)의 1만 × 5 경우는 계산으로, 다섯 묶음을 잇는 것은 귀납과 산술로.
    한계를 10^21 로 넓히거나 되읽기 표를 하나 틀리게 바꾸면 빌드가 거부한다.
  - 숫자 섞어 읽기 단사 `hangul_mixed-injective` (`proofs/NumberMixed.antt`):
    `n < 10^20 → m < 10^20 → hangul_mixed n s ≡ hangul_mixed m s → n ≡ m`. 같은 방법으로 아라비아 숫자·쉼표·만억조경을
    되읽는 `parse_mixed` 를 만들고 `parse_mixed (hangul_mixed n s) ≡ n` 을 보였다. 되읽기의 자릿수 곱을 10 에서 9 로 바꾸거나
    한계를 10^21 로 넓히면 빌드가 거부한다.
  - 금액 읽기 `amount-number`·`amount-injective` (`proofs/NumberAmount.antt`, `amount_to_hangul` 은 es-hangul 에서 deprecated — `number_to_hangul` 사용 권장): `amount_to_hangul` 의 계약 `amount_words` 에 대해,
    `0 < n → n < 10^20 → drops n ≡ false → amount_words (dec20 n) ≡ Some (fix (hangul_number n false))`.
    `dec20 n` 은 n 을 앞 0 을 채운 스무 자리 ASCII 숫자로 쓴 글, `fix` 는 읽은 글이 십·백·천으로 시작하면 앞에 '일' 을 붙인다
    (1000 → 일천). `drops n` 은 맨 앞이 아닌 만·억·조 묶음이 0 이 아니고, 끝자리가 0 이며, 나머지 자리가 모두 0 또는 1 인 경우
    (1000·1100·1010·10 …)다. 이때 es-hangul 의 amountToHangul 은 그 묶음의 단위를 빠뜨린다:
    `amount-drop-witness` 110000000 → 일억천 (숫자 읽기는 일억천만). 그 결과 금액 읽기는 단사가 아니다:
    `amount-collision` 10000001101010 과 10011010100000 이 둘 다 일십조백십천십. `drops` 가 거짓인 수끼리는
    `amount-injective` 로 단사다. 앞 0 이 없는 보통의 십진 표기 `dec n` 으로도 같다(`amount-decimal`,
    `amount-decimal-injective`). `drops` 는 넓게 잡은 조건이 아니다: `drop-all` 은 0..9999 의 모든 묶음에서 `bad` 인 묶음은
    0 이 아니면서 단위가 나오지 않는다는 것을 계산으로 보인다(`emit-all` 은 반대 방향). 파이썬 미러로 n < 10^20 의 29만여 수를
    먼저 대조했고, es-hangul 실물로 두 예를 확인했다. `bad` 의 천의 자리 조건을 1 에서 0 으로 좁히거나, 십의 자리 조건을 빼서
    넓히거나, `fix` 의 '일' 을 다른 글자로 바꾸면 빌드가 거부한다.
    0..9999 묶음은 계산으로, 다섯 묶음을 잇는 것은 맨 앞 묶음의 자리(10^16·10^12·10^8·10^4·1)로 나눈 다섯 경우로.
  - 음절 번호 `compose-index` (`proofs/Roundtrip.antt`, 전부터 있던 것)·`compose-injective` (`proofs/SyllableIndex.antt`, 새것): `a < 19 → b < 21 → t < 28 →`
    `cho_index (compose a b t) ≡ a` 등. `decompose` 의 계약(indices)이 이 세 함수이므로 곧 `decompose (compose a b t) ≡ (a, b, t)`,
    그리고 `compose a b t ≡ compose a2 b2 t2 → (a, b, t) ≡ (a2, b2, t2)`. 범위를 t < 29 로 넓히면 빌드가 거부한다.
- **국립국어원 규정과의 정리** (`proofs/Standard.antt`, 규정 명세는 `specs/Standard/`, 자세한 것은 `STANDARDS.md`):
  - 로마자 표기법 `roman-standard`: `pronounced p ≡ true → roman_list 0 p ≡ romanize_std p`.
    `romanize_std` 는 국어의 로마자 표기법 제2장(표기 일람·붙임 1·2)을 그대로 옮긴 것이다. `pronounced` 는
    입력이 표준 발음의 꼴(음절·띄어쓰기만, 받침은 제8항의 7개, 모음 앞에 받침 ㄱ·ㄷ·ㅂ·ㄹ 이 남지 않음)이라는 조건이다.
    따름정리 `romanize-standard`: `standardize text false ≡ Some p → pronounced p ≡ true → romanize text ≡ Some (romanize_std p)`.
    규정 표를 하나 틀리게(ㅠ yu → yo, 받침 ㅇ ng → n) 바꾸거나 `pronounced` 의 연음 조건을 빼면 빌드가 거부한다.
    가정을 없앤 정리 `romanize-standard-text` (`proofs/StandardRoman.antt`):
    `no_jamo text ≡ true → standardize text false ≡ Some p → romanize text ≡ Some (romanize_std p)`.
    `no_jamo` 는 한글 호환 자모 낱자(U+3131~U+3163)가 없다는 것뿐이다. 중심은 `said-standardize`: es-hangul 의 발음은
    (`pronounced` 를 띄어쓰기 밖 글자까지 넓힌) `said_ok` 를 늘 만족한다. `step` 한 자리 1,970만 경우를 63조각으로 계산하고
    어절·띄어쓰기·예외 단어로 귀납했다. 계산 조건을 "받침 뒤 'ㅇ' 금지" 로 바꾸거나 낱자 범위에서 ㄱ 을 빼면 빌드가 거부한다.
  - 받침의 발음 (표준 발음법 제8~16항, `specs/Standard/Coda.antt`). es-hangul 의 이웃 음절 규칙 `step` 한 자리에 대해
    가능한 입력 전부(경음화 2 × 자모 이름 3 × 앞 모음 21 × 받침 28 × 뒤 모음 21 × 뒤 받침 28)를 계산으로 확인했다.
    `final-standard`: 어절 끝 받침 = 제9~11항 대표음 (받침 'ㅎ' 만 제외, `final-h` 가 차이를 적음).
    `ending-standard`: 모음으로 시작된 형식 형태소 앞에서 (받침, 첫소리) = 제12항 4·제13·14·16항
    (조건: 자모 이름 표시가 맞고, `inserts_n`(es-hangul 의 'ㄴ' 첨가 추정, 차이 D29)이 아니고, 제17항 자리가 아님).
    제9항 표·제14항 된소리를 틀리게 바꾸거나 D29 조건을 빼면 빌드가 거부한다.
  - 음의 동화·경음화 (표준 발음법 제17~23항, `specs/Standard/Assimilation.antt`).
    `ending-standard-17`: 위 `ending-standard` 에서 제17항 자리 조건을 없앤 것 (규정 결과는 `before_ending_17`).
    `consonant-standard`: 자음으로 시작하는 음절 앞(첫소리 'ㅇ' 제외)에서 (받침, 첫소리) = `before_consonant`
    (제12항 1~3·붙임1 → 대표음 → 제19·18·20·23항). 조건: `differs hard t l t2 ≡ false`, 곧 차이 D23 D24 D19 D20 D18 D12 F-ㅎ 가
    아님. 경우 3,941만 개를 단계 한도에 맞게 126조각(`consonant_slice`)으로 계산하고 `add_one` 으로 이어 붙였다.
    제19항(ㅂ 뒤 ㄹ)·제23항(ㅈ)·제17항(ㅌ+ㅣ) 항목을 틀리게 바꾸거나 D12 조건을 빼면 빌드가 거부한다.
  - 글 전체 (`proofs/StandardText.antt`, 규정 명세 `specs/Standard/Text.antt` 의 `said_text`). `standardize-text`:
    `syl_space text → exception text ≡ None → clean_text on text → standardize text on ≡ Some (said_text on text)`.
    `clean_text` 는 위 한 자리 정리의 예외 술어를 어절의 모든 자리로 넓힌 것(자음 앞 `differs`, 모음 앞 `inserts_n` 과
    es-hangul 의 자모 이름 종류 0, 어말 받침 'ㅎ' 아님). 한 자리 정리 세 개를 `process` 의 귀납으로 잇고, 띄어쓰기·예외 단어까지 넓혔다.
    모음 앞 자모 이름 조건이나 어말 'ㅎ' 조건을 빼거나, 명세의 어말 받침을 대표음이 아닌 원래 받침으로 바꾸면 빌드가 거부한다.
  - 형태소 표시 (`proofs/StandardMorpheme.antt`, 규정 명세 `specs/Standard/Morpheme.antt` 의 `pair_marked on m t l v`,
    표시 m: 0 기본, 1 용언 어간 + 어미, 2 'ㄴ' 첨가 경계, 3·4 사이시옷 원칙·허용). 아래 여섯은 한 자리 정리이고,
    `standardize-marked` 가 글 전체로 넓힌다.
    `stem-standard`: `eqb l 11 ≡ false → stem_differs hard t l t2 ≡ false → step hard kind … = pair_marked hard 1 t l v`
    (제24·25항. `stem_differs` 는 `differs` 에서 D24 를 빼고 D11 'ㄺ'+'ㄱ', D25ㅂ, D24겹을 넣은 것).
    `compound-standard` / `compound-quiet`: `inserts_n t v t2 ≡ true` 이고 `n_ok cv t` 이면 표시 2(제29항), `n_quiet cv t` 이면 표시 0 과 같다.
    `sai-allowed` / `sai-nasal` / `sai-table`: 제30항 1 은 허용 발음(표시 4), 2 는 원칙·허용 모두, 3 은 예외 낱말 다섯에서만 같다.
    명세가 규정의 예 70개를 그대로 내는 것도 계산(`ex-1` … `ex-70`)으로 확인한다. 표시가 없으면 글 전체 명세의 `said_phrase` 와 같다(`said-marked-plain`).
    D11 조건을 빼거나 `n_ok`·`n_quiet` 에 받침 하나를 더하거나 명세의 사이시옷·어미 첫소리·제29항 모음을 바꾸면 빌드가 거부한다.
  - 형태소 표시, 글 전체 (`proofs/StandardMorphemeText.antt`, 규정 명세 `specs/Standard/Morpheme.antt` 의 `said_marked_text`). `standardize-marked`:
    `syl_space text → exception text ≡ None → mclean_text on text → standardize text on ≡ Some (said_marked_text on (es_marks_text text) text)`.
    `said_marked_text on mss text` 는 띄어쓰기로 나눈 어절마다 경계 표시 목록 하나를 받는 규정 명세다. `es_marks_text` 는 es-hangul 이
    가정하는 표시를 밝힌 것이다: 자음 앞 경계는 1, 모음 앞 경계는 `inserts_n ∧ n_ok` 이면 2, 그 밖은 0.
    `mclean_text` 는 한 자리 정리의 예외 술어를 어절의 모든 자리로 넓힌 것(자음 앞 `stem_differs`, 모음 앞 자모 이름 종류 0 이고
    `nl_hard` 갈래가 아님, 어말 받침 'ㅎ' 아님). 실제 낱말의 표시가 `es_marks_text` 와 같으면 es-hangul 은 규정대로 읽는다.
    `es_mark` 의 `n_ok` 갈래 표시를 0 으로, 자음 앞 표시를 0 으로 바꾸거나, 조건에서 `nl_hard` 를 허용하거나 어말 'ㅎ' 조건을 빼면 빌드가 거부한다.
  - 사이시옷, 글 전체 (`proofs/StandardSai.antt`). `standardize-sai`: 같은 조건에서, 쓰는 사람이 어절마다 고른 받침 'ㅅ' 경계(`sels`)
    가운데 제30항 1·2 자리에 사이시옷 표시(1 은 허용 발음 표시 4, 2 는 표시 3)를 붙이고 나머지는 `es_marks_text` 그대로 둔 표시
    `sai_marks_text sels text` 로, `standardize text on ≡ Some (said_marked_text on (sai_marks_text sels text) text)`.
    제30항 1 의 원칙 발음(표시 3)과는 다르고(`sai-text-witness`: 냇가 [낻까] ≠ [내까]), 제30항 3 은 이 정리의 자리가 아니다.
    1 자리 표시를 3 으로 바꾸거나 고를 수 있는 자리에 'ㅅ' + 'ㅇ' 을 넣으면 빌드가 거부한다.
  - 'ㄴ' 첨가 셋째 갈래 (`proofs/StandardNlHard.antt`). `nl_hard-no-mark`: `inserts_n` 이면서 `n_ok`·`n_quiet` 가 아닌 자리에서
    es-hangul 의 (받침, 첫소리) 는 표시 0~4 어느 것의 규정 결과와도 같지 않다(`same_out … ≡ false`, 값으로는 `nl_hard-differs`).
    경음화 2 × 받침 28 × 뒤 모음 21 × 앞 모음 21 × 뒤 받침 28 을 계산했다. `nl_hard` 에서 `n_ok`·`n_quiet` 조건을 빼면 빌드가 거부한다.
- **CLI 한 줄 (`cli/src/line.rt`, 명세 `cli/specs/Line.antt`)**: `text_line cps ≡ spec_text_line cps`, `number_line n cps ≡ spec_number_line n cps`.
  입력 한 줄의 코드포인트(숫자 모드는 10진 해석 결과 `Option u64` 도)에서 출력 한 줄의 코드포인트 열까지가 명세의 탭 이음(43필드·9필드,
  `<None>`·`<->` 표기 포함)과 같다. 명세에서 `dash_text` 를 바꾸거나 앞 두 필드 순서를 바꾸면 빌드가 거부한다.
- **CLI 입력 전체 → 출력 전체 (`cli/src/run.rt`, 명세 `cli/specs/Run.antt`)**: `run number input ≡ run_out number input`.
  표준 입력의 바이트 전체에서 표준 출력의 바이트 전체까지다(입출력 호출은 다음 항목).
  - 줄 나누기 `split_lines`: Rust `BufRead::lines` 와 같게 LF 로 나누고, LF 로 끝난 줄은 끝의 CR 하나를 뗀다.
    줄바꿈 없는 마지막 조각은 비어 있지 않을 때만 한 줄이다. 파이썬으로 `a`·CR·LF 의 길이 8 이하 모든 열 9,841개를
    Rust 규칙과 대조했다.
  - 줄마다 UTF-8 을 코드포인트로 푼다: core 명세 `characters_of`. 한 줄이라도 UTF-8 이 아니면 `None` 이다.
  - 숫자 모드의 수는 `dec_u64` 다. 앞의 '+' 하나를 받고, 숫자만 있고, 2^64−1 이하여야 한다. `parse-dec` 가
    core 의 `str::parse::<u64>` 계약(`ParsesNatural`)을 만족하는 결과가 언제나 `dec_u64` 와 같음을 보인다.
  - 한 줄은 위 Line 명세의 한 줄이다. 그 코드포인트를 `enc_cp` 로 적는다: 스칼라 값이면 core 명세 `encode`,
    아니면 U+FFFD(EF BF BD). 그 뒤에 LF 를 붙인다.

  U+FFFD 갈래는 명세 안에 있다. 그래서 그 갈래가 실제로 쓰이든 아니든 정리는 정확하다. 그리고 쓰이지 않는다는 것도
  증명했다(`cli/proofs/Scalars.antt`):
  - `line-scalars : is_utf8 l ≡ true → AreScalars (out_cps m l)`: UTF-8 줄 하나의 출력 코드포인트는 두 모드 모두 스칼라 값이다.
  - `no-replacement : is_utf8 l ≡ true → enc_cps (out_cps m l) ≡ encode_all (out_cps m l)`,
    `render-plain : is_utf8 l ≡ true → render_line m l ≡ encode_all (out_cps m l) ++ [ 10 ]`: 출력 한 줄은 코드포인트를
    그대로 UTF-8 로 적은 것이다. 그래서 0 으로 끝난 실행의 표준 출력은 언제나 올바른 UTF-8 이다.
  - 방법: 필드를 만드는 명세 함수마다 "스칼라를 넣으면 스칼라만 나온다"를 보였다. 글자 하나를 받는 함수(`parts`·
    `choseong_of`·`jungseong_of`·`jongseong_of`·`shorten`)는 0..65535 를 모두 계산해 확인하고 65536 이상은 그대로 두거나
    버린다는 것으로, 조합의 `pair_step` 은 (음절 11,172개 + 자모 51개) × 자모 51개를 모두 계산해, 발음의 `combine` 은
    표에서 찾은 번호의 범위로, 표는 원소를 모두 계산해 확인했다. 숫자 모드의 수는 `dec_u64` 가 2^64−1 이하만 내므로
    맨 앞 묶음도 작다.
  - 빌드가 거부한 변형 셋: 글자 하나 확인에서 "입력이 스칼라" 조건을 뺀 것(서로게이트 입력은 그대로 나온다), 숫자 범위를
    10^23 대로 넓힌 것, 초성 번호 범위를 19 에서 20 으로 넓힌 것.

  빌드가 거부한 변형 넷:
  - 코드의 CR 바이트 13 을 12 로 바꾼 것;
  - 줄 끝 LF 를 빼먹은 것;
  - U+FFFD 의 마지막 바이트를 바꾼 것;
  - 명세에서 '+' 를 받지 않게 한 것. 반례 `"+0"` 이 나왔다.

- **CLI 실행 파일의 시스템 호출 기록 (`cli/src/main.rt`, 명세 `cli/specs/Io.antt`)**: `main` 의 계약은
  `always io { Own Stdio io.log }`, `ensures io { (result ≡ 0 → Done m (all_calls io.log)) × (result ≡ 1 → Failed m (all_calls io.log)) }`
  이다(`m = number_mode this-call.inputs.arguments`).
  - `Stdio calls`: 모든 호출이 fd 0 읽기 또는 fd 1 쓰기다(`Transfers 0 1`). 종료 코드와 상관없이 언제나 성립한다.
  - `Done m calls`: 바이트 열 `input`·`out` 이 있어서, fd 0 에서 받은 바이트 전체가 `input`, fd 1 에 쓴 바이트 전체가 `out`
    이고 `run_out m input ≡ Some out` 이다. 그리고 `SawEnd calls`: 0 을 돌려준 fd 0 `read` 가 기록에 있고,
    fd 0 에서 받은 바이트는 모두 그 `read` 까지에서 왔다(입력의 끝까지 읽었다).
  - 모드 `number_mode args`: 프로그램 경로 다음 첫 인자가 바이트로 정확히 `number` 이면 `true`, 없거나 다르면 `false`.
  - 즉 0 으로 끝났으면 표준 출력 바이트 전체가 "표준 입력 바이트 전체에 대한 명세 출력"(`run_out`, 각 줄의 Line 명세를
    UTF-8 로 적은 것)이다.
  - `Failed m calls`: 1 로 끝났으면 셋 중 하나다.
    1. 표준 입력 `read` 가 오류(음수 결과)를 돌려주었고 그것이 마지막 호출이다. fd 1 에는 아무것도 쓰지 않았다.
    2. 입력을 끝까지 읽었고(`SawEnd`) `run_out m input ≡ None`(UTF-8 이 아닌 줄)이다. fd 1 에는 아무것도 쓰지 않았다.
    3. 입력을 끝까지 읽었고 `run_out m input ≡ Some out` 이며, fd 1 에 쓴 바이트 `sent` 는 `sent ++ rest ≡ out`,
       `0 < length rest` 인 앞부분이다. 마지막 호출은 한 바이트도 쓰지 못한 fd 1 `write` 다(오류 또는 0).
  - 0 과 1 말고는 돌려주지 않는다는 것은 코드를 보면 바로 알지만 계약에 따로 적지는 않았다.

  `Failed` 에서 빌드가 거부한 변형 여섯: 남은 길이 `0 <` 를 `1 <` 로; 실패한 read 결과 `negsuc` 를 `pos` 로;
  멈춘 write 의 바이트 수 0 을 1 로; 1번 경우에 쓴 바이트를 `[ 0 ]` 으로; 2번 경우의 `None` 을 `Some []` 로;
  3번 경우의 앞부분 `sent ++ rest ≡ out` 을 `sent ≡ out` 으로. 이 계약을 더해도 컴파일된 바이너리는 바이트까지 같다.

  빌드가 거부한 변형 셋:
  - 출력 대신 입력을 쓴 것(`write_all(1, &input)`);
  - 0 이 아니라 4096 보다 짧은 `read` 에서 멈춘 것(짧은 읽기에 입력을 잘라 먹는 버그);
  - `number` 비교의 마지막 바이트를 바꾼 것.

  **남는 신뢰**는 다음과 같다.
  - Rattle 의 Linux 입출력 모형과 std 계약: `io::read`·`io::write_all`·`env::args`/`next_bytes` 의 계약,
    `this-call.inputs.arguments` 가 실제 argv 라는 것.
  - core 라이브러리 함수의 계약(`from_utf8`·`first_char`·`char::from_u32`·`encode_utf8`·`str::parse`).
  - Rattle 백엔드.

  예전 바이너리와 다른 점은 하나다. UTF-8 이 아닌 줄이 있으면 예전 바이너리는 앞 줄들을 쓰고 panic 했고(종료 코드 132),
  지금은 아무것도 쓰지 않고 1 로 끝난다. 그 밖에는 바이트까지 같다: 실제 대조 입력 30,000줄과 42,001줄,
  가장자리 입력 24개(빈 입력, 줄바꿈 없는 끝, CRLF, 홀로 있는 CR, BOM, NUL, 4바이트 글자, `+5`, `007`, 2^64, 빈 줄 등).
- **일부러 하지 않음**: 금액 읽기의 소수부와 80자리까지의 긴 정수부(위 정리는 정수 10^20 미만만). `amount_to_hangul` 은
  es-hangul 에서 deprecated(`number_to_hangul` 사용 권장)라 더 넓히지 않는다. 이미 증명한 정리는 그대로 둔다.
- **발음 모듈의 보장은 약하다**: 명세가 es-hangul 규칙 파이프라인을 그대로 옮긴 것이라, "명세대로 동작"이
  곧 "표준 발음법대로"를 뜻하지 않는다. 규정과 같다고 증명된 범위와 다른 곳은 `STANDARDS.md`.

### 실제 바이너리 대조 (`scripts/e2e.mjs`, 컴파일된 `//cli:hangul_cli` vs es-hangul, 불일치 0)

x86-64 Linux 에서 빌드한 Rattle 바이너리를 직접 돌렸다. 텍스트 30,000줄 × 43필드(disassemble·getChoseong·hasBatchim 3종·
assemble·removeLastCharacter·getJungseong·getJongseong·keyboard 3종·발음 2종·romanize·josa/pick 14종),
숫자 42,001줄 × 9필드(numberToHangul·Mixed 각 2종·seosusa·days·susa 2종·amountToHangul) 전부 일치.
입력이 2^53 이상이면 es-hangul 이 부동소수점으로 틀리므로(…2,444 → …2,450) 대조 입력은 그 아래로 제한했다.

### 로직 대조 (`scripts/check_all.sh`, 파이썬 미러 vs es-hangul 실물, 전부 불일치 0)

| 대상 | 표본 |
|---|---|
| disassemble·getChoseong·hasBatchim | BMP 74,675자 전수 |
| assemble·josa 등 core | 음절×자모 전 쌍, 자모 전 쌍, 무작위 20만 줄 등 약 77만 + josa 15.7만 + 명세 문장 직역 대조 108만 |
| keyboard | BMP 63,488자 + 무작위 20만 줄 |
| number | 0..1,000,000 전수 + 무작위 u64 25만, 금액 문자열 25만 |
| pronunciation | 단일 음절 전수, 받침 음절×초중성 430만, 무작위 40만 (×3 출력) |

### es-hangul 과 일부러 다른 곳

- 예외(throw) 대신 `None`: assemble 빈 입력·`ㅘㄱ` 류, combineCharacter 불가 조합, 발음 변환 불가 입력, 금액 80자리 초과.
- `combineCharacter('ㄱ','ㅘ')` 가 U+ABE4 를 내는 원본 버그(이중모음 낱자를 중성으로 받을 때) → 올바른 음절. 원본에 수정 PR #407 이 열려 있다.
- BMP 밖 글자의 removeLastCharacter: 원본은 UTF-16 반쪽만 지움 → 글자 하나를 지움.
- 2^53 넘는 수: 원본은 부동소수점으로 반올림 → 정확한 u64 로 읽음.
- 발음의 예외 단어 표: 원본은 `"constructor"` 같은 입력에서 객체 프로토타입을 건드림 → 평범한 글자.

### 원본 동작을 그대로 옮긴 특이점

- getChoseong 의 NFD 정규화: U+2000·U+2001 → U+2002·U+2003.
- amountToHangul(1000) = "일천" 이지만 numberToHangul(1000) = "천".
- amountToHangul 의 단위 빠짐: 맨 앞이 아닌 묶음이 1000·1100·1010·10 꼴(끝자리 0, 나머지 0 또는 1)이면 그 묶음의 만·억·조를 빠뜨린다.
  110000000 → "일억천"(numberToHangul 은 "일억천만"), 10000001101010 과 10011010100000 → 둘 다 "일십조백십천십".
  원본에 알릴 거리다. 정리 `amount-number` 의 조건 `drops` 가 정확히 이 경우다.
- 발음 규칙 16항(자모 이름)이 음절 번호를 글자 위치(UTF-16)로 써서 음절 쌍을 찾는다. 앞에 한글이 아닌 글자가 있으면 비교 위치가
  어긋난다: `"디귿"각이` 는 es-hangul 이 `Invalid hangul Characters: undefined…` 를 던지고(이 구현은 `None`), `(디귿이)` 는
  `(디그지)` 가 된다(본래 [디그시]). 이 구현도 같은 위치 계산을 그대로 옮겼다(`combined_kind`, 미러로 두 예 확인).
- ㅟ 가 ㄴ/ㄹ 첨가 모음 목록에서 맞지 않음.
- (정정) 예전에 적었던 "romanize 가 `"undefined"` 글자를 낸다" 는 확인되지 않았다. 두 음절 입력 약 600만 개와 무작위 30만 줄에서
  한 번도 나오지 않았다. 실제로 가까운 문제는 위 16항 위치 어긋남이다.

### 정리 후보 (문장만, es-hangul 실물로 반례 0 확인)

- ~~`decompose (compose a b c) = (a, b, c)`, compose 단사.~~ 증명됨 (위).
- ~~완성형 음절 문자열 s: `assemble (disassemble s) = s` (1,783만 쌍).~~ 증명됨 (위).
- ~~완성형 음절 문자열 s: `qwerty_to_hangul (hangul_to_qwerty s) = s` (201만).~~ 증명됨 (위).
- ~~number_to_hangul 단사 (115만).~~ 증명됨 (위, n < 10^20).

## Open question

- 왕복 정리의 정확한 성립 조건: 완성형 음절 + 공백·비한글 문자까지 넓혀도 성립하는가? 낱자 포함 시 어떤 조건이면 성립하는가?
- Rattle에 `char` 타입과 UTF-8 슬라이스 경계 계약이 어디까지 있는가 (`&a[i..j]`는 문자 경계 조건만 있음).
- 겹받침 뒤 모음 연음(`닭` + `ㅣ` → `달기`)을 명세에 넣을지, es-hangul 호환 테스트로만 둘지.
- ~~AnTT 단계 한계: 11,172개 전수 정리를 계산으로 증명할 때 step limit에 걸리는가.~~ 걸리지 않는다: `of_all_below 11172 … refl` 이 한 선언 안에서 통과했다 (2026-12-19).
