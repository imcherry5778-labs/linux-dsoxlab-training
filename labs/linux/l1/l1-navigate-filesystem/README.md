# 실습 — 파일 시스템 탐색

## 핵심 복습

[**Linux에서 파일 탐색 및 관리하기**](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/manage-files/) (영문)

파일 시스템 탐색은 세 가지 명령어가 삼각대를 이룹니다. `pwd`는 현재 위치를 알려 주고, `cd`는 위치를 옮기며, `ls`는 주변에 무엇이 있는지 보여 줍니다. 연계 가이드에서는 여기서 한 가지 원칙을 강조합니다. 모든 작업 뒤에는 반드시 결과를 확인해야 합니다. 따라서 이 실습에서는 이동하는 법만큼이나 화면을 읽는 눈을 함께 기릅니다. `ls -l` 출력을 열별로 해석하고, 디렉터리의 내용물과 디렉터리 자체를 구분하며, `ls`만으로 부족할 때 `file`과 `stat`에 무엇을 물어봐야 하는지 익힙니다.

경로 표기법(`.`, `..`, `~`, 절대 경로와 상대 경로)은 인접 랩인 `l1-paths-absolute-relative`에서 다루므로 여기서는 반복하지 않습니다.

## 개념 및 실습 강의

아래 예제에서는 여러분이 직접 만들고 실습이 끝난 뒤 지울 작은 디렉터리 트리 `/tmp/course-l1-navigate`를 대상으로 실습합니다. 실제 챌린지에서는 다른 디렉터리와 다른 파일을 다룹니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 출력을 정확히 읽는 법을 익히는 것입니다.

여기에 수록된 모든 출력 결과는 Ubuntu 24.04에서 `GNU bash 5.2.21(1)`, `ls (GNU coreutils) 9.4`, `file-5.45`를 사용해 `sudo`를 한 번도 쓰지 않고 기록했습니다. 모든 작업이 일반 사용자 계정이 쓸 수 있는 `/tmp` 안에서 이루어지기 때문입니다. 기록한 머신의 로캘이 프랑스어로 설정되어 있어 날짜가 `juil. 22 17:48` 형식으로 표시됩니다. 영문 환경에서는 `Jul 22 17:48`처럼 보입니다.

### 시연 환경 구성

```bash
mkdir -p /tmp/course-l1-navigate/library/{catalogue,loans,archives/2018}
cd /tmp/course-l1-navigate/library
printf 'title;author;year\nThe Horla;Maupassant;1887\n' > catalogue/inventory.csv
printf 'short notes\n'                        > catalogue/memo.md
head -c 120     /dev/urandom                  > catalogue/thumbnail.png
head -c 74000   /dev/urandom                  > catalogue/poster.jpg
head -c 2500000 /dev/urandom                  > loans/register.dat
printf 'Reading room information sheet.\n'    > notice.md
printf 'archive 2018\n'                       > archives/2018/summary.txt
printf 'cache\n'                              > .opening-hours
ln -s catalogue/inventory.csv latest-inventory
```

전체 구조를 한눈에 보려고 할 때 가장 먼저 떠오르는 명령은 `tree`입니다. 하지만 `tree`가 항상 설치되어 있다고 보장할 수는 없습니다. 이 강의를 작성한 머신에도 설치되어 있지 않았습니다. 그 머신에서 `command -v tree`를 실행하면 아무 줄도 출력되지 않고 종료 코드 1이 반환되어 명령어가 존재하지 않음을 확인할 수 있습니다. `find`는 별도 설치 없이 `tree`를 대신할 수 있으며, 옵션 없는 `ls`가 조용히 건너뛰는 숨김 파일까지 함께 보여 줍니다.

```bash
cd /tmp/course-l1-navigate
find library | sort
```

```text
library
library/archives
library/archives/2018
library/archives/2018/summary.txt
[...]
library/notice.md
library/.opening-hours
```

`find library -type d`는 디렉터리만, `-type f`는 파일만 걸러서 보여 줍니다. 연계 가이드에서는 하위 디렉터리까지 재귀적으로 나열하는 `ls -R`도 함께 소개합니다.

