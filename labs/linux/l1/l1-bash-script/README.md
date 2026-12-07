# 실습 — 첫 번째 Bash 스크립트

## 핵심 복습

[**연계 가이드에서 첫 스크립트 작성하기**](https://www.stephane-robert.info/en/docs/linux/fundamentals/shell-efficiency/first-script/) (영문)

스크립트는 셔뱅(`#!/usr/bin/env bash`)으로 시작해야 하며 실행 권한(`chmod +x`)이 있어야
합니다. `$1`은 첫 번째 인수입니다. `while read` 반복문으로 파일을 한 줄씩 읽고, 변수로
카운터를 누적하며, `if`로 조건을 검사하고, `exit <n>`으로 호출자가 `$?`로 확인할 종료
코드를 지정합니다.

## 개념 및 실습 강의

아래 예제에서는 각 줄이 `date site ok` 또는 `date site fail` 형식으로 기록된 백업 로그
`backup-log.txt`와 시연용 스크립트 `summary.sh`를 사용합니다. 실제 과제에서는 다른 파일,
다른 상태 값, 다른 카운터를 요구합니다. 목표는 명령어 한 줄을 그대로 베끼는 것이 아니라
원리와 작성 방법을 익히는 것입니다.

본문에 수록된 모든 출력 결과는 `bash 5.2.26`이 설치된 AlmaLinux 10 머신에서 직접 실행해
얻은 것입니다. 시연용 파일의 내용은 다음과 같습니다.

```text
2026-07-19 accounting ok
2026-07-19 mail fail
2026-07-20 accounting ok
2026-07-20 mail ok
2026-07-21 accounting fail
2026-07-21 mail ok
```

### 세 단계로 스크립트 실행하기

스크립트는 일반 텍스트 파일입니다. 이를 실행 가능하게 만드는 것은 권한 비트이며, 이름으로
호출할 수 있게 만드는 것은 경로입니다.

```bash
cat > hello.sh <<'EOF'
#!/bin/bash
echo "Hello, $USER, on $(hostname -s)"
EOF
ls -l hello.sh
```

```text
-rw-r--r--. 1 ansible ansible 51 Jul 22 13:35 hello.sh
```

파일에 `x` 권한이 전혀 없으므로 실행하면 실패합니다.

```bash
./hello.sh
echo $?
```

```text
bash: ./hello.sh: Permission denied
126
```

`chmod +x`로 실행 권한을 부여하면 스크립트가 정상 실행됩니다.

```bash
chmod +x hello.sh
ls -l hello.sh
./hello.sh
```

```text
-rwxr-xr-x. 1 ansible ansible 51 Jul 22 13:35 hello.sh
Hello, ansible, on atelier
```

앞에 붙인 `./`는 장식이 아닙니다. `./`를 생략하면 셸은 `PATH`에 등록된 디렉터리에서만
해당 이름을 찾는데, `PATH`에는 현재 디렉터리가 포함되어 있지 않습니다.

```bash
hello.sh
echo $?
```

```text
bash: hello.sh: command not found
127
```

자주 마주치게 되는 두 종료 코드를 기억해 두세요. **126**은 "파일을 찾았으나 실행 권한이
없음"을, **127**은 "파일을 찾지 못함"을 뜻합니다.

### 셔뱅(shebang)과 생략 시 실제 동작

파일의 첫 번째 줄은 인터프리터를 지정합니다. 이 줄은 앞에 공백이나 빈 줄 없이 반드시 맨
첫 줄에 와야 합니다.

셔뱅을 빠뜨리면 어떻게 될까요? 연계 가이드에서는 시스템이 이를 Bash 스크립트로 인식하지
못한다고 설명하지만, 실제 머신의 동작은 조금 더 미묘합니다. 셔뱅 없이 같은 내용으로
스크립트를 만들어 실행해 보겠습니다.

```bash
printf 'echo "effective shell: $0"\n' > no-shebang.sh
chmod +x no-shebang.sh
./no-shebang.sh
```

```text
effective shell: ./no-shebang.sh
```

스크립트가 그대로 실행됩니다. 하지만 이는 커널이 허용한 것이 아니라, 호출한 셸이 커널의
거부를 대신 떠안아 실행해 준 것입니다. 셸을 거치지 않고 커널에 직접 실행을 요청해 보면
실제 결과를 확인할 수 있습니다.

```bash
python3 -c "import os; os.execv('./no-shebang.sh', ['./no-shebang.sh'])"
```

```text
OSError: [Errno 8] Exec format error
```

셔뱅이 있는 파일에 같은 명령을 실행하면 아무 문제 없이 통과합니다. 여기서 얻을 교훈은
분명합니다. 셔뱅이 없으면 스크립트의 실행 방식이 스크립트 자신이 아니라 누가 실행하는지에
달려 있게 됩니다. 셸이 아닌 다른 주체(`cron`, 시스템 서비스, 다른 프로그램)가 호출하면
곧바로 이 오류가 발생합니다. 셔뱅은 단순한 관례가 아닙니다.

존재하지 않는 인터프리터를 지정한 셔뱅을 실행하면 AlmaLinux 10에서는 다음과 같은 결과가
나옵니다.

```bash
printf '#!/bin/bsh\necho hello\n' > bad-shebang.sh
chmod +x bad-shebang.sh
./bad-shebang.sh
echo $?
```

```text
bash: ./bad-shebang.sh: cannot execute: required file not found
127
```

> **이 메시지에는 `bad interpreter`라는 문구가 나오지 않습니다.** 많은 문서에서
> `bad interpreter: No such file or directory`가 출력된다고 안내하지만, 이는 구버전
> Bash의 표현입니다. `bash 5.2`에서는 `cannot execute: required file not found`로
> 표시됩니다. 원인은 동일하므로 첫 번째 줄을 다시 확인하세요.

이와 쌍둥이처럼 닮았지만 훨씬 까다로운 함정은 Windows에서 작성한 파일입니다. 셔뱅 줄을
포함해 모든 줄 끝마다 `\r` 문자가 붙기 때문에, 시스템은 `/bin/bash\r`이라는 이름의
인터프리터를 찾으려 시도합니다.

```bash
cat -A crlf.sh
```

```text
#!/bin/bash^M$
state="ok"^M$
if [ "$state" = "ok" ]; then^M$
  echo EQUAL^M$
fi^M$
```

```bash
./crlf.sh            # bash: ./crlf.sh: cannot execute: required file not found
bash crlf.sh         # crlf.sh: line 6: syntax error: unexpected end of file
sed -i 's/\r$//' crlf.sh
./crlf.sh            # EQUAL
```

`cat -A` 출력에서 줄 끝의 `$`는 정상이지만 `^M`은 비정상입니다. `bash crlf.sh`로 강제
실행하면 셔뱅 오류는 우회할 수 있지만, 결국 뒤에서 `fi\r`을 `fi`로 인식하지 못해 구문
오류로 실패합니다.

`#!/bin/bash`와 `#!/usr/bin/env bash`는 둘 다 허용됩니다. 이 머신에서는 `/bin`이
`usr/bin`을 가리키는 심볼릭 링크이므로 결국 같은 바이너리를 실행합니다.

```text
lrwxrwxrwx. 1 root root 7 Apr  2  2025 /bin -> usr/bin
```

### 변수와 가장 흔히 겪는 두 가지 실수

변수는 `=` 양옆에 **공백 없이** 선언하고, 값을 읽을 때는 `$`를 붙입니다. 여기 들어간
공백은 단순한 스타일 실수가 아니라 의미 자체를 바꾸어 버립니다. 셸이 이를 명령어 이름과
인수로 해석하기 때문입니다.

```bash
name = "alice"
echo "[$name]"
echo $?
```

```text
bash: name: command not found
[]
0
```

맨 마지막 `0`에 주목하세요. 잘못된 줄 때문에 눈에 띄게 중단된 것이 아니라 변수가 빈 값으로
남은 채 스크립트가 계속 실행되었습니다. 이런 유형의 오류는 원인을 찾는 데 한 시간씩 걸리기
쉽습니다.

두 번째 실수는 따옴표를 빼먹는 것입니다. 이름에 공백이 들어 있는 파일을 예로 들어
보겠습니다.

```bash
f="evening backup log.txt"
wc -l $f
```

```text
wc: evening: No such file or directory
wc: backup: No such file or directory
wc: log.txt: No such file or directory
0 total
```

따옴표가 없으면 셸이 변수 값을 세 단어로 쪼갠 뒤 `wc`에 전달합니다. 따옴표로 감싸면
하나의 인수로 전달됩니다.

```bash
wc -l "$f"
```

```text
2 evening backup log.txt
```

같은 실수를 조건 검사에서 저지르면 오류가 발생한 뒤 **잘못된 결과**가 나옵니다.

```bash
if [ -f $f ]; then echo found; else echo "not found"; fi
```

```text
bash: [: too many arguments
not found
```

```bash
if [ -f "$f" ]; then echo found; else echo "not found"; fi
```

```text
found
```

참고로 이중 대괄호 `[[ ]]`는 변수 내용을 단어로 분할하지 않으므로 `[[ -f $f ]]`는 따옴표가
없어도 `found`를 올바르게 출력합니다. 그렇다고 따옴표를 생략해도 되는 것은 아니지만(`[ ]`는
어디서나 널리 쓰입니다), 사용하는 구문에 따라 같은 검사가 다르게 동작하는 이유를 이해하는
데 도움이 됩니다.

### 인수: `$1`, `$#`, `$0`

스크립트는 이름 뒤에 전달된 모든 항목을 인수로 받습니다.

```bash
cat > args.sh <<'EOF'
#!/bin/bash
echo "\$0 = $0"
echo "\$1 = $1"
echo "\$2 = $2"
echo "\$# = $#"
echo "\$@ = $@"
EOF
chmod +x args.sh
./args.sh backup-log.txt accounting
```

```text
$0 = ./args.sh
$1 = backup-log.txt
$2 = accounting
$# = 2
$@ = backup-log.txt accounting
```

인수를 하나도 넘기지 않아도 `$1`은 오류가 되지 않습니다. 빈 문자열이 되며 `$#`은 `0`이
됩니다.

```text
$0 = ./args.sh
$1 =
$2 =
$# = 0
$@ =
```

호출할 때 따옴표로 감싸면 공백이 포함된 문자열을 하나의 인수로 묶어 전달할 수 있습니다.

```bash
./args.sh "evening backup log.txt"
```

```text
$0 = ./args.sh
$1 = evening backup log.txt
$2 =
$# = 1
$@ = evening backup log.txt
```

### 실행 전 입력 검증하기

제대로 작성된 스크립트는 잘못된 입력을 거부하며, 정상 출력을 오염시키지 않도록 오류
메시지를 **표준 오류**(`>&2`)로 보냅니다.

```bash
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <log>" >&2
    exit 2
fi

log="$1"

if [ ! -f "$log" ]; then
    echo "Error: '$log' is not a readable file." >&2
    exit 2
fi
```

종료 코드 `2`는 "잘못된 사용법"을 나타내는 관례로, 처리 오류를 뜻하는 `1`과 구분됩니다.
둘을 분리해 두면 호출자 쪽에서 명령줄을 고쳐야 하는지 데이터를 확인해야 하는지 바로 알 수
있습니다.

### 파일을 한 줄씩 읽기

기본 패턴은 `done` 뒤에 **리다이렉션**을 붙여 입력을 공급하는 `while read` 반복문입니다.

```bash
n=0
while read -r date site state; do
    n=$((n + 1))
    echo "iteration $n: date=$date site=$site state=$state"
done < backup-log.txt
echo "total after the loop: n=$n"
```

```text
iteration 1: date=2026-07-19 site=accounting state=ok
iteration 2: date=2026-07-19 site=mail state=fail
iteration 3: date=2026-07-20 site=accounting state=ok
iteration 4: date=2026-07-20 site=mail state=ok
iteration 5: date=2026-07-21 site=accounting state=fail
iteration 6: date=2026-07-21 site=mail state=ok
total after the loop: n=6
```

`read`는 공백을 기준으로 한 줄을 나누어 변수에 순서대로 채웁니다. `-r` 옵션은 백슬래시
해석을 비활성화하므로 항상 붙이세요.

`read`의 세 가지 동작 특성은 꼭 알아 두어야 합니다.

**마지막 변수는 남은 내용을 모두 받아들입니다.** 필드가 네 개인 줄을 변수 세 개로 읽으면
다음과 같이 들어갑니다.

```text
date=[2026-07-19] site=[accounting] state=[ok cold-archive]
```

줄 끝에 "주석" 필드가 있을 때는 편리하지만, 이후 `"$state"`를 정확한 값과 비교해야 한다면
함정이 됩니다.

**줄바꿈 없이 끝나는 마지막 줄은 누락됩니다.** 다음 파일에는 세 줄이 들어 있지만 마지막
바이트가 `\n`이 아니라 `l`입니다.

```bash
od -c no-newline.txt
```

```text
0000000   a       o   k  \n   b       o   k  \n   c       f   a   i   l
0000020
```

```text
read: a ok
read: b ok
lines read = 2  (the file contains 3)
```

이를 방지하는 안전장치는 변수가 비어 있지 않은 동안 반복을 계속하도록 조건을 추가하는
것입니다.

```bash
while read -r name state || [ -n "$name" ]; do ...; done < no-newline.txt
```

```text
read: a ok
read: b ok
read: c fail
lines read = 3
```

`IFS=`는 **행 앞의 공백을 유지합니다.** 들여쓰기된 줄을 읽으면 다음과 같은 차이가
생깁니다.

```text
without IFS= : [indented ok]
with IFS=    : [   indented ok]
```

줄을 필드로 나눌 때는 `IFS`를 기본값 그대로 두세요. 줄 원본을 그대로 읽고 싶을 때만
`while IFS= read -r line` 형태로 작성합니다.

### 가장 많은 시간을 잡아먹는 함정: 서브셸에서 도는 반복문

반복문에 입력을 공급하는 방식만 다른 두 스크립트를 비교해 보겠습니다.

```bash
#!/bin/bash
n=0
while read -r date site state; do
    n=$((n + 1))
done < "$1"                   # 리다이렉션
echo "total after the loop: n=$n"
```

```text
total after the loop: n=6
```

```bash
#!/bin/bash
n=0
cat "$1" | while read -r date site state; do
    n=$((n + 1))
done                          # 파이프
echo "total after the loop: n=$n"
```

```text
total after the loop: n=0
```

오류도 메시지도 없이 카운터만 0으로 남습니다. 파이프라인의 각 단계는 자식 프로세스인
**서브셸**에서 실행되기 때문입니다. 반복문 자체는 정상적으로 숫자를 셌지만, 변수의 복사본
안에서 증가시켰기 때문에 서브셸이 종료되면서 그 값도 함께 사라집니다. 마지막 `echo`는
여전히 `0`인 원본 변수를 출력합니다.

올바른 두 가지 작성 방법은 다음과 같습니다.

```bash
done < "$file"                # 리다이렉션(소스가 파일일 때)
done < <(sort "$file")        # 프로세스 치환(명령어 출력이 필요할 때)
```

두 번째 형태도 기대한 대로 정확한 결과를 반환합니다.

```text
failures counted after a sort: n=2
```

### 집계, 조건 검사, 분기 결정

두 개의 카운터, 상태 값을 분류하는 `case`, 그리고 산술 증감 표현 `$(( ))`을 조합한
예제입니다.

```bash
passed=0
failed=0

while read -r date site state; do
    [ -z "$date" ] && continue
    case "$state" in
        ok)   passed=$((passed + 1)) ;;
        fail) failed=$((failed + 1)) ;;
    esac
done < "$log"
```

경우의 수가 두 개뿐이라면 `if`를 써도 무방하지만, 다섯 개 이상으로 늘어나도 가독성을
유지하려면 `case`가 훨씬 낫습니다. `[ -z "$date" ] && continue` 줄은 빈 줄을 건너뜁니다.

### 종료 코드

`exit <n>`은 호출자가 전달받을 종료 코드를 설정하며, 호출자는 이를 `$?` 변수에서 읽습니다.

```bash
if [ "$failed" -gt 0 ]; then
    exit 3
fi
exit 0
```

한 줄만으로 직접 검증할 수 있는 네 가지 사항을 꼭 알아 두세요.

`$?` 값은 **다음 명령이 실행되면 사라집니다.** `$?`에는 `echo`를 포함해 **가장 마지막에**
실행된 명령의 종료 코드가 담깁니다.

```text
first  echo $? : 3
second echo $? : 0
```

이 값을 나중에 사용해야 한다면 즉시 다른 변수에 저장해 두세요.

```bash
./summary.sh backup-log.txt > /dev/null
code=$?
```

**종료 코드는 0~255 범위로 제한됩니다.** `exit 256`은 256으로 나눈 나머지가 적용되므로
오히려 성공(`0`)으로 보고됩니다.

```text
exit 256 -> $? = 0
exit -1  -> $? = 255
```

**명시적인 `exit`가 없는 스크립트는 마지막 명령의 종료 코드를 반환합니다.** 실패한
스크립트라도 끝에 단순한 `echo "done"` 한 줄을 추가하면 실행 결과를 속이게 됩니다.

```text
without exit                    -> $? = 1
without exit, but a final echo  -> $? = 0
```

스크립트를 항상 명시적인 `exit`로 마무리해야 하는 이유가 바로 이것입니다.

**종료 코드는 `$?` 없이도 바로 활용할 수 있습니다.** `if`, `&&`, `||`는 명령어의 종료
코드를 직접 받아 판단합니다.

```bash
if ./summary.sh backup-log.txt > /dev/null; then
    echo "all backups succeeded"
else
    echo "at least one failure (code $?)"
fi

./summary.sh perfect-log.txt > /dev/null && echo "nothing to report"
./summary.sh backup-log.txt  > /dev/null || echo "look at the log"
```

```text
at least one failure (code 3)
nothing to report
look at the log
```

정직한 종료 코드를 반환해야 하는 핵심 이유가 여기에 있습니다. 출력 문자열을 사람이 일일이
읽지 않아도 cron, CI, `&&` 같은 자동화 흐름에 스크립트를 그대로 연결해 쓸 수 있습니다.

### 전체 완성 예제

```bash
#!/bin/bash
# summary.sh: 로그에서 성공 및 실패한 백업 수를 집계합니다.
# 사용법: ./summary.sh <log>

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <log>" >&2
    exit 2
fi

log="$1"

if [ ! -f "$log" ]; then
    echo "Error: '$log' is not a readable file." >&2
    exit 2
fi

passed=0
failed=0

while read -r date site state; do
    [ -z "$date" ] && continue
    case "$state" in
        ok)   passed=$((passed + 1)) ;;
        fail) failed=$((failed + 1)) ;;
    esac
done < "$log"

echo "PASSED=$passed"
echo "FAILED=$failed"

if [ "$failed" -gt 0 ]; then
    exit 3
fi
exit 0
```

네 가지 시나리오로 실행한 실제 결과는 다음과 같습니다.

```bash
./summary.sh backup-log.txt ; echo "code: $?"
```

```text
PASSED=4
FAILED=2
code: 3
```

```bash
./summary.sh perfect-log.txt ; echo "code: $?"
```

```text
PASSED=2
FAILED=0
code: 0
```

```bash
./summary.sh ; echo "code: $?"
```

```text
Usage: ./summary.sh <log>
code: 2
```

```bash
./summary.sh /tmp/not-here.txt ; echo "code: $?"
```

```text
Error: '/tmp/not-here.txt' is not a readable file.
code: 2
```

로직이 제대로 작동하는지 진짜로 검증해 주는 것은 두 번째 테스트입니다. 무조건 오류를
반환하는 스크립트도 첫 번째 테스트는 통과하지만 두 번째 테스트에서는 실패하기 때문입니다.
직접 작성한 스크립트도 반드시 `0`을 반환해야 하는 데이터셋으로 함께 테스트하세요.

### 디버깅: `bash -x`와 `shellcheck`

`bash -x`는 변수가 이미 치환된 상태의 모든 실행 명령을 앞에 `+`를 붙여 출력합니다. 두
줄짜리 짧은 로그로 실행해 보겠습니다.

```bash
bash -x ./summary.sh short.txt
```

```text
+ '[' 1 -ne 1 ']'
+ log=short.txt
+ '[' '!' -f short.txt ']'
+ passed=0
+ failed=0
+ read -r date site state
+ '[' -z 2026-07-22 ']'
+ case "$state" in
+ passed=1
+ read -r date site state
+ '[' -z 2026-07-22 ']'
+ case "$state" in
+ failed=1
+ read -r date site state
+ echo PASSED=1
PASSED=1
+ echo FAILED=1
FAILED=1
+ '[' 1 -gt 0 ']'
+ exit 3
```

반복문의 매 회차 흐름과, 무엇보다 조건 검사 시점에 변수에 들어 있던 **실제 값**을 그대로
확인할 수 있습니다. 스크립트의 일부 구간만 추적하고 싶다면 `set -x`와 `set +x`로 감싸면
됩니다.

`shellcheck`는 스크립트를 실행하지 않고도 같은 종류의 결함을 찾아냅니다. AlmaLinux 10의
기본 리포지토리에는 포함되어 있지 않으므로 EPEL을 추가해 설치합니다.

```bash
sudo dnf list --available ShellCheck
# Error: No matching Packages to list
sudo dnf -y install epel-release
sudo dnf -y install ShellCheck
```

취약하게 작성된 반복문 스크립트를 검사해 보겠습니다.

```bash
#!/bin/bash
file=$1
n=0
cat $file | while read line; do
    n=$((n+1))
done
echo "lines: $n"
```

```text
In fragile.sh line 4:
cat $file | while read line; do
    ^---^ SC2086 (info): Double quote to prevent globbing and word splitting.
                  ^--^ SC2162 (info): read without -r will mangle backslashes.
                       ^--^ SC2034 (warning): line appears unused.

In fragile.sh line 5:
    n=$((n+1))
    ^-- SC2030 (info): Modification of n is local (to subshell caused by pipeline).

In fragile.sh line 7:
echo "lines: $n"
             ^-- SC2031 (info): n was modified in a subshell. That change might be lost.
```

스크립트를 단 한 번도 실행하지 않고도 서브셸 문제를 포함해 앞서 살펴본 네 가지 결함을 모두
짚어 냈습니다. 반면 `summary.sh`를 검사하면 경고 하나만 남습니다.

```text
In summary.sh line 20:
while read -r date site state; do
                   ^--^ SC2034 (warning): site appears unused.
```

정확한 지적입니다. 가운데 필드를 읽기는 하지만 실제로 사용하지 않기 때문입니다. 사용하지
않는 필드임을 명시하는 관례는 변수 이름을 `_`로 지정하는 것입니다. 이렇게 고치면
`shellcheck`가 아무 경고도 내지 않으며 스크립트도 동일하게 동작합니다.

```bash
while read -r date _ state; do
```

### `set -euo pipefail`이 생각과 다르게 동작하는 경우

`set -e`는 처음으로 실패하는 명령에서 스크립트를 중단하고, `set -u`는 정의되지 않은 변수
사용을 금지하며, `set -o pipefail`은 파이프라인 중간 단계의 실패를 바깥으로 전파합니다.
운영용 스크립트에서 셔뱅 바로 아래에 두기 좋은 설정이지만, 이 설정이 무엇을 잡아내지
**못하는지**도 함께 알아 두어야 합니다.

`set -e`는 **이미 조건으로 검사되는 명령의 실패를 무시합니다.** 반환 결과를 분기 판단에
사용하는 명령은 실패로 간주하지 않습니다.

```bash
#!/bin/bash
set -e
if grep -q "nowhere" backup-log.txt; then
    echo "found"
else
    echo "1. grep failed, the script is still alive"
fi
grep -q "nowhere" backup-log.txt && echo "found"
echo "2. left of && either, the script is still alive"
grep -q "nowhere" backup-log.txt
echo "3. this line must never be printed"
```

```text
1. grep failed, the script is still alive
2. left of && either, the script is still alive
code=1
```

세 번째 줄은 출력되지 않았습니다. 조건 검사를 거치지 않은 마지막 `grep`만 스크립트를
중단시켰고, 앞의 두 `grep`은 아무 문제 없이 지나갔습니다.

`set -e`는 **증감 연산에서 스크립트를 중단시킬 수 있습니다.** 가장 당황스러운 함정으로,
정확히 카운터를 다루는 코드에서 발생합니다.

```bash
#!/bin/bash
set -e
n=0
echo "before"
((n++))
echo "after: n=$n"
```

```text
before
code=1
```

아무 메시지 없이 스크립트가 멈춰 버렸습니다. `((n++))`는 증가 **이전** 값인 `0`을
평가 결과로 반환하는데, 산술 표현식의 결과가 `0`이면 종료 코드는 0이 아닌 값(`1`)이
됩니다. 그러면 `set -e`가 이를 명령 실패로 판단합니다. 반면 대입 형태를 쓰면 이 문제가
생기지 않습니다.

```bash
n=$((n + 1))
```

```text
before
after: n=1
code=0
```

파이프 뒤의 `$?`는 **마지막 명령의 결과만 반영합니다.**

```bash
cat missing-file.txt | wc -l
echo "without pipefail: $?"
set -o pipefail
cat missing-file.txt | wc -l
echo "with pipefail: $?"
```

```text
cat: missing-file.txt: No such file or directory
0
without pipefail: 0
cat: missing-file.txt: No such file or directory
0
with pipefail: 1
```

`pipefail`이 없으면 `cat`이 실패했는데도 파이프라인 전체가 성공으로 보고됩니다. `wc -l`이
빈 입력을 정상 처리했고 마지막 단계의 결과가 전체를 대변하기 때문입니다. 각 단계별 종료
코드는 `PIPESTATUS` 배열에서 확인할 수 있습니다.

```text
PIPESTATUS = 1 0
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `Permission denied`, 코드 126 | `x` 실행 비트가 없음: `chmod +x` 실행 |
| 직접 만든 스크립트에서 `command not found`, 코드 127 | 이름 앞에 `./` 누락 |
| `cannot execute: required file not found`, 코드 127 | 존재하지 않는 인터프리터를 가리키는 셔뱅이거나 CRLF 줄바꿈 |
| `bash script.sh` 실행 시 `syntax error: unexpected end of file` | CRLF 줄바꿈: `cat -A`로 확인 후 `sed -i 's/\r$//'`로 변환 |
| 변수 대입 줄에서 `name: command not found` | `=` 양옆에 공백이 들어감 |
| `[: too many arguments` | 공백이 포함된 변수를 따옴표로 감싸지 않음: `[ -f "$f" ]`로 작성 |
| 반복문 종료 후 카운터가 `0` | 파이프로 입력을 넘겨 서브셸에서 실행됨: `done < file` 또는 `done < <(command)` 사용 |
| 파일의 마지막 줄이 읽히지 않음 | 파일 끝에 줄바꿈이 없음: `while` 조건에 `\|\| [ -n "$var" ]` 추가 |
| `((n++))` 직후 메시지 없이 스크립트가 종료됨 | `set -e` 환경에서 산술 평가 결과가 `0`이 됨: `n=$((n + 1))`로 작성 |
| 파이프 첫 명령이 실패했는데 `$?`가 `0` | 마지막 단계 결과만 반영됨: `set -o pipefail` 설정 또는 `${PIPESTATUS[0]}` 확인 |
| `exit 256`을 실행했는데 종료 코드가 `0` | 종료 코드는 0~255로 제한되므로 1~255 범위 유지 |
| 중간 명령이 실패했는데 종료 코드가 `0` | 명시적인 `exit`가 없어 성공한 마지막 `echo`의 코드가 반환됨 |
| AlmaLinux 10에서 `shellcheck: command not found` | 기본 리포지토리에 없음: `sudo dnf -y install epel-release` 후 `sudo dnf -y install ShellCheck` 실행 |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
rm -rf ~/script-workshop
```
