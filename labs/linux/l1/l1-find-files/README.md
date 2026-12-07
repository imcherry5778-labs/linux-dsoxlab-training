# 실습 — find로 파일 찾기

## 핵심 복습

[**find 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/find-files/) (영문)

`find <경로> <조건>`은 시작 지점부터 디렉터리 트리를 탐색하며 지정한 조건을 만족하는 항목만 골라냅니다. 주요 조건으로는 `-name`(이름 패턴), `-type`(항목 유형), `-size`(크기), `-perm`(권한 모드), `-mtime`(수정 시각), `-user`(소유자) 등이 있습니다. 조건을 연달아 적으면 논리 **AND**로 결합되며, 기본적으로 하위 디렉터리까지 재귀적으로 탐색합니다.

## 개념 및 실습 강의

아래 예제에서는 여러분이 직접 만드는 시연용 디렉터리 트리 `/srv/inventaire`와 사용자 `camille`을 대상으로 실습합니다. 실제 챌린지에서는 다른 경로, 다른 패턴, 다른 값을 요구합니다. 목표는 명령어 한 줄을 그대로 베끼는 것이 아니라 원리와 방법을 익히고, 무엇보다 `find`의 함정을 알아보는 눈을 기르는 것입니다.

여기에 수록된 모든 출력 결과는 `find (GNU findutils) 4.10.0`이 설치된 AlmaLinux 10 환경에서 직접 실행해 얻은 것입니다.

### 시연 환경 구성

실제 시스템 디렉터리를 뒤지며 배우는 것은 아무것도 이해하지 못하는 지름길입니다. 머신마다 결과가 다르고 권한 오류 메시지가 출력을 뒤덮기 때문입니다. 따라서 크기, 권한 모드, 소유자, 수정 시각을 정확히 알고 있는 시연용 트리를 직접 구성합니다.

```bash
sudo useradd -m camille
sudo mkdir -p /srv/inventaire/{rapports,sauvegardes/ancien,scripts,partage}

# 원하는 크기로 파일 내용 생성
sudo sh -c 'head -c 2500  /dev/zero | tr "\0" x > /srv/inventaire/rapports/ventes-2024.csv'
sudo sh -c 'head -c 1500  /dev/zero | tr "\0" v > /srv/inventaire/rapports/export-hebdo.csv'
sudo sh -c 'head -c 120   /dev/zero | tr "\0" y > /srv/inventaire/rapports/ventes-2025.csv'
sudo touch /srv/inventaire/rapports/brouillon.tmp
sudo sh -c 'head -c 30720 /dev/zero | tr "\0" z > /srv/inventaire/sauvegardes/base.sql.bak'
sudo sh -c 'head -c 5120  /dev/zero | tr "\0" w > /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak'
sudo sh -c 'printf "#!/bin/bash\necho collecte\n" > /srv/inventaire/scripts/collecte.sh'
sudo sh -c 'printf "#!/bin/bash\necho purge\n"    > /srv/inventaire/scripts/purge.sh'
sudo sh -c 'printf "ordre du jour\n"     > "/srv/inventaire/notes de reunion.txt"'
sudo sh -c 'printf "boite aux lettres\n" > /srv/inventaire/partage/depot.txt'
sudo ln -sfn /srv/inventaire/rapports /srv/inventaire/lien-rapports
```

다음으로 소유자와 권한 모드를 설정합니다.

```bash
sudo chown -R root:root /srv/inventaire
sudo chown camille:camille /srv/inventaire/sauvegardes/base.sql.bak \
                           /srv/inventaire/scripts/purge.sh

sudo chmod 0755 /srv/inventaire /srv/inventaire/rapports /srv/inventaire/sauvegardes \
                /srv/inventaire/sauvegardes/ancien /srv/inventaire/scripts /srv/inventaire/partage
sudo chmod 0644 /srv/inventaire/rapports/ventes-2024.csv \
                /srv/inventaire/rapports/export-hebdo.csv \
                /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
sudo chmod 0640 /srv/inventaire/rapports/ventes-2025.csv
sudo chmod 0660 /srv/inventaire/rapports/brouillon.tmp
sudo chmod 0400 /srv/inventaire/sauvegardes/base.sql.bak
sudo chmod 0755 /srv/inventaire/scripts/collecte.sh
sudo chmod 0700 /srv/inventaire/scripts/purge.sh
sudo chmod 0604 "/srv/inventaire/notes de reunion.txt"
sudo chmod 0666 /srv/inventaire/partage/depot.txt
```

마지막으로 수정 시각을 설정합니다. 어느 날 실습을 진행하더라도 `-mtime` 예제가 항상 같은 결과를 내도록 현재 시각을 기준으로 상대 계산합니다. `touch -d`는 임의의 날짜를 지정할 수 있으므로 시간이 지나기를 기다릴 필요가 없습니다.

```bash
sudo touch -d "$(date -d '2 hours ago'  '+%F %T')" /srv/inventaire/rapports/ventes-2025.csv
sudo touch -d "$(date -d '1 day ago'    '+%F %T')" /srv/inventaire/rapports/brouillon.tmp
sudo touch -d "$(date -d '2 days ago'   '+%F %T')" /srv/inventaire/scripts/purge.sh
sudo touch -d "$(date -d '3 days ago'   '+%F %T')" "/srv/inventaire/notes de reunion.txt"
sudo touch -d "$(date -d '4 days ago'   '+%F %T')" /srv/inventaire/rapports/ventes-2024.csv
sudo touch -d "$(date -d '5 days ago'   '+%F %T')" /srv/inventaire/partage/depot.txt
sudo touch -d "$(date -d '7 days ago 12 hours ago' '+%F %T')" /srv/inventaire/rapports/export-hebdo.csv
sudo touch -d "$(date -d '12 days ago'  '+%F %T')" /srv/inventaire/scripts/collecte.sh
sudo touch -d "$(date -d '51 days ago'  '+%F %T')" /srv/inventaire/sauvegardes/base.sql.bak
sudo touch -d "$(date -d '434 days ago' '+%F %T')" /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
```

