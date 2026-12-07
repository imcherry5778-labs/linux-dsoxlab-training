# 실습 — 명령어 구조 읽기와 해독

## 핵심 복습

[**Linux 명령어의 구조**](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/command-anatomy/) (영문)

모든 Linux 명령어는 동일한 패턴을 따릅니다: `command [options] [arguments]`. **명령어**는 실행할 프로그램이고, **옵션**은 동작 방식을 바꾸며, **인자**는 명령어가 작용하는 대상을 가리킵니다. 연계 가이드는 여기에서 한 가지 약속을 이끌어 냅니다. 이 구조를 이해하면 명령어를 일일이 외우지 않고도 앞으로 마주칠 **모든** 명령어를 읽을 수 있다는 것입니다. 이 실습에서는 구조만으로는 알 수 없는 두 가지를 덧붙입니다. 명령어가 입력을 보기 **전**에 셸이 명령줄을 먼저 변환한다는 사실, 그리고 시놉시스(사용법 요약) 줄은 문장이 아니라 일종의 표기법으로 읽어야 한다는 사실입니다.

도움말 문서 조회(`--help`, `man`, `apropos`, `type`)는 인접한 실습인 `l1-get-help`에서 다루므로 여기서는 반복하지 않습니다.

## 개념 및 실습 강의

아래 예제에서는 직접 만들고 실습이 끝나면 삭제할 작은 작업 환경인 `/tmp/cours-l1-anatomie`에서 실습합니다. 실제 챌린지에서는 다른 파일과 다른 명령어를 다룹니다. 목표는 정답을 베끼는 것이 아니라 명령줄을 분해해 읽는 법을 익히는 것입니다.

아래에 수록된 모든 출력 결과는 **Ubuntu 24.04.2 LTS**의 `GNU bash, version 5.2.21(1)-release` 및 `coreutils 9.4` 환경에서 `sudo`를 **단 한 번도 쓰지 않고** 수집한 것입니다. 모든 작업은 일반 계정이 쓸 수 있는 `/tmp` 아래에서 진행됩니다. 측정 머신의 로캘이 프랑스어로 설정되어 있어 날짜가 `juil. 22 18:43` 형식으로 표시됩니다. 여기서 설명하는 동작은 **bash** 기준입니다. 다른 셸(특히 zsh)은 일부 사례를 다르게 처리하며, 중요한 차이가 있을 때는 별도로 짚어 드립니다. 먼저 시연 환경을 구성하세요.

```bash
mkdir -p /tmp/cours-l1-anatomie/bilans
cd /tmp/cours-l1-anatomie
printf 'lundi\nmardi\nmercredi\njeudi\nvendredi\nsamedi\ndimanche\n' > journal-01.log
printf 'janvier\nfevrier\nmars\n' > journal-02.log
printf 'note interne\n' > rapport.md
touch bilans/.cache-vide
```

### 세 가지 구성 요소와 중요한 순서

`ls -l journal-01.log`를 실행하면 `-rw-rw-r-- 1 student student 52 juil. 22 18:43 journal-01.log`가 출력되며, 이 명령줄은 세 덩어리로 나뉩니다.

```text
  ls          -l          journal-01.log
  ──          ──          ──────────────
  │           │                 │
  │           │                 └─ 인자: 명령어가 작용하는 대상
  │           └─ 옵션: 동작 방식 지정(상세 형식)
  └─ 명령어: 실행할 프로그램
```

이 세 덩어리는 **공백**으로 구분되며, 공백을 기준으로 줄을 자르는 주체는 셸입니다. 따라서 명령어는 하나의 문장이 아니라 **단어 목록**을 전달받습니다. 이어지는 모든 동작이 바로 이 원리에서 비롯됩니다.

옵션끼리의 순서는 전혀 중요하지 않으며, 셸이 순서를 재배열하지도 않습니다. 명령어가 동작하기 전에 모든 옵션을 먼저 해석하기 때문입니다. 아래 세 줄은 모두 같은 출력을 내놓습니다.

```bash
ls -l -a bilans
ls -a -l bilans
ls -al bilans
```

```text
total 8
drwxrwxr-x 2 student student 4096 juil. 22 18:43 .
[...]
-rw-rw-r-- 1 student student    0 juil. 22 18:43 .cache-vide
```

반면 **인자**의 순서는 거의 항상 중요합니다. 각 위치마다 정해진 역할이 있기 때문입니다. `grep`은 첫 번째로 패턴을, 그다음으로 파일을 기대합니다. 순서를 뒤바꿔 `grep journal-01.log mardi`를 실행하면 `grep: mardi: No such file or directory`가 출력됩니다. 검색 패턴이 `journal-01.log`가 되고 `mardi`가 파일 이름으로 해석된 것입니다. 명령어는 의도를 추측하지 않고 주어진 단어를 순서대로 읽을 뿐입니다.

