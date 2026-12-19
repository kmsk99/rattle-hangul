# rattle-hangul &middot; [![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Proved with Rattle](https://img.shields.io/badge/proved%20with-Rattle-8a2be2.svg)](https://github.com/anthropics/rattle) [![es-hangul 2.4.0](https://img.shields.io/badge/es--hangul-2.4.0-3182f6.svg)](https://github.com/toss/es-hangul)

한국어 | [English](README-en_us.md)

`rattle-hangul`은 [es-hangul](https://github.com/toss/es-hangul)을 [Rattle](https://github.com/anthropics/rattle)로 옮긴 한글 라이브러리입니다.
초성 검색, 조사 붙이기, 자모 분해·조합, 두벌식 자판 변환, 숫자 읽기, 표준 발음과 로마자 표기까지 es-hangul의 공개 함수를 모두 담았습니다.

다른 점은 **모든 함수에 증명이 붙어 있다**는 것입니다. 각 함수는 수학적 명세와 똑같이 동작하고, 패닉이나 오버플로 없이 반드시 끝납니다. 컴파일러가 이 증명을 검사하지 못하면 빌드가 실패합니다.

> Rattle은 Anthropic이 공개한 연구 프리뷰이고 보안 감사를 받지 않았습니다. 이 라이브러리도 실험 단계입니다.

## es-hangul에서 찾은 것

국립국어원 표준 발음법을 두 번째 명세로 옮겨 es-hangul과 같은지 증명하다가, 증명이 통과하지 않는 자리에서 규정과 다르게 읽는 낱말을 찾았습니다.

| 낱말 | es-hangul | 규정 |
|---|---|---|
| 책값 | [책갑] | [책깝] (제23항) |
| 닭라면 | [닥라면] | [당나면] (제19항 붙임) |
| 값하다 | [갑하다] | [가파다] (제12항 붙임 1) |
| 히읗보다 | [히으보다] | [히읃뽀다] (제12항 해설) |

원인과 수정은 es-hangul에 이슈 [#417](https://github.com/toss/es-hangul/issues/417)와 PR [#418](https://github.com/toss/es-hangul/pull/418)로 올렸습니다. 전체 차이 목록과 조항은 [STANDARDS.md](STANDARDS.md)에 있습니다.

## 사용 예시

문자열 초성화, 조사 붙이기 같은 한글 작업을 간단히 할 수 있습니다. 함수는 모두 유니코드 코드포인트(`u32`) 슬라이스를 받습니다.

```rust
use hangul::combine::{josa, JOSA_EUL_REUL, JOSA_I_GA};
use hangul::{get_choseong, keyboard, pronunciation};
// cps: 문자열을 코드포인트 Vec<u32>로 바꾸는 도우미 (examples/usage에 정의)

// 초성 검색
let search_word = cps("라면");
let user_input = cps("ㄹㅁ");
get_choseong(&search_word);                   // ㄹㅁ
get_choseong(&search_word) == user_input;     // true

// 조사 붙이기
josa(&cps("사과"), JOSA_EUL_REUL);             // 사과를
josa(&cps("바나나"), JOSA_I_GA);               // 바나나가

// 한/영 전환을 잊고 친 글자 되살리기
keyboard::qwerty_to_hangul(&cps("dkssudgktpdy"));          // Some(안녕하세요)

// 표준 발음과 로마자 표기
pronunciation::standardize_pronunciation(&cps("굳이"), true); // Some(구지)
pronunciation::romanize(&cps("닭이"));                       // Some(dalgi)
```

전체 코드는 [`examples/usage`](examples/usage/src/main.rt)에 있고, 주석의 결과는 그 프로그램을 실제로 실행한 출력입니다.

## 무엇이 증명되나

`get_choseong`의 계약은 한 줄입니다.

```rust
pub fn get_choseong(text: &[u32]) -> Vec<u32>
    ensures { result ≡ spec_choseongs text.now }
```

`spec_choseongs`는 [`hangul/specs/Syllable.antt`](hangul/specs/Syllable.antt)에 있는 수학적 정의입니다. 유니코드 한글 음절 공식(`U+AC00 + (초성×21 + 중성)×28 + 종성`)을 그대로 적었습니다.

```
choseong_of c =
  cond (is_syllable c) [ get_or cho_table (cho_index c) 0 ]
    (cond (leb 4352 c && leb c 4370) [ get_or cho_table (c - 4352) 0 ]
      ...
```

`bazel build //hangul:hangul`이 통과하면 다음이 성립합니다.

- **명세 일치**: 모든 함수의 결과가 `hangul/specs/`의 정의와 같습니다.
- **안전과 종료**: 패닉, 정수 오버플로, 배열 범위 밖 접근이 없고, 모든 호출이 끝납니다(`#![total]`).
- **빈틈 없음**: 공리, `proved = False`, 미증명 표시, `unsafe`를 쓰지 않았습니다.

명세끼리의 정리도 같은 빌드에서 검사합니다([`Roundtrip.antt`](hangul/proofs/Roundtrip.antt), [`NumberRead.antt`](hangul/proofs/NumberRead.antt)).

- **분해·조합 왕복**: 완성형 음절만으로 된 비어 있지 않은 글 `s`는 `assemble(disassemble(s)) = Some(s)`입니다. 빈 글은 es-hangul처럼 `None`입니다.
- **두벌식 왕복**: 완성형 음절만으로 된 모든 글 `s`(빈 글 포함)는 `qwerty_to_hangul(hangul_to_qwerty(s)) = Some(s)`입니다. 두벌식으로 친 한글은 원래 글로 돌아옵니다.
- **숫자 읽기의 단사성**: 띄어쓰기 여부를 정하면, 10^20 미만(`u64` 전체 포함)의 서로 다른 수는 `number_to_hangul`이 서로 다른 글로 읽습니다. 읽은 글을 다시 수로 되돌리는 함수를 만들어 증명했습니다. 아라비아 숫자를 섞어 읽는 `number_to_hangul_mixed`(1,234만 5,678 꼴)도 같은 방법으로 단사임을 증명했습니다([`NumberMixed.antt`](hangul/proofs/NumberMixed.antt)).
- **음절 번호**: 범위 안의 초성·중성·종성 번호로 `compose`한 음절은 `decompose`하면 같은 번호로 돌아오고, 따라서 `compose`는 단사입니다.

<details>
<summary>금액 읽기와 대조용 CLI 정리</summary>

- **금액 읽기** (`amount_to_hangul`은 es-hangul에서 deprecated입니다. `number_to_hangul` 사용을 권장합니다): 10^20 미만의 양의 정수에서 `amount_to_hangul`은 `number_to_hangul`에 맨 앞 '일'(1000 → 일천)만 붙인 것과 같습니다. 단, es-hangul의 amountToHangul에는 맨 앞이 아닌 묶음이 1000·1100·1010·10 꼴이면 만·억·조를 빠뜨리는 버그가 있고(110000000 → 일억천), 이 구현도 그대로 옮겼습니다. 정리는 이 경우를 조건으로 빼고, 그 밖에서는 금액 읽기가 단사임도 보였습니다. 버그 때문에 전체로는 단사가 아니라는 것도 예로 증명했습니다(10000001101010과 10011010100000이 둘 다 일십조백십천십, [`NumberAmount.antt`](hangul/proofs/NumberAmount.antt)).
- **대조용 CLI**: 실행 파일 `main`의 시스템 호출 기록에 대한 정리입니다. 언제나 표준 입력 읽기와 표준 출력 쓰기만 합니다. 0으로 끝났으면 표준 입력을 끝(0을 돌려준 read)까지 읽었고, 표준 출력에 쓴 바이트 전체가 읽은 바이트 전체에 대한 명세 출력(줄마다 명세 결과를 UTF-8로 적은 것)입니다. 모드는 첫 인자가 정확히 `number`인지로 정합니다. UTF-8 줄에 대한 출력 코드포인트는 모두 유니코드 스칼라 값이어서, 잘못된 값을 U+FFFD로 바꾸는 갈래는 쓰이지 않고 출력은 늘 올바른 UTF-8입니다([`cli/proofs/Scalars.antt`](cli/proofs/Scalars.antt)). 1로 끝났으면 셋 중 하나입니다. 표준 입력 read가 오류였고 아무것도 쓰지 않았거나, 입력을 끝까지 읽었지만 UTF-8이 아닌 줄이 있어 아무것도 쓰지 않았거나, 명세 출력을 쓰다가 한 바이트도 쓰지 못한 write에서 멈춰 명세 출력의 앞부분만 썼습니다. Rattle의 Linux 입출력 모형과 std·core 계약은 믿고 씁니다([`cli/specs/Io.antt`](cli/specs/Io.antt)).

</details>

국립국어원 어문 규정도 조항 번호 그대로 두 번째 명세로 옮겼습니다([`specs/Standard/`](hangul/specs/Standard/)). es-hangul 동작과 규정이 어디서 같고 어디서 다른지를 정리로 보였고, 다른 곳은 조항과 예를 [STANDARDS.md](STANDARDS.md)에 적었습니다.

- **로마자 표기법**: 한글 낱자(ㄱ~ㅣ)가 없는 모든 글에서 `romanize`의 결과는 국어의 로마자 표기법 제2장을 그대로 옮긴 명세로 es-hangul의 발음을 적은 것과 같습니다. es-hangul이 내는 발음은 늘 표준 발음의 꼴(받침은 제8항의 7개, 모음 앞에 받침 ㄱ·ㄷ·ㅂ·ㄹ이 남지 않음)이라는 것도 함께 증명했습니다.
- **받침의 발음 (표준 발음법 제8~16항)**: 어절 끝 받침은 대표음과 같습니다(제9~11항). 다만 받침 'ㅎ'은 다릅니다. 모음으로 시작된 조사·어미 앞에서 받침이 옮겨 가는 방식도 규정과 같습니다(제12항 4, 제13·14·16항). 다만 'ㄴ' 첨가 추정이 걸리는 자리는 다릅니다. 이 추정은 금요일을 [금묘일]로 읽게 만드는데, 규정은 [그묘일]입니다.
- **음의 동화와 된소리 (표준 발음법 제17~23항)**: 구개음화(제17항), 비음화(제18·19항), 유음화(제20항), 'ㅎ' 축약(제12항), 받침 ㄱ·ㄷ·ㅂ 뒤 된소리(제23항)가 일곱 가지 차이를 빼면 규정과 같습니다. 차이는 정리의 조건에 드러나 있습니다. 예를 들어 es-hangul은 책값을 [책갑], 감기를 [감끼], 넓네를 [넘네]로 읽는데, 규정은 [책깝], [감기], [널레]입니다.
- **글 전체**: 받침의 발음과 음의 동화 정리는 이웃한 두 음절 한 자리에 대한 것입니다. 이것을 글 전체로 넓혀, 음절과 띄어쓰기로 된 글에서 모든 자리가 차이 목록 밖이면 `standardize_pronunciation`의 결과가 규정 명세로 계산한 발음과 같다는 것도 증명했습니다.
- **형태소를 알아야 하는 조항 (제11항 다만, 제24·25·29·30항)**: 경계마다 "용언 어간 + 어미", "사이시옷" 같은 형태소 표시를 받는 명세를 따로 두고, es-hangul이 경계마다 무엇을 가정하는지 글 전체에서 정리로 밝혔습니다. 실제 낱말의 경계가 그 가정과 같으면 es-hangul은 규정대로 읽고, 다르면 [STANDARDS.md](STANDARDS.md)의 차이 목록에 듭니다.

<details>
<summary>형태소 조항 정리 자세히</summary>

경계마다 "용언 어간 + 어미", "'ㄴ'이 덧나는 합성어 경계", "사이시옷" 같은 표시를 받는 명세를 따로 두었습니다. es-hangul의 된소리 처리는 모든 경계를 어간 + 어미로 볼 때의 제24·25항과 같습니다(신고[신꼬]는 맞고, 감기[감끼]는 이 가정이 틀린 경우). 'ㄴ' 첨가는 앞 모음과 받침에 따라 제29항과 같은 자리(막일[망닐])와 다른 자리(꽃잎[꼬칩])가 갈리고, 셋째 갈래(금요일[금묘일], 집일[집빌])는 형태소 표시를 어떻게 붙여도 규정과 같아지지 않는다는 것도 증명했습니다. 사이시옷은 허용 발음 [낻까]와 같고 원칙 [내까]와는 다릅니다. 이 가운데 된소리와 'ㄴ' 첨가 정리는 글 전체로 넓혔습니다. 음절과 띄어쓰기로 된 글에서, es-hangul의 발음은 경계마다 es-hangul이 가정하는 표시(자음 앞은 어간 + 어미, 'ㄴ'을 덧내는 자리는 합성어 경계, 그 밖은 형식 형태소 앞)를 붙인 규정 명세와 같습니다. 그래서 실제 낱말의 경계가 그 가정과 같으면 es-hangul은 규정대로 읽고, 다르면 그 차이가 [STANDARDS.md](STANDARDS.md)의 차이 목록입니다. 사이시옷도 글 전체로 넓혔습니다. 어느 경계의 받침 'ㅅ'을 사이시옷으로 고르든, es-hangul의 발음은 제30항 1의 허용 발음(냇가[낻까])과 제30항 2(콧날[콘날])를 붙인 규정 명세와 같습니다. 제30항 3(깻잎[깬닙])은 es-hangul이 예외로 적어 둔 낱말 다섯에서만 같습니다.

</details>

아직 증명하지 않은 것도 있습니다.

- 금액 읽기의 소수부와 10^20 이상 정수부. `amount_to_hangul`은 es-hangul에서 deprecated라 일부러 더 넓히지 않습니다.
- 낱자가 섞인 글의 왕복. `ㅗㅏ`는 `ㅘ`로 합쳐지므로 성립하지 않습니다.
- 발음 모듈의 명세는 es-hangul의 규칙 처리 순서를 옮긴 것입니다. 그래서 "명세대로 동작한다"가 곧 "표준 발음법대로 발음한다"를 뜻하지는 않습니다. 규정과 같다고 증명된 범위와 다른 곳은 [STANDARDS.md](STANDARDS.md)에 있습니다.

자세한 범위는 [SPEC.md](SPEC.md)에 있습니다.

## 함수

| 모듈 | 함수 | es-hangul |
|---|---|---|
| `hangul` | `disassemble` `get_choseong` `has_batchim` `compose` `decompose` `is_syllable` | `disassemble` `getChoseong` `hasBatchim` |
| `hangul::combine` | `assemble` `combine_character` `combine_vowels` `can_be_choseong` `can_be_jungseong` `can_be_jongseong` `get_jungseong` `get_jongseong` `remove_last_character` `josa` `josa_pick` | `assemble` `combineCharacter` `combineVowels` `canBe*` `getJungseong` `getJongseong` `removeLastCharacter` `josa` `josa.pick` |
| `hangul::keyboard` | `hangul_to_qwerty` `qwerty_to_alphabet` `qwerty_to_hangul` | `convertHangulToQwerty` `convertQwertyToAlphabet` `convertQwertyToHangul` |
| `hangul::number` | `number_to_hangul` `number_to_hangul_mixed` `amount_to_hangul`(es-hangul에서 deprecated — `number_to_hangul` 사용 권장) `days` `susa` `seosusa` | 같은 이름 |
| `hangul::pronunciation` | `standardize_pronunciation` `romanize` | 같은 이름 |

es-hangul이 예외를 던지는 입력에는 `None`을 돌려줍니다. 조사는 `JOSA_I_GA`(이/가)부터 `JOSA_IRA_RA`(이라/라)까지 14가지 상수로 고릅니다.

## es-hangul과 같은가

컴파일된 바이너리와 es-hangul 2.4.0을 직접 대조했습니다.

| 대조 | 규모 | 불일치 |
|---|---|---|
| 실제 바이너리 [`scripts/e2e.mjs`](scripts/e2e.mjs) | 텍스트 30,000줄 × 43항목, 숫자 42,001줄 × 9항목 | 0 |
| 같은 로직의 파이썬 사본 [`scripts/check_all.sh`](scripts/check_all.sh) | BMP 전체 글자, 음절 × 자모 모든 쌍, 숫자 0~1,000,000 전수, 발음 430만 쌍 등 | 0 |

일부러 다르게 동작하는 곳이 몇 군데 있습니다.

- `combineCharacter('ㄱ', 'ㅘ')`처럼 이중모음 낱자를 받으면 원본은 엉뚱한 글자(U+ABE4)를 냅니다. 여기서는 `과`를 냅니다. 원본에도 수정 PR([#407](https://github.com/toss/es-hangul/pull/407))이 열려 있습니다.
- 2^53을 넘는 수는 원본이 부동소수점 때문에 반올림해서 틀리게 읽습니다. 여기서는 `u64` 값을 정확히 읽습니다.
- 이모지처럼 BMP 밖에 있는 글자를 지울 때 원본은 UTF-16 반쪽만 지웁니다. 여기서는 글자 하나를 통째로 지웁니다.

원본의 특이한 동작을 그대로 옮긴 곳도 [SPEC.md](SPEC.md)에 정리했습니다.

## 빌드

x86-64 Linux(AVX2)와 메모리 16 GiB 이상이 필요합니다. Rattle 컴파일러는 미리 빌드된 바이너리가 없어서 한 번은 직접 부트스트랩해야 합니다. 12코어, 32 GiB 기준으로 4~6시간 걸립니다.

```sh
git clone https://github.com/anthropics/rattle.git
cd rattle && git checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
cd rattle && (cd ../antt && rustup target add x86_64-unknown-linux-musl) && ./bootstrap.sh
cd ../..

git clone https://github.com/kmsk99/rattle-hangul.git    # rattle 과 같은 폴더에 둔다
cd rattle-hangul
bazel build //hangul:hangul          # 증명 검사
bazel run //examples/usage           # 사용 예시 실행
```

## 문의

버그 제보와 질문은 [Issues](https://github.com/kmsk99/rattle-hangul/issues)로, 그 밖의 문의는 mason@masonkim.kr 로 보내 주세요.

## Thanks to

- [es-hangul](https://github.com/toss/es-hangul): 이 라이브러리의 동작, 표, 알고리즘은 모두 es-hangul을 따릅니다. 토스와 es-hangul 기여자분들께 감사드립니다.
- [Rattle](https://github.com/anthropics/rattle): 증명을 실행 파일까지 이어 주는 언어와 도구를 공개해 준 Anthropic에 감사드립니다.

## 라이선스

MIT © kmsk99. [LICENSE](LICENSE) 파일을 참고하세요.
es-hangul(MIT © Viva Republica, Inc)의 고지는 [NOTICE](NOTICE)에 있습니다.