### `pwd`와 `cd`: 현재 위치 확인과 이동

`pwd`(print working directory)는 현재 작업 디렉터리를 출력하고, `cd`(change directory)는 작업 디렉터리를 변경합니다. 연계 가이드의 원칙처럼 `cd`를 실행할 때마다 `pwd`로 현재 위치를 확인하세요.

```bash
cd /tmp/course-l1-navigate/library/archives/2018 ; pwd
cd                                               ; pwd
```

```text
/tmp/course-l1-navigate/library/archives/2018
/home/student
```

인자 없이 `cd`만 입력하면 홈 디렉터리로 돌아갑니다. 이 출력을 기록한 머신에서는 사용자 이름이 `student`이지만, 여러분의 머신에서는 현재 로그인한 사용자의 홈 경로가 출력됩니다. 자주 겪는 실수 중 하나는 `cd`에 디렉터리가 아닌 파일을 지정하는 것입니다. 이 경우 `bash: cd: notice.md: Not a directory` 메시지가 출력되고 종료 코드 1이 반환됩니다.

### `ls -l` 출력 열별로 읽기

옵션 없이 `ls`를 실행하면 이름만 출력합니다. 터미널에서는 여러 열에 걸쳐 나열하지만, 출력이 파이프나 파일로 넘어가면 한 줄에 이름 하나씩 출력하는 방식으로 자동 전환됩니다. 이는 별도 설정이 아니라 `ls`의 기본 동작입니다.

핵심 정보를 모두 보여 주는 옵션은 `-l`(긴 형식, long format)입니다.

```bash
cd /tmp/course-l1-navigate/library
ls -l
```

```text
total 16
drwxrwxr-x 3 student student 4096 juil. 22 17:48 archives
drwxrwxr-x 2 student student 4096 juil. 22 17:48 catalogue
lrwxrwxrwx 1 student student   23 juil. 22 17:48 latest-inventory -> catalogue/inventory.csv
drwxrwxr-x 2 student student 4096 juil. 22 17:48 loans
-rw-rw-r-- 1 student student   32 juil. 22 17:48 notice.md
```

마지막 줄을 열별로 분해해 보면 다음과 같습니다.

```text
-rw-rw-r--  1  student  student  32  juil. 22 17:48  notice.md
│           │  │        │        │   │               │
│           │  │        │        │   │               └─ 이름
│           │  │        │        │   └─ 마지막 수정 시각 (mtime)
│           │  │        │        └─ 크기(바이트)
│           │  │        └─ 소유 그룹
│           │  └─ 소유 사용자
│           └─ 링크 수
└─ 파일 유형 및 권한
```

맨 첫 글자는 권한의 일부가 아니라 **파일 유형**을 나타냅니다. `-`는 일반 파일, `d`는 디렉터리, `l`은 심볼릭 링크입니다. 위 출력에 이 세 가지가 모두 나타나 있으며, 심볼릭 링크는 화살표 뒤에 대상 경로까지 함께 표시합니다.

특히 세 가지 값은 잘못 해석하기 쉽습니다. 첫째, 디렉터리의 **크기**(여기서는 4096)는 내부 파일들의 합계가 아니라 디렉터리 항목 자체의 크기입니다. 둘째, 심볼릭 링크의 크기가 23인 이유는 링크가 저장하고 있는 경로 문자열 `catalogue/inventory.csv`의 길이가 정확히 23글자이기 때문입니다. 셋째, **`total 16`** 표시는 파일 개수가 아니라 디스크 블록 수의 합계입니다.

### 출력 방식을 바꾸는 `ls` 옵션

`-a`(all) 옵션은 점(`.`)으로 시작하는 항목, 즉 `.`(현재 디렉터리), `..`(상위 디렉터리), 그리고 숨겨진 설정 파일들을 함께 표시합니다.

```text
drwxrwxr-x 5 student student 4096 juil. 22 17:48 .              # ls -la
drwxrwxr-x 3 student student 4096 juil. 22 17:48 ..
[...]
-rw-rw-r-- 1 student student    6 juil. 22 17:48 .opening-hours
```