생성된 파일 목록입니다. 바이트 단위 크기, 8진수 권한 모드, 소유자 순으로 표시됩니다.

```bash
find /srv/inventaire -type f -printf '%8s  %m  %-8u  %p\n' | sort -k4
```

```text
      14  604  root      /srv/inventaire/notes de reunion.txt
      18  666  root      /srv/inventaire/partage/depot.txt
       0  660  root      /srv/inventaire/rapports/brouillon.tmp
    1500  644  root      /srv/inventaire/rapports/export-hebdo.csv
    2500  644  root      /srv/inventaire/rapports/ventes-2024.csv
     120  640  root      /srv/inventaire/rapports/ventes-2025.csv
    5120  644  root      /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
   30720  400  camille   /srv/inventaire/sauvegardes/base.sql.bak
      26  755  root      /srv/inventaire/scripts/collecte.sh
      23  700  camille   /srv/inventaire/scripts/purge.sh
```

이 표를 눈앞에 두고 보세요. 이후에 나오는 모든 실행 결과를 이 표와 대조하며 검증할 수 있습니다.

### 시작 지점과 조건(술어)

아무 조건도 지정하지 않으면 `find`는 시작 지점 자신을 포함해 마주치는 모든 항목을 출력합니다.

```bash
find /srv/inventaire
```

```text
/srv/inventaire
/srv/inventaire/rapports
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/sauvegardes
/srv/inventaire/sauvegardes/ancien
/srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
/srv/inventaire/sauvegardes/base.sql.bak
/srv/inventaire/scripts
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
/srv/inventaire/partage
/srv/inventaire/partage/depot.txt
/srv/inventaire/notes de reunion.txt
/srv/inventaire/lien-rapports
```

이 짧은 출력 하나에서 두 가지를 알 수 있습니다. 첫째, 재귀 탐색이 자동으로 이루어집니다. `base-2023.sql.bak`은 두 단계 아래에 있는 파일입니다. 둘째, 출력 순서는 알파벳순이 **아닙니다**. 파일 시스템을 탐색하는 순서대로 나옵니다. 정렬된 목록이 필요하면 명시적으로 `| sort`로 파이프 연결하세요.

### 이름으로 검색하기: `-name`, `-iname`, `-path`

```bash
find /srv/inventaire -name '*.csv'
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
```

패턴을 감싸는 따옴표는 장식이 아닙니다. 따옴표가 없으면 `find`를 실행하기 **전에** 셸이 글로브(glob)를 확장해 버리며, 현재 디렉터리에 일치하는 파일이 둘 이상 있는 순간 명령이 실패합니다.

```bash
cd /srv/inventaire/rapports
find . -name *.csv
```

```text
find: paths must precede expression: `ventes-2024.csv'
find: possible unquoted pattern after predicate `-name'?
```

읽는 법만 알면 오류 메시지는 아주 명확합니다. `find`는 패턴 하나를 기대했는데 파일 이름 세 개를 전달받은 것입니다. 패턴은 언제나 따옴표로 감싸는 습관을 들이세요.

`-iname`은 대소문자를 구분하지 않고 동일하게 검색합니다.

```bash
find /srv/inventaire -iname '*.CSV'
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
```

고전적인 함정이 하나 있습니다. **`-name`은 경로의 마지막 구성 요소만 확인**하며, 파일로 이어지는 상위 디렉터리는 절대 보지 않습니다. 따라서 `/`가 포함된 패턴은 아무것도 일치시키지 못합니다.

```bash
find /srv/inventaire -name 'rapports/*'
```

```text
```

아무것도 출력되지 않지만 종료 코드는 `0`입니다. `find`가 실패한 것이 아니라 그저 일치하는 항목을 찾지 못했을 뿐입니다. 전체 경로를 기준으로 필터링하려면 `-path`를 사용해야 하며, 패턴이 경로 전체와 일치하도록 작성해야 합니다.

```bash
find /srv/inventaire -path '*/rapports/*.csv'
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
```

### 유형으로 필터링하기: `-type`

| 값 | 의미 |
|---|---|
| `f` | 일반 파일 |
| `d` | 디렉터리 |
| `l` | 심볼릭 링크 |

```bash
find /srv/inventaire -type d
```

```text
/srv/inventaire
/srv/inventaire/rapports
/srv/inventaire/sauvegardes
/srv/inventaire/sauvegardes/ancien
/srv/inventaire/scripts
/srv/inventaire/partage
```

```bash
find /srv/inventaire -type l
```

```text
/srv/inventaire/lien-rapports
```

심볼릭 링크는 `-type f` 결과에 나타나지 **않습니다**. 파일이 가득한 디렉터리를 가리키고 있더라도 링크 자체는 일반 파일이 아니기 때문입니다. 기본적으로 `find`는 링크를 따라 들어가지 않습니다. 시작 경로 **앞에** `-L` 옵션을 두면 링크를 따라가도록 강제할 수 있으며, 이 경우 같은 트리를 두 번 방문하게 됩니다.