GNU 도구 특유의 사항도 하나 짚어 두겠습니다. `ls bilans -la`처럼 인자 뒤에 옵션을 놓아도 동작하지만, POSIX 표준에서는 `-la`를 파일 이름으로 간주합니다. `ls`를 POSIX 모드로 전환하면 바로 확인할 수 있습니다. `POSIXLY_CORRECT=1 ls bilans -la`는 `ls: cannot access '-la': No such file or directory`를 반환합니다. 따라서 연계 가이드의 정석 순서를 따르세요. 옵션을 먼저, 인자를 나중에 적는 것입니다.

### 짧은 옵션, 긴 옵션, 묶음 옵션, 값을 받는 옵션

짧은 옵션은 하이픈 하나와 **한 글자**(`-l`), 긴 옵션은 하이픈 두 개와 **한 단어**(`--all`)로 이루어집니다. 짧은 옵션은 하이픈 하나 뒤에 묶어 쓸 수 있습니다. 앞 절에서 확인했듯 `-la`는 `-l -a`와 완전히 같습니다. 긴 옵션은 묶어 쓸 수 없습니다.

어떤 옵션은 **값**을 함께 받습니다. 표기법은 네 가지가 있으며 모두 동일하게 동작합니다.

```bash
head -n 2 journal-01.log      # 짧은 옵션, 공백으로 값 구분
head -n2 journal-01.log       # 짧은 옵션, 값을 붙여 표기
head --lines=2 journal-01.log # 긴 옵션, 등호(=)로 값 연결
head --lines 2 journal-01.log # 긴 옵션, 공백으로 값 구분
```

```text
lundi
mardi
```

값을 받는 옵션은 뒤에 무엇이 오든 **바로 다음 단어를 값으로 소비**합니다. 값을 빠뜨리면 파일 이름이 그 자리를 대신하게 됩니다. 예를 들어 `head -n journal-01.log`를 실행하면 `head: invalid number of lines: ‘journal-01.log’` 오류가 발생합니다.

옵션을 묶어 쓸 때도 규칙은 같습니다. 값을 받는 옵션은 반드시 묶음의 **마지막**에 와야 하며, 그렇지 않으면 뒤에 이어지는 모든 문자가 값으로 흡수됩니다. 따라서 `head -vn2 journal-01.log`는 `==> journal-01.log <==` 헤더와 함께 처음 두 줄을 정상 출력하지만, 글자 순서만 바꾼 `head -n2v journal-01.log`는 `head: invalid number of lines: ‘2v’` 오류를 반환합니다.

> **만능인 옵션은 없습니다**. 연계 가이드에서도 강조하고 도움말 화면에서도 확인할 수 있듯, `-r`은 `grep`에서는 `--recursive`이지만 `sort`에서는 `--reverse`입니다. 마찬가지로 `head`가 이해하는 `--lines=2`를 `ls`에 넘기면 `ls: unrecognized option '--lines=2'` 오류가 납니다. 각 명령어가 자신의 옵션을 독자적으로 정의합니다.

### `--`: 옵션의 끝을 알리는 구분자

셸이 명령줄을 단어로 쪼개면, 명령어는 그중 하이픈으로 시작하는 단어를 옵션으로 판단합니다. 이 때문에 이름이 하이픈으로 시작하는 파일은 그대로 읽을 수 없게 됩니다. 직접 하나 만들어 확인해 보겠습니다.

```bash
printf 'contenu piege\n' > ./-journal.log
head -n1 -journal.log
```

```text
head: invalid option -- 'j'
Try 'head --help' for more information.
```

`head`는 파일을 찾지 않고 `-journal.log`를 `-j -o -u -r ...` 옵션 묶음으로 읽다가 첫 번째 알 수 없는 옵션에서 멈췄습니다. 해결책은 두 가지이며 둘 다 올바릅니다.

```bash
head -n1 -- -journal.log   # -- : 이 뒤의 모든 항목은 인자로 취급
head -n1 ./-journal.log    # 이름이 더 이상 하이픈으로 시작하지 않음
```

```text
contenu piege
contenu piege
```

가장 위험한 경우는 파일 이름이 `-f`일 때입니다. `rm`이 `-f` 옵션을 이미 알고 있기 때문입니다. 연계 가이드에서는 오류가 난다고 안내하지만, 실제 머신에서는 그보다 더 까다로운 일이 벌어집니다.

```bash
mkdir piege && cd piege
touch ./-f
rm -f
echo "code retour = $?"
ls
```

```text
code retour = 0
-f
```