`-h`(human readable) 옵션은 바이트 수를 사람이 읽기 쉬운 단위로 변환합니다. 같은 줄을 `-h` 없이, 그리고 `-h`를 붙여 비교해 보면 크기 표기 외에는 아무것도 달라지지 않음을 알 수 있습니다.

```text
-rw-rw-r-- 1 student student 2500000 juil. 22 17:48 register.dat     # ls -l  loans
-rw-rw-r-- 1 student student    2,4M juil. 22 17:48 register.dat     # ls -lh loans
```

`-h`는 단독으로는 소용이 없으며 `-l`이 출력하는 크기 열에만 적용됩니다. 한편 `-S`는 크기가 큰 순서대로 정렬하고, `-r`은 모든 정렬 순서를 반대로 뒤집습니다(`ls -lhSr`을 실행하면 아래 네 줄과 정반대 순서로 출력됩니다).

```text
-rw-rw-r-- 1 student student 73K juil. 22 17:48 poster.jpg       # ls -lhS catalogue
-rw-rw-r-- 1 student student 120 juil. 22 17:48 thumbnail.png
-rw-rw-r-- 1 student student  44 juil. 22 17:48 inventory.csv
-rw-rw-r-- 1 student student  12 juil. 22 17:48 memo.md
```

`-t`는 수정 시각이 최신인 항목부터 위로 정렬합니다. 이를 `-r`과 결합한 `ls -ltr`은 가장 실용적인 조합으로, 가장 최근에 수정된 파일이 프롬프트 바로 위 맨 아랫줄에 놓입니다. 파일 하나를 수정해 보면 아래로 내려오는 모습을 바로 확인할 수 있습니다.

```bash
ls -ltr
echo 'Exceptional closure on the 15th.' >> notice.md
ls -ltr
```

```text
[...]
-rw-rw-r-- 1 student student   32 juil. 22 17:48 notice.md   <- before: 3rd line out of 5
[...]
-rw-rw-r-- 1 student student   65 juil. 22 17:49 notice.md   <- after: last line
```

### `ls -l`과 `ls -ld`: 내부 목록인가, 디렉터리 자체인가

누구나 한 번쯤 헷갈리는 대표적인 함정입니다. `ls -l`에 디렉터리를 넘기면 그 **내부 목록**을 보여 줍니다. 여기에 `-d`(directory)를 추가해야 비로소 디렉터리 **자체**의 정보를 보여 줍니다.

```bash
ls -l  archives
ls -ld archives
```

```text
total 4
drwxrwxr-x 2 student student 4096 juil. 22 17:48 2018       <- the CONTENT of archives
drwxrwxr-x 3 student student 4096 juil. 22 17:48 archives   <- archives ITSELF
```

따라서 디렉터리의 권한이나 소유자를 확인하고 싶을 때는 반드시 `ls -ld`를 사용하세요. `-d`를 빼먹으면 디렉터리 안에 들어 있는 항목의 권한을 읽고 정반대 결론을 내리게 됩니다. 이 차이는 단순한 표시 방식에 그치지 않습니다. 내부 목록을 나열하려면 디렉터리에 대한 읽기 권한이 필요하지만, 디렉터리 자체의 정보를 조회할 때는 그 권한이 필요하지 않습니다. 그래서 `chmod 000`으로 권한을 모두 제거한 디렉터리에서는 두 명령의 결과가 완전히 갈라집니다.

```text
ls: cannot open directory 'reserve': Permission denied   # ls -l,  rc=2
d--------- 2 student student 4096 juil. 22 17:51 reserve         # ls -ld, rc=0
```

**디렉터리의 링크 수는 안에 들어 있는 파일 개수가 아닙니다.** 기본값 2에 하위 디렉터리 개수를 더한 값입니다(상위 디렉터리에 있는 자신의 이름 1개 + 자기 안의 `.` 1개 + 각 하위 디렉터리의 `..`마다 1개씩). 숫자가 올라가는 과정을 직접 확인해 보세요.

```bash
mkdir -p /tmp/course-l1-navigate/counter && cd /tmp/course-l1-navigate/counter
ls -ld .
mkdir room1 ; ls -ld .
mkdir room2 ; ls -ld .
touch file1 file2 ; ls -ld .
```