```bash
find -L /srv/inventaire -name '*.csv'
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/lien-rapports/ventes-2024.csv
/srv/inventaire/lien-rapports/export-hebdo.csv
/srv/inventaire/lien-rapports/ventes-2025.csv
```

파일은 세 개인데 출력은 여섯 줄입니다. 실제 시스템에서 상위 디렉터리를 되돌아 가리키는 링크에 `-L`을 사용하면 `find`가 제자리를 맴돌다 결국 순환 참조(loop) 경고를 냅니다. 꼭 필요한 이유를 알고 있을 때만 사용하세요.

### 크기로 필터링하기: `-size`와 올림 규칙

접미사로 단위를 지정합니다.

| 접미사 | 단위 |
|---|---|
| `c` | 바이트 |
| `k` | KiB (1024바이트) |
| `M` | MiB |
| `G` | GiB |

접두사로 비교 방향을 지정합니다. `+`는 '초과(strictly more)', `-`는 '미만(strictly less)', 접두사가 없으면 '정확히 일치'를 뜻합니다.

```bash
find /srv/inventaire -type f -size +2000c -printf '%s %p\n'
```

```text
2500 /srv/inventaire/rapports/ventes-2024.csv
5120 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
30720 /srv/inventaire/sauvegardes/base.sql.bak
```

경계값은 **엄격하게** 적용됩니다. 크기가 2500바이트인 파일은 `-size +2500c` 조건을 만족하지 않습니다.

```bash
find /srv/inventaire -type f -size +2500c -printf '%s %p\n'
```

```text
5120 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
30720 /srv/inventaire/sauvegardes/base.sql.bak
```

`ventes-2024.csv`가 사라졌습니다. 접두사를 생략하면 정확히 같은 크기를 찾습니다.

```bash
find /srv/inventaire -type f -size 2500c -printf '%s %p\n'
```

```text
2500 /srv/inventaire/rapports/ventes-2024.csv
```

이제 누구나 한 번은 놀라는 함정이 나옵니다. **`c` 이외의 모든 단위에서 `find`는 비교하기 전에 파일 크기를 다음 블록 단위로 올림합니다**. 따라서 1바이트짜리 파일도 1 KiB 블록 1개이자 1 MiB 블록 1개로 계산됩니다. 결과는 다음과 같습니다.

```bash
find /srv/inventaire -type f -size -1M -printf '%s %p\n'
```

```text
0 /srv/inventaire/rapports/brouillon.tmp
```

열 개 중 아홉 개 파일이 1 MiB보다 작은데도 결과는 단 하나뿐입니다. '1 MiB 블록 1개 미만'은 곧 '0블록', 즉 빈 파일만 뜻하기 때문입니다. 1 MiB 미만의 파일을 찾으려면 `-size -1048576c`로 작성하거나 블록 단위 올림 기준을 감안해야 합니다.

같은 올림 규칙으로 다음 결과도 설명됩니다.

```bash
find /srv/inventaire -type f -size 3k -printf '%s %p\n'
```

```text
2500 /srv/inventaire/rapports/ventes-2024.csv
```

2500바이트는 2.44 KiB이며 올림하면 3블록이 됩니다. 그래서 이 파일은 `-size 2k`가 아니라 `-size 3k`에 일치합니다. **`c`만이 실제 크기를 그대로 비교하는 유일한 단위**이고, 나머지 모든 단위는 올림된 블록 개수를 비교한다는 규칙을 기억하세요.

빈 파일을 찾을 때는 `-size 0c`보다 `-empty`가 더 읽기 쉽고 결과도 똑같습니다.

```bash
find /srv/inventaire -type f -empty -printf '%s %p\n'
```

```text
0 /srv/inventaire/rapports/brouillon.tmp
```

### 날짜로 필터링하기: `-mtime`과 24시간 단위 구간

가장 흔히 오해받는 조건입니다. `-mtime n`은 달력상의 날짜가 아니라 **24시간 구간**을 기준으로 하며, 계산 시 소수점 이하는 버립니다. 즉, `find`는 파일이 수정된 지 지난 시간을 86400초로 나눈 뒤 정수 부분만 취합니다.

- `-mtime -7`: 버림한 경과 일수가 7 **미만**, 즉 7 × 24시간 이내에 수정된 파일
- `-mtime +7`: 버림한 경과 일수가 7 **초과**, 즉 최소 8 × 24시간 이전에 수정된 파일
- `-mtime 7`: 버림한 경과 일수가 7과 **일치**, 즉 7 × 24시간과 8 × 24시간 사이의 구간

실습 파일들과 각 파일의 경과 시간입니다.

```text
2025-05-14  base-2023.sql.bak   434 days
2026-06-01  base.sql.bak         51 days
2026-07-10  collecte.sh          12 days
2026-07-15  export-hebdo.csv      7 days and 12 hours
2026-07-17  depot.txt             5 days
2026-07-18  ventes-2024.csv       4 days
2026-07-19  notes de reunion.txt  3 days
2026-07-20  purge.sh              2 days
2026-07-21  brouillon.tmp         1 day
2026-07-22  ventes-2025.csv       2 hours
```

```bash
find /srv/inventaire -type f -mtime -7
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/scripts/purge.sh
/srv/inventaire/partage/depot.txt
/srv/inventaire/notes de reunion.txt
```

```bash
find /srv/inventaire -type f -mtime +7
```

```text
/srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
/srv/inventaire/sauvegardes/base.sql.bak
/srv/inventaire/scripts/collecte.sh
```

