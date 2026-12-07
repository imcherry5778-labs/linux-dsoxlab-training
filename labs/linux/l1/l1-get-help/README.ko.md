# 실습 — 명령줄에서 도움말 찾기

## 핵심 복습

[**Linux에서 도움말 얻기**](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/getting-help/) (영문)

모든 명령어의 모든 옵션을 다 외우고 있는 사람은 없으며, 실제로 요구되는 역량도 그것이 아닙니다. Linux 시스템은 자체 문서를 내장하고 있으며, 여러분에게 필요한 것은 그중 어떤 문서를 조회해야 하는지 아는 것입니다. `<명령어> --help`는 빠른 요약 안내를 보여 주고, `man`은 표준 레퍼런스이며, `info`는 상세한 GNU 매뉴얼을 담고 있고, `apropos`와 `whatis`는 명령어 이름을 모를 때 이름을 찾아 줍니다. 매뉴얼 자체는 **번호가 붙은 섹션**으로 나뉘어 있어, 같은 이름이 여러 번 등장하더라도 서로 다른 대상을 가리킬 수 있습니다.

## 개념 및 실습 강의

아래 예제에서는 `passwd`, `printf`, `ls`, `cp`, `echo`를 다룹니다. 실제 챌린지에서는 여기서 소개한 도구를 사용해 직접 찾아야 하는 다른 명령어들을 요구합니다. 목표는 명령어 한 줄을 베끼는 것이 아니라 시스템 문서를 조회하는 방법을 익히는 것입니다.

여기에 수록된 모든 출력은 `man 2.11.2`, `GNU bash 5.2.15`, `info (GNU texinfo) 6.8`이 설치된 **Debian 12 (bookworm)** 환경에서 기록했습니다. 다른 환경에서 확인한 두 가지 사례는 해당 위치에 별도로 표시했습니다.

무엇보다 가장 먼저 들일 습관은 현재 시스템에 어떤 도구가 있는지 확인하는 것입니다. 최소 설치 환경에는 이 도구들이 아예 빠져 있기 때문입니다. 최소 설치 **AlmaLinux 10** 이미지에서 `command -v man info apropos`를 실행하면 아무것도 출력되지 않고 반환 코드 1로 종료됩니다. 세 명령어가 모두 없는 상태이며, 배포판별로 설치해야 할 패키지는 연계 가이드에 안내되어 있습니다.

### 세 가지 도움말 출처와 각각의 차이

`ls`를 예로 들어 세 출처가 각각 무엇을 보여 주는지 비교해 보겠습니다.

| 출처 | 명령어 | 측정 분량 |
|---|---|---|
| 바이너리 내장 도움말 | `ls --help` | 138줄 |
| 매뉴얼 페이지 | `man ls` | 252줄 |
| GNU 매뉴얼 | `info '(coreutils) ls invocation'` | 832줄 |

같은 글을 세 배로 늘려 놓은 것이 아닙니다. 매뉴얼 페이지 스스로 `SEE ALSO` 항목에서 `or available locally via: info '(coreutils) ls invocation'`이라는 문구로 `info`를 안내합니다. `info` 매뉴얼에는 매뉴얼 페이지에 없는 장 전체(`Sorting the output`, `Formatting file timestamps`, `LS_COLORS` 변수 등)가 수록되어 있습니다. GNU 도구(coreutils, `find`, `sed`, `awk`)의 경우 가장 완전한 문서가 바로 이곳에 있습니다.

`--help`와 `man`이 실제로 어긋나는 경우는 훨씬 더 까다롭습니다. bash에서 `echo`는 셸 내장 명령어와 `/usr/bin/echo` 프로그램으로 **두 가지**가 동시에 존재하며, 셸은 항상 자체 내장 명령어에 우선권을 줍니다.

```bash
echo --help
type -a echo
```

```text
--help
echo is a shell builtin
echo is /usr/bin/echo
echo is /bin/echo
```