```text
drwxrwxr-x 2 student student 4096 juil. 22 17:51 .   <- empty
drwxrwxr-x 3 student student 4096 juil. 22 17:51 .   <- 1 subdirectory
drwxrwxr-x 4 student student 4096 juil. 22 17:51 .   <- 2 subdirectories
drwxrwxr-x 4 student student 4096 juil. 22 17:51 .   <- + 2 files: unchanged
```

링크 수는 2에서 시작해 하위 디렉터리를 만들 때마다 1씩 올라가지만, 일반 파일을 추가할 때는 전혀 변하지 않습니다. 따라서 `ls -ld` 출력에서 링크 수가 5인 디렉터리는 일반 파일이 몇 개 들어 있든 관계없이 하위 디렉터리를 정확히 3개 가지고 있습니다.

### `file`과 `stat`: 파일의 실제 정체 파악하기

`ls`는 파일의 한 면만 보여 줍니다. 반면 `file`은 파일 이름에 속지 않고 실제 **내용**을 검사합니다. 텍스트 파일을 이미지 확장자로 복사하면 `ls`는 이름만 보여 주지만 `file`은 속지 않습니다.

```bash
cd /tmp/course-l1-navigate/library/catalogue
cp ../notice.md photo.png
file photo.png poster.jpg /bin/ls ../latest-inventory
```

```text
photo.png:           ASCII text
poster.jpg:          data
/bin/ls:             ELF 64-bit LSB pie executable, x86-64, [...] stripped
../latest-inventory: symbolic link to catalogue/inventory.csv
```

확장자가 `.png`인 파일은 실제로는 텍스트이고, 무작위 바이트로 채워진 `.jpg` 파일은 알려진 파일 시그니처와 일치하지 않으므로 `file`이 `data`라고 판정합니다.

`stat`은 `ls -l`이 요약해서 보여 주는 **메타데이터** 전체를 출력합니다. 파일 유형, 8진수 표기와 기호 표기 **모두**로 나타낸 권한, 숫자 `UID`를 포함한 소유자 정보, inode 번호, 링크 수, 그리고 네 가지 타임스탬프를 모두 확인할 수 있습니다.

```bash
cd /tmp/course-l1-navigate/library
stat catalogue
```

```text
  File: catalogue
  Size: 4096      	Blocks: 8          IO Block: 4096   directory
Device: 252,0	Inode: 8558931     Links: 2
Access: (0775/drwxrwxr-x)  Uid: ( 1000/ student)   Gid: ( 1000/ student)
Access: 2026-07-22 17:48:20.420444140 +0200
Modify: 2026-07-22 17:51:06.808771424 +0200
Change: 2026-07-22 17:51:06.808771424 +0200
 Birth: 2026-07-22 17:48:20.389441849 +0200
```

`-c` 옵션을 사용하면 원하는 항목만 뽑아낼 수 있어 스크립트에서도 활용하기 좋습니다. 예를 들어 `stat -c '%n: %F, %s bytes, %A (%a), %U:%G, %h link(s)' catalogue`를 실행하면 `catalogue: directory, 4096 bytes, drwxrwxr-x (775), student:student, 2 link(s)`처럼 출력됩니다.

**세 가지 주요 타임스탬프는 서로 다른 사건을 기록합니다.** 이를 확실히 이해하는 가장 좋은 방법은 하나씩 직접 움직여 보는 것입니다.

```bash
F='mtime %y\nctime %z\natime %x\n'
printf 'Monthly bulletin.\n' > bulletin.txt ; stat --printf="$F" bulletin.txt
echo 'Open on Thursdays.' >> bulletin.txt   ; stat --printf="$F" bulletin.txt
chmod 640 bulletin.txt                      ; stat --printf="$F" bulletin.txt
cat bulletin.txt > /dev/null                ; stat --printf="$F" bulletin.txt
```

초 단위 변화를 쉽게 읽을 수 있도록 각 단계 사이에 `sleep 2`를 넣었습니다.