한쪽에 여섯 개, 다른 쪽에 세 개로 총 열 개 중 하나가 빠졌습니다. 수정된 지 7일 반이 지난 `export-hebdo.csv`는 `-mtime -7`에도, `-mtime +7`에도 속하지 않습니다. 두 조건 사이의 틈에 들어 있습니다.

```bash
find /srv/inventaire -type f -mtime 7
```

```text
/srv/inventaire/rapports/export-hebdo.csv
```

> 따라서 `-mtime -7`과 `-mtime +7`은 서로 보완 관계(여집합)가 **아닙니다**. '이번 주에 수정되지 않은 모든 파일'을 찾을 생각으로 `-mtime +7`을 적으면 어김없이 하루 치 파일이 통째로 누락됩니다. `-mtime -7`의 정확한 여집합을 원한다면 `-not -mtime -7`로 작성하세요.

일 단위 세분화로는 부족할 때 `-mmin`을 사용하면 분 단위로 계산합니다.

```bash
find /srv/inventaire -type f -mmin -180
```

```text
/srv/inventaire/rapports/ventes-2025.csv
```

또한 `-newer`는 기준 파일과 직접 비교하므로 날짜 계산을 할 필요가 없습니다.

```bash
find /srv/inventaire -type f -newer /srv/inventaire/rapports/ventes-2024.csv
```

```text
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/scripts/purge.sh
/srv/inventaire/notes de reunion.txt
```

기준 파일 자신은 제외됩니다. 엄격한 비교가 적용되기 때문입니다.

### 소유자로 필터링하기: `-user`, `-group`

```bash
find /srv/inventaire -user camille -printf '%u:%g  %p\n'
```

```text
camille:camille  /srv/inventaire/sauvegardes/base.sql.bak
camille:camille  /srv/inventaire/scripts/purge.sh
```

`-group`도 소유 그룹에 대해 같은 방식으로 동작합니다. 두 옵션 모두 이름뿐 아니라 숫자 UID나 GID도 받을 수 있어, 계정이 방금 삭제된 상황에서 유용합니다. UID가 1002인 `zoe` 계정이 있는 테스트 디렉터리를 예로 들어 보겠습니다.

```bash
find /srv/verif -user 1002 -printf '%u %p\n'
```

```text
zoe /srv/verif/a.txt
```

계정을 삭제하면 파일은 소유자 없는 고아(orphaned) 상태가 되어 해당 UID에 대응하는 이름이 더 이상 존재하지 않습니다. 이런 파일을 다시 찾아내는 옵션이 `-nouser`와 `-nogroup`이며, 계정을 정리한 뒤에는 반드시 한 번 실행해 볼 만한 검색입니다.

```bash
sudo userdel -r zoe
find /srv/verif -nouser -printf '%U:%G %p\n'
```

```text
1002:1002 /srv/verif/a.txt
```

### 권한으로 필터링하기: `-perm`의 세 가지 형식

명령어 이름만 아는 것과 실제로 다룰 줄 아는 것의 차이가 여기서 갈립니다. `-perm`에는 의미가 완전히 다른 세 가지 표기 형식이 있습니다.

| 형식 | 의미 |
|---|---|
| `-perm 644` | 권한 모드가 **정확히** 644임 |
| `-perm -644` | 644의 비트가 **모두** 설정되어 있으며 나머지 비트는 무관함 |
| `-perm /644` | 644의 비트 중 **하나라도** 설정되어 있음 |

시연용 트리에서 정확한 일치부터 확인해 보겠습니다.

```bash
find /srv/inventaire -type f -perm 644 -printf '%m %p\n'
```

```text
644 /srv/inventaire/rapports/ventes-2024.csv
644 /srv/inventaire/rapports/export-hebdo.csv
644 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
```

하이픈(`-`) 하나가 결과를 완전히 바꿉니다.

```bash
find /srv/inventaire -type f -perm -644 -printf '%m %p\n'
```

```text
644 /srv/inventaire/rapports/ventes-2024.csv
644 /srv/inventaire/rapports/export-hebdo.csv
644 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
755 /srv/inventaire/scripts/collecte.sh
666 /srv/inventaire/partage/depot.txt
```

`755`와 `666`이 결과에 포함됩니다. 두 모드 모두 소유자 `rw`, 그룹 `r`, 기타 사용자 `r` 비트를 갖추고 거기에 다른 비트가 추가된 형태이기 때문입니다. 반면 `604`는 그룹의 `r` 비트가 빠져 있으므로 제외됩니다.

슬래시(`/`)는 'OR(또는)' 조건입니다.

```bash
find /srv/inventaire -type f -perm /044 -printf '%m %p\n'
```

```text
644 /srv/inventaire/rapports/ventes-2024.csv
644 /srv/inventaire/rapports/export-hebdo.csv
640 /srv/inventaire/rapports/ventes-2025.csv
660 /srv/inventaire/rapports/brouillon.tmp
644 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
755 /srv/inventaire/scripts/collecte.sh
666 /srv/inventaire/partage/depot.txt
604 /srv/inventaire/notes de reunion.txt
```

`/044`는 '그룹 **또는** 기타 사용자가 읽을 수 있는 파일'을 뜻합니다. `640`은 그룹 권한으로, `604`는 기타 사용자 권한으로 조건을 통과합니다. 소유자 외에는 아무도 읽을 수 없는 `400`과 `700`만 제외됩니다. 같은 값을 정확 일치 모드로 주면 당연히 아무것도 나오지 않습니다. 정확히 `044` 권한을 가진 파일이 없기 때문입니다.