`echo --help`는 도움말을 보여 주지 않고 **`--help`라는 텍스트를 그대로 출력**합니다. 셸 내장 버전은 해당 옵션을 알지 못해 그냥 출력할 문자열로 취급하기 때문입니다. 반면 외부 프로그램은 이 옵션을 이해하며(`/usr/bin/echo --help`는 `Usage: /usr/bin/echo [SHORT-OPTION]... [STRING]...`을 출력함), `man echo`가 설명하는 대상도 바로 여러분이 실행하지 않고 있는 이 외부 프로그램입니다.

> **핵심 교훈.** 매뉴얼 페이지 내용을 그대로 믿기 전에, 셸이 실제로 실행하는 대상이 그 프로그램이 맞는지 먼저 확인하세요. 이 확인을 담당하는 명령어가 마지막 절에서 다룰 `type`입니다.

### 번호로 나뉘어 있는 매뉴얼 섹션

거의 알려지지 않았지만, 그저 헤매는 사람과 정확히 찾아내는 사람을 가르는 핵심 개념입니다. `man 1 man`을 실행하면 섹션 목록을 볼 수 있습니다.

```text
1   Executable programs or shell commands
2   System calls (functions provided by the kernel)
3   Library calls (functions within program libraries)
4   Special files (usually found in /dev)
5   File formats and conventions, e.g. /etc/passwd
[...]
8   System administration commands (usually only for root)
9   Kernel routines [Non standard]
```

섹션 번호는 이름 **앞에** 적습니다. `passwd`에서 번호에 따라 내용이 어떻게 달라지는지 확인해 보세요.

```bash
man 1 passwd
man 5 passwd
```

```text
PASSWD(1)                      User Commands                     PASSWD(1)

NAME
       passwd - change user password

SYNOPSIS
       passwd [options] [LOGIN]
[...]
PASSWD(5)             File Formats and Configuration             PASSWD(5)

NAME
       passwd - the password file

DESCRIPTION
       /etc/passwd contains one line for each user account, with seven
       fields delimited by colons (":"). These fields are:
[...]
```

서로 완전히 다른 두 문서입니다. 한쪽은 비밀번호를 변경하는 **명령어**이고, 다른 한쪽은 `/etc/passwd`의 **파일 형식**입니다. 섹션 1에서는 유틸리티이고 섹션 3에서는 C 언어 함수인 `printf`도 마찬가지입니다.

```bash
man 3 printf
```

```text
printf(3)                Library Functions Manual                printf(3)

NAME
       printf, fprintf, dprintf, sprintf, snprintf, vprintf, vfprintf, vd-
       printf, vsprintf, vsnprintf - formatted output conversion
[...]
```

번호를 생략하면 `man`은 번호 순서대로 **가장 먼저 찾은 섹션**을 엽니다. 따라서 `man printf`는 섹션 1을 보여 주며, 직접 지정하지 않는 한 섹션 3이 존재한다는 사실조차 알 수 없습니다.

### 같은 이름이 여러 섹션에 있는지 확인하기

`whatis`(`man -f`와 동일)는 특정 이름이 등장하는 모든 섹션을 한 줄 설명과 함께 나열합니다.

```bash
whatis printf
man -f man
```

```text
printf (1)           - format and print data
printf (3)           - formatted output conversion
man (1)              - an interface to the system reference manuals
man (7)              - macros to format man pages
```

페이지를 열기 전에 반드시 들여야 할 습관입니다. 단 한 줄 명령으로 그 이름을 가진 서로 다른 문서가 몇 개인지 바로 파악할 수 있습니다. 이어서 `man -a printf`를 실행하면 모든 섹션을 차례대로 열어 주며, 한 페이지가 끝날 때마다 다음 페이지로 넘어갈지 묻습니다.

이 페이지들이 어디에 저장되어 있는지 알아보려면 내용 대신 파일 경로를 출력하는 `man -w`를 사용하고, 모든 경로를 보려면 `-aw`를 사용합니다. `man -aw passwd`를 실행하면 `/usr/share/man/man1/passwd.1.gz`와 `/usr/share/man/man5/passwd.5.gz`가 차례로 출력됩니다.

### 이름을 모를 때 검색하기