아무 메시지도 없이 종료 코드 `0`을 반환했는데 파일은 **그대로 남아 있습니다**. `rm -f`가 "아무것도 묻지 말고 파일 0개를 삭제하라"는 뜻으로 해석되었기 때문입니다. 실행을 거부하는 명령어보다 조용히 실패하는 명령어가 훨씬 더 큰 비용을 치르게 합니다. `rm -- -f`를 실행하면 파일이 완전히 삭제되며(`ls -A`가 아무것도 출력하지 않음), 이어서 `cd ..`으로 원래 실습 디렉터리로 돌아오세요. 참고로 `rm`이 모르는 글자일 때는 안내 메시지가 꽤 친절합니다. `rm -x`를 실행하면 `rm: invalid option -- 'x'`에 이어 `Try 'rm ./-x' to remove the file '-x'.`라고 알려 줍니다.

### 명령어가 실행되기 전에 셸이 하는 일

`command [options] [arguments]` 구조만 봐서는 보이지 않는 핵심이 있습니다. 사용자가 입력한 명령줄은 명령어가 실제로 전달받는 줄이 **아닙니다**. 셸이 먼저 그 줄을 변환합니다. `echo`는 전달받은 단어를 그대로 출력할 뿐 아무것도 변경하지 않으므로, 이 과정을 안전하게 관찰하는 데 안성맞춤입니다.

```bash
echo *.log
echo "*.log"
echo '*.log'
```

```text
journal-01.log journal-02.log -journal.log
*.log
*.log
```

와일드카드 `*`는 명령어가 아니라 **셸**이 확장합니다. `echo`는 별표를 본 적이 없으며, 이미 확장된 세 개의 단어를 전달받았을 뿐입니다. 큰따옴표나 작은따옴표로 감싸면 별표는 더 이상 와일드카드로 동작하지 않고 문자 그대로 전달됩니다.

이로 인해 발생하는 직접적인 결과이자 실무에서 자주 걸리는 함정이 있습니다. 와일드카드 확장 결과로 하이픈으로 시작하는 인자가 만들어질 수 있다는 점입니다. 겉보기에 멀쩡한 `ls *.log` 명령어가 `ls: invalid option -- 'j'`를 출력하는 이유는, 별표가 집어 든 `-journal.log`가 옵션으로 해석되었기 때문입니다. `ls -l -- *.log`로 실행하면 세 파일이 정상적으로 나열됩니다. 명령어가 실제로 무엇을 전달받는지 확인하려면 `set -x`를 사용하세요. 변환된 **이후**의 명령줄을 앞에 `+`를 붙여 그대로 보여 줍니다.

```bash
set -x
head -n1 *.log
set +x
```

```text
+ head -n1 journal-01.log journal-02.log -journal.log
head: invalid option -- 'j'
```

패턴이 **단 하나의 파일과도** 일치하지 않으면 bash는 패턴을 확장하지 않고 문자 그대로 넘깁니다. 이 때문에 혼란스러운 오류가 나오기도 합니다. `head -n1 *.csv`를 실행하면 `head: cannot open '*.csv' for reading: No such file or directory`가 출력됩니다. 실제로 `*.csv`라는 파일은 존재하지 않으며, 누구도 `head`에게 별표를 해석하라고 지시하지 않았기 때문입니다. (zsh에서는 같은 명령이 그보다 앞 단계에서 `zsh:1: no matches found: *.csv` 오류로 실패합니다.)

이제 두 가지 따옴표의 차이를 살펴보겠습니다. **큰따옴표**는 셸이 변수를 치환하도록 허용하지만, **작은따옴표**는 모든 해석을 차단합니다.

```bash
echo "$HOME"
echo '$HOME'
```

```text
/home/student
$HOME
```

따옴표에는 두 번째 역할도 있습니다. 따옴표가 없으면 명령줄이 단어로 쪼개질 때 연속된 공백이 하나로 합쳐져 사라집니다. `echo bonjour     tout   le monde`는 `bonjour tout le monde`를 출력하지만, 같은 문자열을 큰따옴표로 감싸면 공백이 그대로 유지됩니다. 이 때문에 파일 이름에 공백이 들어 있을 때 다음과 같은 전형적인 오류가 발생합니다.

```bash
printf 'brouillon\n' > "mon rapport.md"
head -n1 mon rapport.md
```

```text
head: cannot open 'mon' for reading: No such file or directory
==> rapport.md <==
note interne
```

두 개의 단어가 되었으니 인자도 두 개, 즉 파일 두 개를 요청한 셈이 됩니다. `head`는 여러 파일을 받았을 때처럼 두 번째 파일 위에 파일 이름을 붙여 출력했습니다. `head -n1 "mon rapport.md"`로 감싸서 실행하면 기대한 대로 `brouillon`이 출력됩니다.

### 시놉시스(사용법 요약) 줄 읽기

`--help`의 첫 줄(그리고 매뉴얼 페이지의 `SYNOPSIS` 절)은 일반 문장이 아니라 어디서나 통용되는 일종의 표기법입니다.