```text
mtime 2026-07-22 18:00:02.953754056 +0200   <- initial state
ctime 2026-07-22 18:00:02.953754056 +0200
atime 2026-07-22 18:00:02.953754056 +0200
mtime 2026-07-22 18:00:04.955903833 +0200   <- the CONTENT changed
ctime 2026-07-22 18:00:04.955903833 +0200
atime 2026-07-22 18:00:02.953754056 +0200
mtime 2026-07-22 18:00:04.955903833 +0200   <- the PERMISSIONS changed
ctime 2026-07-22 18:00:06.958053611 +0200
atime 2026-07-22 18:00:02.953754056 +0200
mtime 2026-07-22 18:00:04.955903833 +0200   <- the file was READ
ctime 2026-07-22 18:00:06.958053611 +0200
atime 2026-07-22 18:00:08.963203616 +0200
```

| 타임스탬프 | 값이 바뀌는 시점 | 위 실험에서 관찰된 변화 |
|---|---|---|
| `mtime` (Modify) | 파일 **내용**이 변경될 때 | 줄 추가 시 갱신됨, `chmod`에서는 변하지 않음 |
| `ctime` (Change) | 내용 **또는** 메타데이터가 변경될 때 | 줄 추가와 `chmod` 시 **모두** 갱신됨 |
| `atime` (Access) | 파일을 **읽을** 때 | `cat` 실행 시에만 갱신됨 |

`ls -l`이 기본으로 표시하는 시각은 `mtime`이며, 따라서 `ls -lt`도 `mtime` 기준으로 정렬합니다. 테스트 머신에서 확인해 보면 `chmod 775 catalogue`를 실행한 뒤에도 `ls -ltr`에서는 `catalogue`가 17:48 시각 그대로 제자리에 남지만, `ls -ltr --time=ctime`을 실행하면 17:50 시각으로 갱신되어 맨 아랫줄로 이동합니다.

> **`atime`은 읽기 시각을 정확히 추적하는 용도로 신뢰하기 어렵습니다.** 테스트 머신의 루트 파일 시스템은 `relatime` 옵션으로 마운트되어 있으며(`findmnt -no OPTIONS /` 출력이 `rw,relatime`), 이 모드에서는 기존 `atime`이 `mtime`보다 오래되었거나 마지막 갱신 후 24시간이 지났을 때만 커널이 `atime`을 기록합니다. `noatime` 옵션이 적용된 환경에서는 전혀 갱신되지 않습니다. 네 번째 시각인 `Birth`는 inode가 생성된 시각으로, 이를 저장하는 파일 시스템에서만 표시됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| `ls: cannot access 'x': No such file or directory` | 오타 또는 잘못된 현재 디렉터리 | `pwd` 확인 후 **Tab** 키로 자동 완성 |
| `bash: cd: x: Not a directory` | 디렉터리가 아닌 파일을 `cd`에 전달함 | `file x` 또는 `ls -ld x` |
| `bash: cd: x: Permission denied` | 해당 디렉터리에 진입(실행) 권한 부족 | `ls -ld x` |
| `ls: cannot open directory 'x': Permission denied` | `ls -ld x`는 되지만 읽기 권한이 부족함 | `ls -ld x` |
| `ls -l dir` 출력이 예상과 다름 | 디렉터리 자체가 아니라 내부 목록을 출력함 | `-d` 옵션 추가 |
| `tree: command not found` | `tree` 패키지가 설치되어 있지 않음 | `find . -type d` |
| `ls` 목록에서 파일이 보이지 않음 | 파일 이름이 점(`.`)으로 시작하는 숨김 파일임 | `ls -a` |
| `ls -lt`가 방금 실행한 `chmod`를 반영하지 않음 | `-t`는 `ctime`이 아니라 `mtime` 기준 정렬 | `stat <file>` |
| 확장자와 실제 파일 내용이 다름 | Linux에서는 확장자가 파일 형식을 보장하지 않음 | `file <file>` |
| `ls`가 한 줄에 하나씩 단일 열로 출력함 | 출력이 파이프나 파일로 전달되고 있음 | 정상 동작임 |

모든 시연 파일을 지우고 깔끔하게 정리하려면 절대 경로 명령 하나면 충분합니다.

```bash
cd ~
rm -rf /tmp/course-l1-navigate
```
