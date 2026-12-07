# 실습 — 절대 경로와 상대 경로

## 핵심 복습

[**Linux의 절대 경로와 상대 경로**](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/absolute-relative-paths/) (영문)

파일을 다루는 모든 명령어는 먼저 그 파일이 어디에 있는지 알아야 합니다. **절대** 경로는 `/`로 시작합니다. 루트에서 출발하므로 어느 위치에서 입력하든 항상 같은 위치를 가리킵니다. **상대** 경로는 `/`로 시작하지 않습니다. 셸이 `pwd`로 표시되는 현재 디렉터리를 기준으로 경로를 해석합니다. 여기에 `.`(현재 위치), `..`(상위 디렉터리), `~`(홈 디렉터리), `-`(이전 디렉터리, `cd` 전용) 네 가지 표기법이 경로 작성을 보완합니다.

## 개념 및 실습 강의

아래 예제에서는 직접 만들고 실습이 끝나면 삭제할 작은 디렉터리 트리인 `/tmp/cours-l1-paths`에서 작업합니다. 실제 챌린지에서는 다른 디렉터리와 다른 파일을 다룹니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 경로를 읽고 작성하는 법을 익히는 것입니다.

아래에 수록된 모든 출력 결과는 `GNU bash, version 5.2.21(1)-release`와 `realpath (GNU coreutils) 9.4` 환경에서 직접 실행해 얻은 것입니다.

### 시연 환경 구성

먼저 디렉터리 트리를 구성하세요. 이 절의 명령어는 모두 일반 계정이 쓸 수 있는 `/tmp` 아래에서 실행되므로 `sudo`가 필요하지 않습니다.

```bash
mkdir -p /tmp/cours-l1-paths/atelier/notes
mkdir -p /tmp/cours-l1-paths/atelier/outils
mkdir -p /tmp/cours-l1-paths/atelier/archives/2019
echo 'Memo du mardi.' > /tmp/cours-l1-paths/atelier/notes/memo.txt
echo 'Bilan 2019.'    > /tmp/cours-l1-paths/atelier/archives/2019/bilan.md
find /tmp/cours-l1-paths | sort
```

```text
/tmp/cours-l1-paths
/tmp/cours-l1-paths/atelier
/tmp/cours-l1-paths/atelier/archives
/tmp/cours-l1-paths/atelier/archives/2019
/tmp/cours-l1-paths/atelier/archives/2019/bilan.md
/tmp/cours-l1-paths/atelier/notes
/tmp/cours-l1-paths/atelier/notes/memo.txt
/tmp/cours-l1-paths/atelier/outils
```

이 출력의 모든 줄은 `/`로 시작하는 절대 경로입니다.

### 절대 경로와 상대 경로: 직접 확인하는 차이

상대 경로는 어느 위치에서 입력했는지 알지 못하면 아무 의미가 없습니다. 따라서 완전히 같은 명령어라도 서로 다른 두 디렉터리에서 실행하면 결과가 달라집니다. 직접 확인해 보겠습니다.

```bash
cd /tmp/cours-l1-paths/atelier/notes
pwd
cat memo.txt
cd /tmp/cours-l1-paths/atelier/outils
pwd
cat memo.txt
```

```text
/tmp/cours-l1-paths/atelier/notes
Memo du mardi.
/tmp/cours-l1-paths/atelier/outils
cat: memo.txt: No such file or directory
```

파일은 움직이지 않았고 명령어도 한 글자도 바뀌지 않았습니다. 바뀐 것은 오직 `pwd`뿐이지만, 그것만으로 명령이 실패합니다.

반면 절대 경로는 현재 위치에 전혀 영향을 받지 않습니다. 심지어 루트 디렉터리에서도 마찬가지입니다.

```bash
cd /
pwd
cat /tmp/cours-l1-paths/atelier/notes/memo.txt
```

```text
/
Memo du mardi.
```

### `..`, 상위 디렉터리

`..`은 한 단계 위로 올라갑니다. 필요한 만큼 연속으로 이어 쓸 수 있고, 올라간 뒤 같은 경로 안에서 다시 아래로 내려갈 수도 있습니다. 각 `cd` 뒤에 `pwd`를 실행해 어디에 도착했는지 확인해 보겠습니다.

```bash
cd /tmp/cours-l1-paths/atelier/notes
pwd
cd ..
pwd
cd ..
pwd
```

```text
/tmp/cours-l1-paths/atelier/notes
/tmp/cours-l1-paths/atelier
/tmp/cours-l1-paths
```

명령어 하나로 위로 올라갔다가 다른 분기로 바로 내려갈 수도 있습니다.