```bash
find /srv/inventaire -type f -perm 044 -printf '%m %p\n'
```

```text
```

> 보안 감사에서는 아홉 비트가 모두 일치해야 하는 정확 일치 모드가 필요한 경우가 매우 드뭅니다. 보안 위험을 찾을 때는 `-perm -` 또는 `-perm /`를 사용하세요. 정확 일치 모드는 특정 요구사항을 엄격히 검증할 때만 사용합니다.

시험은 물론 실무에서도 자주 쓰이는 대표적인 감사 사례 두 가지를 살펴보겠습니다. 먼저 누구나 쓸 수 있는 파일(world-writable)을 찾는 명령입니다.

```bash
find /srv/inventaire -type f -perm -002 -printf '%m %p\n'
```

```text
666 /srv/inventaire/partage/depot.txt
```

다음은 SUID 바이너리 검색입니다. 소유자 권한으로 실행되므로 반드시 파악해 두어야 합니다. 여기서는 실제 시스템을 읽기 전용으로 조회합니다.

```bash
find /usr/bin -type f -perm -4000
```

```text
/usr/bin/umount
/usr/bin/mount
/usr/bin/chfn
/usr/bin/chage
/usr/bin/gpasswd
/usr/bin/newgrp
/usr/bin/passwd
/usr/bin/chsh
/usr/bin/crontab
/usr/bin/su
/usr/bin/pkexec
/usr/bin/sudo
```

`-perm`은 `chmod`의 기호 표기법도 지원하며, 이쪽이 더 읽기 쉬운 경우가 많습니다. `-perm -u=x`는 소유자가 실행 가능한 파일을, `-perm -g=w`는 그룹이 쓸 수 있는 파일을 찾습니다.

```bash
find /srv/inventaire -type f -perm -g=w -printf '%m %p\n'
```

```text
660 /srv/inventaire/rapports/brouillon.tmp
666 /srv/inventaire/partage/depot.txt
```

### 조건 결합하기

조건 두 개를 나란히 적으면 암묵적인 AND로 연결됩니다.

```bash
find /srv/inventaire -type f -name '*.bak' -size +10k -printf '%s %p\n'
```

```text
30720 /srv/inventaire/sauvegardes/base.sql.bak
```

OR 조건은 `-o`로 적으며, 이때 괄호가 필요하고 괄호는 셸에 해석되지 않도록 백슬래시로 이스케이프해야 합니다. 괄호를 빼먹으면 연산자 우선순위가 의도와 다르게 작동합니다. AND가 우선순위가 높기 때문에 `-type f -name '*.csv' -o -name '*.sh'`는 '(일반 파일 AND 이름이 `.csv`로 끝남) OR 이름이 `.sh`로 끝남'으로 해석되어 두 번째 항에는 `-type f` 필터가 적용되지 않습니다. 트리에 `archives.sh`라는 디렉터리가 있다고 가정해 보겠습니다.

```bash
find /srv/inventaire -type f -name '*.csv' -o -name '*.sh'
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/sauvegardes/archives.sh
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
```

`archives.sh` 디렉터리가 슬그머니 끼어들었습니다. 괄호를 넣으면 사라집니다.

```bash
find /srv/inventaire -type f \( -name '*.csv' -o -name '*.sh' \)
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
```

부정(NOT)은 `-not` 또는 `!`로 작성합니다.

```bash
find /srv/inventaire -type f -not -name '*.csv'
```

```text
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
/srv/inventaire/sauvegardes/base.sql.bak
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
/srv/inventaire/partage/depot.txt
/srv/inventaire/notes de reunion.txt
```

### 탐색 깊이 제한과 오류 메시지 숨기기

`-maxdepth`는 최대 탐색 깊이를 제한하고, `-mindepth`는 최소 탐색 깊이를 설정합니다. 깊이 1은 시작 지점의 직속 항목을 의미합니다.

```bash
find /srv/inventaire -maxdepth 1 -type f
```

```text
/srv/inventaire/notes de reunion.txt
```

이 두 옵션은 **전역**(global) 옵션입니다. 명령줄 어디에 적든 효과는 같지만, 테스트 조건 뒤에 적으면 `find`가 경고를 출력합니다. 대화형 터미널에서 실행해 보면 다음과 같습니다.

```bash
find /srv/inventaire -type f -maxdepth 1
```

```text
find: warning: you have specified the global option -maxdepth after the argument -type, but global options are not positional, i.e., -maxdepth affects tests specified before it as well as those specified after it.  Please specify global options before other arguments.
/srv/inventaire/notes de reunion.txt
```

결과는 올바르게 나오고 경고 메시지만 다릅니다. 참고로 이 경고는 표준 입력이 터미널일 때만 나타납니다. 스크립트 안에서는 아무 경고도 내지 않아 실수를 알아채기 어렵습니다. 전역 옵션은 원칙적으로 항상 맨 앞에 작성하세요.

하위 트리 전체를 아예 탐색에서 제외하려면 `-prune`이 알맞은 도구입니다. 정석 구문이 다소 낯설어 보이지만, '해당 경로이면 가지치기(제외)하고, **그렇지 않으면** 나머지 조건을 만족하는 항목을 출력'한다고 읽으면 됩니다.

```bash
find /srv/inventaire -path /srv/inventaire/sauvegardes -prune -o -type f -print
```

```text
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
/srv/inventaire/partage/depot.txt
/srv/inventaire/notes de reunion.txt
```