`apropos`(`man -k`와 동일)는 설치된 **모든** 매뉴얼 페이지의 한 줄 설명에서 지정한 패턴을 검색합니다. `-s` 옵션을 주면 특정 섹션으로 범위를 좁힐 수 있어, 설정 파일을 찾는데 일반 명령어가 잔뜩 섞여 나오는 상황을 피할 수 있습니다.

```bash
apropos "copy files"
apropos -s 5 password
```

```text
cp (1)               - copy files and directories
install (1)          - copy files and set attributes
login.defs (5)       - shadow password suite configuration
passwd (5)           - the password file
shadow (5)           - shadowed password file
```

주의할 점이 있습니다. `apropos`는 입력한 패턴을 설명의 **정확한 문구**와 그대로 비교합니다. 동의어를 이해하지 못하므로 자연스러운 표현으로 검색하면 실패하는 경우가 많습니다.

```bash
apropos "disk usage"
echo "code retour = $?"
apropos "space usage"
```

```text
disk usage: nothing appropriate.
code retour = 16
df (1)               - report file system space usage
du (1)               - estimate file space usage
```

두 명령어 모두 존재하지만 설명에 `disk usage`가 아니라 `space usage`라고 적혀 있기 때문입니다. 해결책은 순서에 관계없이 여러 키워드를 모두 포함하는 항목을 찾는 `-a` 옵션입니다. `apropos -a file space usage`를 실행하면 `df`와 `du`를 정확히 찾아냅니다.

**다음 함정은 더 심각합니다.** `apropos`와 `whatis`는 매뉴얼 페이지를 직접 읽지 않고 `mandb`가 생성한 **인덱스 데이터베이스**를 조회합니다. 이 인덱스가 없거나 오래되면 페이지가 실제로 존재하는데도 `nothing appropriate`라고 답합니다. 인덱스를 치워 둔 상태에서 확인해 보겠습니다.

```bash
apropos "copy files"
echo "code retour = $?"
man cp
```

```text
copy files: nothing appropriate.
code retour = 16
CP(1)                          User Commands                         CP(1)

NAME
       cp - copy files and directories
```

`apropos`는 실패했지만 `man cp`는 정상적으로 열리며 해당 설명을 토씨 하나 틀리지 않고 보여 줍니다. 페이지는 있는데 인덱스만 없는 상태입니다. root 권한으로 `mandb`를 실행하면 인덱스가 다시 생성되고(`3314 manual pages were added.`), 그 뒤에는 `apropos "copy files"`가 반환 코드 0으로 `cp`와 `install`을 정상적으로 찾아냅니다.

정반대의 이유로 똑같은 메시지가 나타나기도 합니다. 이 랩을 준비한 워크스테이션 환경이 바로 그런 경우로, `man-db`는 설치되어 있지만 거의 모든 매뉴얼 페이지가 제거된 **경량화된 Ubuntu 24.04** 시스템입니다. 인덱스는 완벽히 최신 상태이지만 남아 있는 소수의 페이지만 색인되어 있습니다.

```text
$ whatis psql
psql (1)             - PostgreSQL interactive terminal
$ whatis ls
ls: nothing appropriate.
```

원인은 두 가지이지만 메시지는 똑같습니다. 이때 `man -w <이름>`으로 명확히 판별할 수 있습니다. 경로를 아무것도 반환하지 않으면 매뉴얼 페이지 자체가 정말로 없는 것입니다.

### 매뉴얼 페이지를 다 읽지 않고 필요한 부분만 읽기

`man`은 `less` 페이저 안에서 문서를 엽니다. **Space** 키로 한 페이지 앞으로 이동하고, **b**로 뒤로 돌아가며, **/패턴**으로 앞으로 검색합니다. **n**과 **N**으로 다음 및 이전 일치 항목으로 건너뛰고, **q**로 종료합니다.

매뉴얼 페이지는 항상 같은 구성 순서를 따르므로 원하는 위치로 바로 이동할 수 있습니다. **NAME**(찾는 명령어가 맞는지 확인), **SYNOPSIS**(구문, 대괄호는 선택 항목), **DESCRIPTION**(상세 설명), **OPTIONS**(전체 옵션 목록), **EXAMPLES**(사용 예시), **FILES**(관련 파일), **SEE ALSO**(연관 명령어), **EXIT STATUS**(반환 코드) 순입니다. 긴 페이지에서는 `/EXAMPLES`를 입력하고 Enter를 누르면 한 번에 예시 섹션으로 이동합니다.