```bash
cd /tmp/cours-l1-paths/atelier/notes
cd ../archives/2019
pwd
```

```text
/tmp/cours-l1-paths/atelier/archives/2019
```

`../archives/2019`는 왼쪽에서 오른쪽으로 읽으세요. `atelier`로 올라간 다음 `archives`로 내려가고, 다시 `2019`로 들어간다는 뜻입니다. 두 지점 사이의 상대 경로를 작성할 때 정확히 이 방식으로 생각하면 됩니다.

알아 두어야 할 예외가 하나 있습니다. **루트에는 상위 디렉터리가 없습니다.** `/`에서 `cd ..`을 실행해도 오류가 발생하지 않으며 이동하지도 않습니다.

```bash
cd /
pwd
cd ..
pwd
```

```text
/
/
```

### `.`, `~`, `-`

`.`은 현재 디렉터리를 가리킵니다. 가장 흔한 쓰임새는 "이 파일을 여기로 복사"할 때 대상 위치로 지정하는 것입니다.

```bash
cd /tmp/cours-l1-paths/atelier/notes
pwd
cp /tmp/cours-l1-paths/atelier/archives/2019/bilan.md .
ls
```

```text
/tmp/cours-l1-paths/atelier/notes
bilan.md
memo.txt
```

`~`는 현재 어느 위치에 있든 홈 디렉터리로 치환됩니다. `$HOME` 변수와 같은 값입니다.

```bash
cd /tmp/cours-l1-paths/atelier/outils
echo "$HOME"
cd ~
pwd
```

```text
/home/student
/home/student
```

이 출력을 생성한 머신의 사용자 계정은 `student`입니다. 실습 중인 머신에서는 `pwd`가 본인 계정의 홈 디렉터리를 출력합니다.

하이픈 `-`은 직전에 방문했던 디렉터리로 되돌려 주며, `cd -`는 이동하면서 목적지 디렉터리를 함께 화면에 출력합니다.

```bash
cd /tmp/cours-l1-paths/atelier/archives
pwd
cd /tmp/cours-l1-paths/atelier/outils
pwd
cd -
pwd
```

```text
/tmp/cours-l1-paths/atelier/archives
/tmp/cours-l1-paths/atelier/outils
/tmp/cours-l1-paths/atelier/archives
/tmp/cours-l1-paths/atelier/archives
```

세 번째 줄은 `cd -` 자체가 출력한 것이고, 네 번째 줄은 그다음에 실행한 `pwd`가 출력한 것입니다. 둘 다 정확히 같은 디렉터리입니다.

### `./script`와 `script`는 같은 명령어가 아닙니다

`.`이 장식이 아니라 반드시 필요한 유일한 경우입니다. 스크립트를 하나 만들어 두 가지 방식으로 실행해 보겠습니다.

```bash
printf '#!/bin/bash\necho "script lance depuis $(pwd)"\n' \
  > /tmp/cours-l1-paths/atelier/outils/bonjour.sh
chmod +x /tmp/cours-l1-paths/atelier/outils/bonjour.sh
cd /tmp/cours-l1-paths/atelier/outils
./bonjour.sh
bonjour.sh
```

```text
script lance depuis /tmp/cours-l1-paths/atelier/outils
bash: bonjour.sh: command not found
```

`./bonjour.sh`는 경로이므로 셸이 해당 파일을 바로 엽니다. 반면 접두사가 없는 `bonjour.sh`는 **명령어 이름**으로 해석됩니다. 셸은 이를 `PATH`에 등록된 디렉터리들에서 찾는데, 현재 디렉터리는 거기에 포함되어 있지 않습니다. 직접 확인해 보세요. 아래 검색은 아무 줄도 반환하지 않으며, `grep`의 종료 코드 1은 "일치하는 항목 없음"을 뜻합니다.

```bash
echo "$PATH" | tr ':' '\n' | grep -x '\.'
echo "code retour = $?"
```

```text
code retour = 1
```

> **의도된 설계입니다.** 만약 현재 디렉터리가 `PATH`에 들어 있다면, 지나가는 디렉터리에 누군가 `ls`라는 이름의 파일을 놓아두었을 때 진짜 `ls` 대신 그 파일이 실행될 수 있습니다. `./`를 필수로 요구하는 이유는 실행 의도를 명시적으로 드러내기 위함입니다.