여기서 마지막 `-print`는 필수입니다. 표현식에 명시적인 동작(action)이 하나라도 등장하면 `find`는 더 이상 암묵적 출력을 자동으로 덧붙이지 않기 때문입니다.

마지막으로 오류 처리입니다. 비특권 계정으로 시스템 트리를 탐색하면 `find`가 표준 오류로 `Permission denied` 메시지를 쏟아내어 검색 결과와 뒤섞입니다.

```bash
find /etc -name 'shadow'
```

```text
find: ‘/etc/pki/rsyslog’: Permission denied
find: ‘/etc/credstore’: Permission denied
find: ‘/etc/credstore.encrypted’: Permission denied
find: ‘/etc/audit/plugins.d’: Permission denied
/etc/shadow
```

이 오류 줄들은 2번 채널(표준 오류)로 나가므로 검색 결과는 건드리지 않고 깔끔하게 버릴 수 있습니다.

```bash
find /etc -name 'shadow' 2>/dev/null
```

```text
/etc/shadow
```

### 검색 결과에 작업 수행하기

`-exec`는 일치하는 항목마다 명령을 실행하며, `{}`가 찾은 경로로 치환됩니다. 이때 끝을 맺는 종료 기호에 따라 동작이 크게 달라집니다.

`\;`를 쓰면 파일 하나당 명령을 한 번씩 실행합니다.

```bash
sudo find /srv/inventaire -type f -name '*.csv' -exec wc -c {} \;
```

```text
2500 /srv/inventaire/rapports/ventes-2024.csv
1500 /srv/inventaire/rapports/export-hebdo.csv
120 /srv/inventaire/rapports/ventes-2025.csv
```

`+`를 쓰면 경로들을 모아서 한 번에 전달합니다.

```bash
sudo find /srv/inventaire -type f -name '*.csv' -exec wc -c {} +
```

```text
2500 /srv/inventaire/rapports/ventes-2024.csv
1500 /srv/inventaire/rapports/export-hebdo.csv
 120 /srv/inventaire/rapports/ventes-2025.csv
4120 total
```

`total` 줄 하나만 봐도 `wc`가 단 한 번 실행되었다는 사실이 증명됩니다. 실행된 프로세스의 PID를 출력해 보면 차이가 훨씬 뚜렷하게 보입니다.

```bash
find /srv/inventaire -type f -name '*.csv' -exec sh -c 'echo pid=$$' \;
```

```text
pid=12334
pid=12335
pid=12336
```

```bash
find /srv/inventaire -type f -name '*.csv' -exec sh -c 'echo pid=$$' sh {} +
```

```text
pid=12338
```

프로세스 세 개 대 한 개입니다. 파일이 세 개일 때는 대수롭지 않지만 오만 개가 되면 몇 초와 몇 분의 차이로 벌어집니다. 명령어가 여러 인자를 받을 수 있다면 가급적 `+`를 사용하세요. 인자를 하나만 받거나 `{}`가 명령줄 끝이 아닌 중간에 들어가야 할 때만 `\;`를 쓰면 됩니다.

남은 문제는 공백이 포함된 파일 이름입니다. 누구나 살면서 한 번쯤 써 보는 단순한 반복문은 파일 이름을 조각조각 쪼개 버립니다.

```bash
for f in $(find /srv/inventaire -maxdepth 1 -type f); do echo "[$f]"; done
```

```text
[/srv/inventaire/notes]
[de]
[reunion.txt]
```

파일은 하나인데 존재하지 않는 '경로' 세 개가 생겼습니다. 해결책은 개행 문자 대신 널(null) 바이트로 결과를 구분하는 `-print0`과, 이를 제대로 읽어 들이는 `xargs -0`을 함께 사용하는 것입니다.

```bash
find /srv/inventaire -maxdepth 1 -type f -print0 | xargs -0 -I{} echo "[{}]"
```

```text
[/srv/inventaire/notes de reunion.txt]
```

`-exec`에는 이런 결함이 없습니다. 셸이 경로를 다시 해석하지 않고 직접 인자로 전달하기 때문입니다. `-exec`를 선호해야 하는 또 하나의 이유입니다.

마지막으로 두 가지 출력 동작을 살펴보겠습니다. `-printf`는 원하는 형식으로 출력 줄을 구성합니다(`%s`는 크기, `%m`은 8진수 권한 모드, `%u`는 소유자, `%p`는 경로, `%TY-%Tm-%Td`는 수정 날짜).

```bash
find /srv/inventaire -type f -printf '%8s  %TY-%Tm-%Td  %m  %-8u  %p\n' | sort -k5
```

```text
      14  2026-07-19  604  root      /srv/inventaire/notes de reunion.txt
      18  2026-07-17  666  root      /srv/inventaire/partage/depot.txt
       0  2026-07-21  660  root      /srv/inventaire/rapports/brouillon.tmp
    1500  2026-07-15  644  root      /srv/inventaire/rapports/export-hebdo.csv
    2500  2026-07-18  644  root      /srv/inventaire/rapports/ventes-2024.csv
     120  2026-07-22  640  root      /srv/inventaire/rapports/ventes-2025.csv
    5120  2025-05-14  644  root      /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
   30720  2026-06-01  400  camille   /srv/inventaire/sauvegardes/base.sql.bak
      26  2026-07-10  755  root      /srv/inventaire/scripts/collecte.sh
      23  2026-07-20  700  camille   /srv/inventaire/scripts/purge.sh
```