| 표기법 | 의미 |
|---|---|
| 대문자 `word` | 사용자가 실제 값으로 대체할 항목 |
| `[ ]` | 생략 가능(선택 사항) |
| `...` | 여러 번 반복 가능 |
| `\|` | 둘 중 하나 선택(A **또는** B) |
| `or:` | 완전히 다른 또 하나의 호출 형식 |

실제 사례로 `grep --help`의 첫 줄을 살펴보겠습니다.

```text
Usage: grep [OPTION]... PATTERNS [FILE]...
```

단어 하나씩 풀어 읽으면 다음과 같습니다. `grep`은 **0개, 1개 또는 여러 개**의 옵션을 받습니다(`[OPTION]`이 대괄호 안에 있으므로 선택 사항이고, 뒤에 `...`이 붙어 있으므로 반복 가능합니다). 그다음에는 대괄호가 없는 **정확히 하나**의 `PATTERNS`가 오므로 이는 **필수**입니다. 마지막으로 `FILE`은 **하나도 주지 않거나 원하는 만큼 여러 개**를 지정할 수 있습니다. 두 예측 모두 실제로 들어맞습니다.

```bash
grep
grep mardi journal-01.log journal-02.log
```

```text
Usage: grep [OPTION]... PATTERNS [FILE]...
Try 'grep --help' for more information.
journal-01.log:mardi
```

패턴을 주지 않으면 `grep`은 실행을 거부하면서 **자신의 시놉시스 줄을 그대로 돌려줍니다**. 이 메시지는 단순한 거절이 아니라 무엇이 빠졌는지에 대한 답입니다. 파일 두 개를 넘기면 각 결과 줄 앞에 파일 이름을 붙여 출력합니다. 이를 인자가 필수이면서 **반복 가능**한 `mkdir`(대괄호 없는 `DIRECTORY...`)과 비교해 보세요. `mkdir`만 단독으로 실행하면 `mkdir: missing operand`를 출력하지만, `mkdir -p bilans/2024 bilans/2025`는 두 디렉터리를 한 번에 생성합니다.

세로선(`|`)과 복수 호출 형식은 `date --help`의 처음 두 줄에서 확인할 수 있습니다.

```text
Usage: date [OPTION]... [+FORMAT]
  or:  date [-u|--utc|--universal] [MMDDhhmm[[CC]YY][.ss]]
```

날짜를 표시하는 용도와 날짜를 설정하는 용도라는 두 가지 사용법이 구분되어 있습니다. 두 번째 줄에서 `-u|--utc|--universal`은 동일한 옵션의 세 가지 표기 방식을 뜻하며, `[MMDDhhmm[[CC]YY][.ss]]`는 **중첩된** 대괄호입니다. 즉, 그 자체로 선택 사항인 인자 안에서 세기, 연도, 초가 각각 다시 선택 사항이라는 뜻입니다. 세로선의 의미는 한 줄로 검증할 수 있습니다. `date -u +%H:%M`, `date --utc +%H:%M`, `date --universal +%H:%M` 세 명령은 모두 똑같이 `16:37`을 출력했습니다.

### 문제 해결 (트러블슈팅)

표로 넘어가기 전에 마지막 습관 하나를 익혀 두세요. `echo $?`는 직전 명령어의 종료 코드를 보여 줍니다. 연계 가이드에 전체 목록이 정리되어 있으며, 자주 마주치게 될 네 가지 코드는 `0`(성공), `1`(일반 오류), `2`(사용법 오류), `127`(명령어를 찾을 수 없음)입니다.

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| 올바른 명령어에서 `invalid option -- 'x'` 발생 | 인자가 하이픈으로 시작함 | 인자 앞에 `--`를 붙여 다시 실행 |
| `command not found`, 종료 코드 `127` | 명령어 오타 또는 패키지 미설치 | 철자 확인 후 `type`으로 조회 |
| 눈앞에 보이는 이름인데 `No such file or directory` 발생 | 파일 이름에 공백이 있거나 경로 오류 | 인자를 따옴표로 감싸기 |
| `invalid number of lines: 'file'` | 값을 받는 옵션 뒤에 값이 빠짐 | 옵션 바로 뒤에 값을 다시 지정 |
| 예상보다 많은 파일에 명령어가 적용됨 | 셸이 와일드카드를 확장함 | 맨 앞에 `echo`를 붙여 다시 확인 |
| `cannot open '*.ext'` | 일치하는 파일이 없어 패턴이 그대로 전달됨 | `ls`로 해당 파일 존재 여부 확인 |
| 명령어가 아무 일도 안 하고 `0`을 반환함 | 인자가 옵션으로 해석됨 | `set -x`로 실제 전달된 명령줄 확인 |

실습을 마친 뒤 시연 환경을 정리하세요.

```bash
cd ~ && rm -rf /tmp/cours-l1-anatomie
```