이 스크립트는 `pwd`를 출력합니다. `/tmp/cours-l1-paths/atelier/notes`에서 절대 경로로 호출한 뒤 다시 `/tmp`에서 호출하면, 처음에는 `script lance depuis /tmp/cours-l1-paths/atelier/notes`를, 다음에는 `script lance depuis /tmp`를 출력합니다. 따라서 스크립트 안에 상대 경로를 적어 두면 호출 위치에 따라 서로 다른 두 위치로 해석됩니다. 연계 가이드에서 스크립트 내부에 절대 경로를 사용하라고 권고하는 이유가 바로 여기에 있습니다.

### 실제 위치 확인하기: `pwd -P`와 `realpath`

심볼릭 링크를 하나 만들고 그 안으로 들어가 보겠습니다.

```bash
ln -s atelier/notes /tmp/cours-l1-paths/raccourci
cd /tmp/cours-l1-paths/raccourci
pwd
pwd -P
```

```text
/tmp/cours-l1-paths/raccourci
/tmp/cours-l1-paths/atelier/notes
```

`pwd`는 사용자가 이동해 온 **논리** 경로를 출력합니다. `pwd -P`는 링크를 모두 해석한 **물리** 경로를 출력합니다. 링크를 거치지 않았다면 두 결과는 동일하지만, 여기서는 서로 갈라집니다.

이로 인해 발생하는 직접적인 결과이자 대표적인 함정이 있습니다. `cd ..`은 논리 경로를 따릅니다.

```bash
cd ..
pwd
```

```text
/tmp/cours-l1-paths
```

실제 디렉터리의 상위 디렉터리가 아니라 **링크**의 상위 디렉터리로 올라가게 됩니다. 물리 경로 기준으로 이동하려면 `cd -P /tmp/cours-l1-paths/raccourci`로 들어가세요. 그러면 이어지는 `cd ..`이 `/tmp/cours-l1-paths/atelier`로 이동합니다.

`realpath`는 머릿속으로 하던 계산의 정반대 작업을 수행합니다. 현재 디렉터리를 반영해 상대 경로를 절대 경로로 변환합니다.

```bash
cd /tmp/cours-l1-paths/atelier/notes
realpath memo.txt
cd /tmp/cours-l1-paths/atelier/outils
realpath memo.txt
```

```text
/tmp/cours-l1-paths/atelier/notes/memo.txt
/tmp/cours-l1-paths/atelier/outils/memo.txt
```

같은 인자에 대해 두 개의 서로 다른 결과가 나왔습니다. 이것이 바로 상대 경로의 정의입니다. 참고로 두 번째 결과는 실제로 존재하지 않는 파일에 대한 것이지만, `realpath`는 대상을 요구하지 않고 경로만 계산하므로 그대로 결과를 출력합니다. 존재하지 않는 경로를 거부하게 하려면 `-e` 옵션을 추가하세요(`realpath -e memo.txt`를 실행하면 `realpath: memo.txt: No such file or directory` 메시지와 종료 코드 1을 반환합니다).

`readlink -f`도 같은 결과를 주며 심볼릭 링크까지 해석하는 반면, `realpath -s`는 링크를 해석하지 않습니다.

```bash
cd /tmp/cours-l1-paths
readlink -f raccourci
realpath -s raccourci
```

```text
/tmp/cours-l1-paths/atelier/notes
/tmp/cours-l1-paths/raccourci
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| 상대 경로에서 `cat: file: No such file or directory` 발생 | 생각한 디렉터리에 있지 않음 | `pwd`로 확인 후 절대 경로로 재시도 |
| 절대 경로에서 `cat: /path/…: No such file or directory` 발생 | 경로 오타 | **Tab** 자동 완성 활용 또는 상위 디렉터리 `ls` 확인 |
| 로컬 스크립트에서 `bash: command: command not found` 발생 | 현재 디렉터리가 `PATH`에 포함되지 않음 | 앞에 `./`를 붙여 실행 |
| `bash: ./script.sh: Permission denied` 발생 | 스크립트에 실행 권한 없음 | `ls -l script.sh` 확인 후 `chmod +x script.sh` 실행 |
| `bash: cd: notes/memo.txt: Not a directory` 발생 | `cd`에 파일 경로 전달 | 대상에 `ls -ld` 실행 |
| `pwd`와 `pwd -P`의 출력이 다름 | 심볼릭 링크를 거쳐 이동함 | 의심되는 링크에 `ls -l` 실행 |
| 스크립트에서 `~`가 해석되지 않음 | 물결표가 따옴표 안에 들어감 | `$HOME` 사용 |

실습 내용을 모두 지우고 처음부터 다시 시작하려면 절대 경로 한 줄이면 충분합니다.

```bash
cd ~
rm -rf /tmp/cours-l1-paths
```