그리고 `-ls`는 외부 명령을 거치지 않고 곧바로 상세 목록을 출력합니다.

```bash
find /srv/inventaire -type f -name '*.bak' -ls
```

```text
  8590673      8 -rw-r--r--   1 root     root         5120 May 14  2025 /srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
   379150     32 -r--------   1 camille  camille     30720 Jun  1 13:40 /srv/inventaire/sauvegardes/base.sql.bak
```

앞의 두 열은 아이노드(inode) 번호와 디스크에서 실제로 차지하는 블록 수로, `ls -l`에서는 볼 수 없는 정보입니다.

### 안전 수칙을 지켜 삭제하기

> 이 절의 명령어들은 파일을 삭제합니다. 반드시 버려도 되는 테스트 트리에서만 실행하고, `/`나 시스템 디렉터리에서는 절대 실행하지 마세요. 절대 원칙은 먼저 검색 조건만으로 목록을 확인하고, 결과를 눈으로 읽은 뒤에야 비로소 삭제 동작을 붙이는 것입니다.

테스트용 샌드박스를 만듭니다.

```bash
mkdir -p /tmp/bac/sous
touch /tmp/bac/a.tmp /tmp/bac/facture.pdf /tmp/bac/sous/b.tmp
```

먼저 검색 결과만 확인합니다.

```bash
find /tmp/bac -type f -name '*.tmp'
```

```text
/tmp/bac/sous/b.tmp
/tmp/bac/a.tmp
```

목록이 예상과 일치하므로 `-delete`를 추가합니다.

```bash
find /tmp/bac -type f -name '*.tmp' -delete
find /tmp/bac
```

```text
/tmp/bac
/tmp/bac/sous
/tmp/bac/facture.pdf
```

`-exec rm {} +`도 정확히 똑같이 동작하며 `-delete`를 사용할 수 없는 환경에서 유용합니다. 똑같은 두 번째 샌드박스에서 확인해 보겠습니다.

```bash
mkdir -p /tmp/bac3/sous
touch /tmp/bac3/a.tmp /tmp/bac3/facture.pdf /tmp/bac3/sous/b.tmp
find /tmp/bac3 -type f -name '*.tmp' -exec rm {} +
find /tmp/bac3
```

```text
/tmp/bac3
/tmp/bac3/sous
/tmp/bac3/facture.pdf
```

이제 사고 사례를 보겠습니다. `-delete`는 필터가 아니라 **동작**(action)이며, `find`는 표현식을 왼쪽에서 오른쪽으로 평가합니다. `-delete`를 이름 조건 앞에 두면 탐색 중 마주치는 모든 항목, 즉 트리 전체에 그대로 적용됩니다.

```bash
mkdir -p /tmp/bac2/sous
touch /tmp/bac2/a.tmp /tmp/bac2/facture.pdf /tmp/bac2/sous/b.tmp
find /tmp/bac2 -delete -name '*.tmp'
find /tmp/bac2
```

```text
find: ‘/tmp/bac2’: No such file or directory
```

시작 디렉터리 자체는 물론 아무 잘못도 없는 `facture.pdf`까지 모든 내용물이 삭제되었습니다. 문제를 일으킨 명령은 오류도 내지 않습니다. 그저 입력받은 대로 실행했을 뿐입니다. **`-delete`는 항상 맨 마지막**, 즉 모든 필터 뒤에 놓아야 한다는 점을 기억하세요.

조금이라도 확신이 서지 않을 때는 `-ok`를 사용하세요. `-exec`와 같지만 작업을 수행하기 전에 파일마다 확인을 묻습니다.

### `locate`: 인덱스를 이용한 빠르지만 시차가 있는 검색

`find`는 호출할 때마다 디스크를 직접 뒤집니다. 반면 `locate`는 미리 만들어 둔 데이터베이스를 조회하므로 비교할 수 없을 만큼 빠르지만, 최신성 면에서는 그만큼 덜 신뢰할 수 있습니다.

```bash
sudo dnf install -y plocate
sudo updatedb
locate inventaire
```

```text
/srv/inventaire
/srv/inventaire/lien-rapports
/srv/inventaire/notes de reunion.txt
/srv/inventaire/partage
/srv/inventaire/rapports
/srv/inventaire/sauvegardes
/srv/inventaire/scripts
/srv/inventaire/partage/depot.txt
/srv/inventaire/rapports/brouillon.tmp
/srv/inventaire/rapports/export-hebdo.csv
/srv/inventaire/rapports/ventes-2024.csv
/srv/inventaire/rapports/ventes-2025.csv
/srv/inventaire/sauvegardes/ancien
/srv/inventaire/sauvegardes/base.sql.bak
/srv/inventaire/sauvegardes/ancien/base-2023.sql.bak
/srv/inventaire/scripts/collecte.sh
/srv/inventaire/scripts/purge.sh
```

`locate`는 파일과 디렉터리를 가리지 않고 나열하며, 파일 이름뿐 아니라 전체 경로 어디에든 패턴이 포함되면 일치시킵니다.

이 단점은 단 세 줄로 증명할 수 있습니다. 파일을 하나 만든 뒤 두 도구로 찾아보겠습니다.

```bash
sudo touch /srv/inventaire/rapports/tout-neuf.csv
locate tout-neuf.csv          # 반환 코드 1, 출력 없음
find /srv/inventaire -name 'tout-neuf.csv'
```

```text
/srv/inventaire/rapports/tout-neuf.csv
```