### `which`, `type`, `command -v`: 서로 다른 세 가지 질문

`which`는 `PATH`에서 **실행 파일**만 찾습니다. 반면 `type`은 **셸**에 직접 묻기 때문에 별칭(alias), 함수, 내장 명령어까지 모두 알고 있습니다. 실행 파일이 따로 없는 bash 내장 명령어 `cd`에서는 두 명령어의 차이가 극명하게 드러납니다.

```bash
type cd
which cd
echo "code retour = $?"
command -v cd
```

```text
cd is a shell builtin
code retour = 1
cd
```

명령어가 존재하고 잘 작동하는데도 `which`는 아무것도 출력하지 않고 오류로 종료됩니다. 더 나쁜 점은 실제로 실행되는 대상이 아닌 경로를 알려 줄 수도 있다는 것입니다.

```bash
which pwd
type -a pwd
```

```text
/usr/bin/pwd
pwd is a shell builtin
pwd is /usr/bin/pwd
pwd is /bin/pwd
```

`type -a`는 가능한 모든 대상을 **우선순위 순서대로** 보여 줍니다. 실제로 실행되는 것은 첫 번째인 셸 내장 버전인데, `which`는 두 번째 대상을 가리킵니다. 별칭과 함수 역시 `which`는 잡아내지 못합니다.

```bash
alias ll='ls -l --human-readable'
type ll
which ll
echo "code retour = $?"
```

```text
ll is aliased to `ls -l --human-readable'
code retour = 1
```

`type -t`는 `alias`, `function`, `builtin`, `file` 중 한 단어로만 답하거나 아무것도 출력하지 않으므로 스크립트에서 활용하기 편리합니다.

남은 것은 내장 명령어입니다. `man cd`는 `No manual entry for cd`(반환 코드 16)로 실패합니다. 내장 명령어는 개별 매뉴얼 페이지가 아니라 셸 자체의 `help` 명령으로 문서화되어 있기 때문입니다.

```bash
help cd
```

```text
cd: cd [-L|[-P [-e]] [-@]] [dir]
    Change the shell working directory.

    Change the current directory to DIR.  The default DIR is the value of the
    HOME shell variable. If DIR is "-", it is converted to $OLDPWD.
[...]
```

`help -d cd`는 한 줄 요약 버전을 보여 주고, `help`만 입력하면 모든 내장 명령어 목록을 출력합니다. 이 내용은 `man bash`의 `SHELL BUILTIN COMMANDS` 섹션에도 들어 있지만, 수천 줄에 달하는 거대한 페이지입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| 잘 작동하는 명령어인데 `No manual entry for xxx` 발생 | 셸 내장 명령어임 | `type xxx` 확인 후 `help xxx` 실행 |
| 실제 프로그램인데 `No manual entry for xxx` 발생 | 매뉴얼 페이지가 설치되지 않음 | `man -w xxx` 확인 후 문서 패키지 설치 |
| `nothing appropriate`가 나오지만 `man`은 작동함 | `mandb` 인덱스가 없거나 오래됨 | `mandb`로 인덱스 재구성 |
| `nothing appropriate`이고 `man -w`도 아무것도 반환하지 않음 | 매뉴얼 페이지 자체가 없음 | `man-pages` / `manpages` 설치 |
| `apropos: command not found` | `man-db`가 설치되지 않음 | 연계 가이드 상단의 패키지 목록 참고 |
| `man`이 엉뚱한 문서를 표시함 | 다른 섹션이 열림 | `whatis 이름` 확인 후 `man <번호> 이름` 실행 |
| `<명령어> --help`가 `--help`를 그대로 출력함 | 해당 옵션을 지원하지 않는 내장 명령어임 | `help 명령어` 실행 |
| 매뉴얼 페이지 내용이 실제 실행 결과와 다름 | 다른 바이너리나 내장 명령어가 실행되고 있음 | `type -a 명령어` 실행 |