`locate`는 아무것도 찾지 못하지만 `find`는 즉시 찾아냅니다. `sudo updatedb`를 실행하고 나서야 `locate`도 파일을 찾습니다. 인덱스는 systemd 타이머가 하루에 한 번 다시 빌드할 뿐 실시간으로 갱신되지 않습니다.

```bash
systemctl cat plocate-updatedb.timer
```

```text
# /usr/lib/systemd/system/plocate-updatedb.timer
[Unit]
Description=Update the plocate database daily

[Timer]
OnCalendar=daily
RandomizedDelaySec=1h
AccuracySec=6h
Persistent=true
```

**최신 상태가 중요하다면 답은 오직 `find`뿐입니다**. `locate -i`는 `-iname`과 마찬가지로 대소문자를 무시합니다.

> 연계 가이드에서는 RHEL 및 파생 배포판에 `mlocate`를 설치하라고 안내합니다. 그러나 AlmaLinux 10에는 해당 패키지가 더 이상 존재하지 않으며, `dnf info mlocate`는 `No matching Packages to list`를 반환합니다. 대신 `baseos` 리포지토리에서 `plocate`가 제공되며, `dnf provides '*/bin/locate'`로 이를 확인할 수 있습니다.

### `grep`: 파일 내용 검색과 `find`와의 결합

`find`와 `locate`가 파일 **이름**을 찾는다면, `grep`은 파일 내부의 **텍스트**를 찾습니다. `-r`은 재귀 검색, `-n`은 줄 번호 표시, `-i`는 대소문자 무시, `-l`은 일치하는 파일 이름만 출력, `-v`는 선택 반전 옵션입니다.

두 도구는 궁합이 매우 좋습니다. `find`가 `grep`은 알 수 없는 시스템 기준(크기, 수정 시각, 권한 모드, 소유자)으로 대상을 추려내면, `grep`이 내용으로 최종 판별합니다.

```bash
sudo find /srv/inventaire -type f -name '*.sh' -exec grep -Hn 'echo' {} +
```

```text
/srv/inventaire/scripts/collecte.sh:2:echo collecte
/srv/inventaire/scripts/purge.sh:2:echo purge
```

`-H`는 파일 이름을 강제로 출력합니다. `grep`은 인자를 하나만 받으면 파일 이름을 생략하는데, `-exec ... \;`와 함께 쓸 때 이 현상이 발생해 출력이 모호해지므로 `-H`가 유용합니다.

### 상황별 명령어 선택

| 필요한 작업 | 명령어 |
|---|---|
| 이름으로 확실하고 최신 상태의 결과 찾기 | `find /경로 -name '패턴'` |
| 이름으로 즉시 결과 찾기 | `locate 패턴` |
| 크기, 유형, 날짜, 권한 모드, 소유자로 필터링 | `-size`, `-type`, `-mtime`, `-perm`, `-user`를 사용한 `find` |
| 파일 안의 텍스트 검색 | `grep '패턴' 파일` |
| 디렉터리 트리 전체의 텍스트 검색 | `grep -r '패턴' /경로/` |
| 시스템 조건과 파일 내용 조건을 함께 검색 | `find … -exec grep -Hn '패턴' {} +` |

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `paths must precede expression` | 글로브를 따옴표로 감싸지 않아 셸이 먼저 확장함 |
| 파일이 있는데도 아무것도 출력되지 않음 | `/`가 포함된 패턴을 `-name`에 전달함: `-path` 사용 |
| `-size -1M`에서 예상한 파일이 누락됨 | 블록 단위 올림 때문: `c`를 사용해 바이트 단위로 지정 |
| `-mtime +N`에서 예상한 파일이 누락됨 | `+N`도 `-N`도 아닌 `-mtime N` 구간에 속해 있음 |
| `-perm` 결과가 거의 나오지 않음 | 정확 일치 모드를 지정함: `-perm -mode` 시도 |
| `-perm` 결과가 거의 전부 나옴 | `-perm /mode`는 비트 하나만 맞아도 통과: `-perm -mode` 시도 |
| `-type f`가 무시되는 것처럼 보임 | 괄호 없이 `-o`를 써서 표현식이 둘로 갈라짐 |
| `Permission denied`가 화면을 뒤덮음 | 오류 채널 리다이렉션 필요: `2>/dev/null` |
| `warning: … global option -maxdepth after the argument` | `-maxdepth`를 테스트 조건보다 앞에 작성 |
| 공백이 있는 파일 이름이 여러 항목으로 쪼개짐 | `$(find …)` 출력을 셸이 다시 분리함: `-print0`과 `xargs -0` 또는 `-exec` 사용 |
| 심볼릭 링크가 `-type f`에 나타나지 않음 | 정상 동작임: `-type l` 사용, 링크를 따라가려면 `-L` 사용 |
| `find … -prune`이 아무것도 출력하지 않음 | `-o` 뒤에 마지막 `-print`가 빠짐 |
| `locate`가 방금 만든 파일을 찾지 못함 | 인덱스가 오래됨: `sudo updatedb` 실행 또는 `find` 사용 |
| 결과가 너무 많이 나옴 | 시작 지점을 좁히거나 `-maxdepth` 추가 |

모든 시연 환경을 정리하고 머신을 원래 상태로 되돌리려면 다음 명령을 실행하세요.

```bash
sudo rm -rf /srv/inventaire /srv/verif /tmp/bac /tmp/bac2 /tmp/bac3
sudo userdel -r camille
sudo dnf remove -y plocate      # 시연을 위해 설치한 경우에만 실행
```
