# 실습 — cut, sort, uniq, sed, awk

## 핵심 복습

[**텍스트 필터링 및 변환 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/filter-text/) (영문)

`cut -d<sep> -f<N>`은 구분자로 나뉜 파일에서 N번째 열을 추출합니다. `sort`는 줄을 정렬하며(`-n`은 숫자 기준 정렬, `-u`는 정렬과 동시에 중복 제거), `uniq -c`는 **연속된** 중복 횟수를 세므로 반드시 이미 정렬된 입력을 받아야 합니다. `tr`은 표준 입력의 문자를 변환하거나 삭제하고, `wc`는 개수를 측정하며, `sed 's/pattern/replacement/g'`은 스트림의 문자열을 치환합니다. `awk -F<sep>`은 필드 단위로 데이터를 처리하고 계산까지 수행할 수 있습니다. 이 도구들은 모두 파이프로 연결해 조합할 수 있으며, 어느 것도 원본 파일을 직접 수정하지 않습니다.

추가 연계 가이드(영문): [정렬과 집계](https://www.stephane-robert.info/en/docs/linux/operate/sort-uniq-wc/),
[sed](https://www.stephane-robert.info/en/docs/linux/operate/sed/), [awk](https://www.stephane-robert.info/en/docs/linux/operate/awk/).

## 개념 및 실습 강의

아래 예제에서는 콜론(`:`)으로 필드가 구분된 가상의 장애 처리 기록 파일을 다룹니다. 실제 챌린지에서는 다른 파일, 다른 구분자, 다른 열, 다른 계산을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 도구를 연결하는 흐름을 익히는 것입니다.

아래에 제시한 모든 출력 결과는 GNU coreutils 9.4, GNU sed 4.9, GNU Awk 5.2.1이 설치된 Ubuntu 24.04 환경에서 생성했습니다. 예제 파일 전체를 그대로 제공하므로 각 명령어를 직접 실행해 동일한 출력 결과를 확인해 볼 수 있습니다.

### 시연 환경 구성

```bash
mkdir -p /tmp/demo-texte && cd /tmp/demo-texte
cat > interventions.txt <<'EOF'
2026-03-02:reseau:Adrien:35
2026-03-02:stockage:elodie:120
2026-03-03:sauvegarde:bruno:9
2026-03-03:sauvegarde:Adrien:10
2026-03-04:messagerie:Zoe:5
2026-03-04:stockage:elodie:12
2026-03-05:reseau:Émile:90

2026-03-05:reseau:bruno:10
2026-03-06:messagerie:adrien:15
2026-03-07:stockage:Émile:60
2026-03-08:reseau:elodie:120
2026-03-08:sauvegarde:elodie:20
2026-03-09:reseau:Adrien:5

2026-03-10:messagerie:bruno:9
2026-03-11:reseau:Zoe:30
2026-03-12:stockage:adrien:9
2026-03-13:reseau:bruno:12
2026-03-14:sauvegarde:Zoe:35
EOF
```

파일 형식은 `date:service:agent:minutes`입니다. 중간의 빈 줄 두 개는 의도적으로 넣었습니다. 실제 내보내기(export) 파일에는 항상 빈 줄이 섞여 있으며, 이를 잊으면 집계 결과에 그대로 끼어듭니다.

```bash
wc -l interventions.txt      # 빈 줄을 포함한 전체 줄 수
grep -c . interventions.txt  # 실제로 내용이 있는 줄 수
```

```text
20 interventions.txt
18
```

`wc -l`은 내용을 따지지 않고 줄바꿈 개수를 셉니다. 반면 `grep -c .`은 문자가 하나 이상 들어 있는 줄만 남깁니다. 두 값의 차이인 2줄이 바로 빈 줄입니다.

### `cut`으로 열 잘라내기

`cut`에는 두 가지가 필요합니다. 구분자(`-d`)와 추출할 필드 번호(`-f`)입니다.

```bash
cut -d: -f2 interventions.txt | head -8
```

```text
reseau
stockage
sauvegarde
sauvegarde
messagerie
stockage
reseau

```

빈 줄도 아무 문제 없이 그대로 통과합니다. `cut`은 필터링하는 도구가 아니라 잘라내기만 하는 도구이기 때문입니다. 여러 필드를 지정할 때는 목록(`-f2,4`)이나 범위(`-f3-`은 "3번 필드부터 끝까지"라는 뜻)를 사용하며, `cut`은 출력에도 같은 구분자를 그대로 사용합니다.

```bash
cut -d: -f2,4 interventions.txt | head -4
```

```text
reseau:35
stockage:120
sauvegarde:9
sauvegarde:10
```

### 정렬과 중복 제거, 그리고 사전순 정렬의 함정

`sort -u`는 한 번에 정렬과 중복 제거를 함께 처리합니다. 서비스 열에 적용해 보겠습니다.

```bash
cut -d: -f2 interventions.txt | sort -u
```

```text

messagerie
reseau
sauvegarde
stockage
```

결과의 첫 번째 줄이 비어 있습니다. `sort`에게 빈 줄은 다른 값과 똑같은 하나의 값으로 취급됩니다. 빈 줄을 걸러내려면 파이프 중간에 `grep .`을 넣으세요.

이어서 첫 번째 함정이 등장합니다. 옵션을 주지 않으면 `sort`는 값을 **텍스트**로 비교합니다.

```bash
cut -d: -f4 interventions.txt | grep . | sort -u  | tr '\n' ' '   # 텍스트 기준
cut -d: -f4 interventions.txt | grep . | sort -nu | tr '\n' ' '   # 숫자 기준
```

```text
10 12 120 15 20 30 35 5 60 9 90
5 9 10 12 15 20 30 35 60 90 120
```

문자 `1`이 문자 `9`보다 앞에 오기 때문에 `10`이 `9`보다 먼저 정렬됩니다. 열에 숫자가 들어 있다면 `-n`은 선택 사항이 아니라 필수 옵션입니다. 구분자 `-t`와 필드 지정 `-k`를 사용해 파일 전체를 특정 열 기준으로 정렬할 때도 같은 함정에 빠집니다. `sort -t: -k4 -rn`은 120분짜리 작업을 제대로 맨 위에 올리지만, `sort -t: -k4 -r`은 `90`을 맨 앞에 둡니다.

덜 알려져 있지만 주의해야 할 두 번째 함정은 **로케일이 정렬 순서를 바꾼다는 점**입니다. 정렬은 `LC_COLLATE`(여기서는 `fr_FR.UTF-8`)를 따르며, 이 로케일은 대소문자와 악센트 문자를 사전처럼 정렬합니다. 반면 `LC_ALL=C`는 바이트 순서를 강제합니다.

```bash
cut -d: -f3 interventions.txt | grep . | sort -u          # fr_FR.UTF-8
```

```text
adrien
Adrien
bruno
elodie
Émile
Zoe
```

```bash
cut -d: -f3 interventions.txt | grep . | LC_ALL=C sort -u # ASCII 바이트 순서
```

```text
Adrien
Zoe
adrien
bruno
elodie
Émile
```

같은 여섯 개의 값이지만 순서가 달라집니다. `C` 로케일에서는 모든 대문자가 모든 소문자보다 앞에 오며, `Émile`은 UTF-8 바이트 값이 ASCII 문자보다 크므로 맨 뒤에 놓입니다. 출력을 기대 결과와 비교하는 스크립트나, 동일한 순서로 정렬된 두 파일을 요구하는 `comm` 명령을 실행하기 전에는 양쪽 모두 `LC_ALL=C`를 지정하세요. 참고로 두 순서 모두에서 `Adrien`과 `adrien`은 여전히 서로 다른 값으로 남습니다. `sort -u`는 사람이 아니라 문자열을 비교하기 때문입니다(대소문자를 무시하려면 `sort -uf`를 사용합니다).

### `uniq -c`로 빈도 세기, 그리고 정렬이 필수인 이유

`uniq`는 **직전 줄만** 확인합니다. 따라서 정렬되지 않은 데이터에서는 서로 맞닿아 있는 줄만 묶어 줍니다.

```bash
cut -d: -f2 interventions.txt | uniq -c | head -8
```

```text
      1 reseau
      1 stockage
      2 sauvegarde     ← the only two identical neighbouring lines
      1 messagerie
      1 stockage
      1 reseau
      1
      1 reseau
```

`reseau`는 서로 떨어져 있어 각각 1건씩 따로 집계된 반면, 바로 이어져 있던 두 개의 `sauvegarde`는 하나로 합쳐졌습니다. 이것이 `uniq`의 동작 원리를 보여 주는 증거입니다. `uniq`는 과거 내용을 기억하지 않고 오직 인접한 줄만 비교합니다. 따라서 미리 정렬해 같은 값들이 서로 이웃하게 만들어 주면 됩니다.

```bash
cut -d: -f2 interventions.txt | sort | uniq -c
```

```text
      2
      3 messagerie
      7 reseau
      4 sauvegarde
      4 stockage
```

이제 집계가 정확해졌고, 빈 줄 두 개도 별도의 카운터와 함께 그대로 드러납니다. 숫자 앞의 들여쓰기 폭이 일정해 보이는 것은 정상입니다. `uniq -c`는 가장 큰 숫자의 폭에 맞춰 정렬합니다.

### 실무에서 매일 쓰는 완성형 파이프라인

여기에 내림차순 숫자 정렬을 한 번 더 붙인 뒤, `head`로 상위 순위만 추려 보겠습니다.

```bash
cut -d: -f2 interventions.txt | grep . | sort | uniq -c | sort -rn | head -3
```

```text
      7 reseau
      4 stockage
      4 sauvegarde
```

파이프라인의 각 단계는 딱 한 가지 역할만 수행합니다. `cut`은 열을 추출하고, `grep .`은 빈 줄을 버리며, `sort`는 같은 값을 인접하게 모으고, `uniq -c`는 빈도를 셉니다. 이어서 `sort -rn`이 빈도가 높은 순서대로 정렬하고, `head -3`이 상위 3개만 잘라냅니다. 여기서 필드 번호만 `-f3`으로 바꾸면 같은 한 줄로 담당자별 순위를 뽑아낼 수 있습니다(`4 elodie`, `4 bruno`, `3 Zoe`, `3 Adrien`, `2 Émile`, `2 adrien`).

마지막 단계에는 자주 쓰는 변형이 두 가지 더 있습니다. 하위 순위가 궁금할 때는 `tail`을 사용하고, "고유 값이 몇 개인가?"를 알고 싶을 때는 `wc -l`을 사용합니다. 여기서는 `... | sort -u | wc -l`로 변형하면 `6`을 반환합니다.

### `cut`만으로 부족할 때: `tr`, `sed`, `awk`

`cut -d' '`는 공백 **한 칸**을 기준으로 자릅니다. 그래서 여러 개의 공백으로 열을 맞춘 텍스트에서는 빈 필드를 반환합니다.

```bash
printf '%-12s %6s %s\n' serveur-01 12 reseau serveur-2 4 stockage \
  > charges.txt
cut -d' ' -f2 charges.txt | cat -A   # cat -A로 빈 줄 확인
```

```text
$
$
```

```bash
awk '{print $2}' charges.txt         # 구분자: 연속된 공백
```

```text
12
4
```

`cut`은 아무것도 찾지 못하고 빈 줄 두 개를 반환했지만, `awk`는 한 번에 원하는 값을 가져왔습니다. `awk`의 기본 구분자가 "하나 이상의 연속된 공백"이기 때문입니다. 또 다른 방법은 먼저 `tr -s`(squeeze)로 연속된 공백을 공백 한 칸으로 압축해 정규화하는 것입니다.

```bash
tr -s ' ' < charges.txt | cut -d' ' -f2
```

```text
12
4
```

`tr`은 구분자를 문자 단위로 바꾸는 데도 쓰이며, `sed`는 치환 기능으로 같은 작업을 수행합니다. 이때 `sed`의 `g` 플래그는 장식이 아니라 꼭 필요한 옵션입니다.

```bash
sed 's/:/|/' interventions.txt | head -2      # g 플래그 없음
```

```text
2026-03-02|reseau:Adrien:35
2026-03-02|stockage:elodie:120
```

```bash
sed 's/:/|/g' interventions.txt | head -2     # g 플래그 있음
tr ':' '|' < interventions.txt | head -2      # 같은 결과, 다른 도구
```

```text
2026-03-02|reseau|Adrien|35
2026-03-02|stockage|elodie|120
```

마지막으로 필드 값을 가지고 **계산**해야 하는 순간부터는 `cut`의 역할이 끝나고 `awk`가 바통을 넘겨받습니다. `-F`로 구분자를 지정하고 변수에 값을 누적한 뒤, 마지막 줄까지 읽고 나면 `END` 블록이 실행됩니다.

```bash
awk -F: '{total += $4} END {print total}' interventions.txt
awk -F: 'NF {m[$2] += $4} END {for (s in m) print m[s], s}' \
    interventions.txt | sort -rn
```

```text
606
302 reseau
201 stockage
74 sauvegarde
29 messagerie
```

`NF` 조건은 필드가 0개인 빈 줄을 걸러내는 안전장치입니다. 그리고 `awk`는 배열 키의 출력 순서를 보장하지 않으므로 마지막에 다시 `sort`를 통과시킵니다.

### 문제 해결 (트러블슈팅)

| 문제 | 추정 원인 | 해결 방법 |
|---|---|---|
| `uniq -c`가 전부 `1`로만 집계함 | 입력이 정렬되지 않아 같은 값이 떨어져 있음 | `uniq` 앞에 `sort` 삽입 |
| `10`이 `9`보다 먼저 정렬됨 | 기본값이 사전순 정렬임 | `-n` 추가 (버전 번호는 `-V`) |
| `cut`이 빈 필드를 반환함 | 구분자가 없거나 공백이 여러 칸임 | `cat -A`로 확인 후 `tr -s ' '`로 정규화하거나 `awk` 사용 |
| 결과에 빈 줄이 섞여 나옴 | 원본 파일에 빈 줄이 들어 있음 | 파이프에 `grep .` 필터 추가 |
| 머신마다 정렬 순서가 달라짐 | `LC_COLLATE` 설정이 다름 | 양쪽 모두 `LC_ALL=C sort` 접두사 사용 |
| `sort -u` 후에도 거의 같은 값이 남음 | 대소문자가 다름 | `-f` 추가: `sort -uf` |
| `sed`가 한 줄에 한 번만 치환함 | `g` 플래그 누락 | `s/pattern/replacement/g` 사용 |
| `tr`이 아무것도 출력하지 않음 | `tr`은 파일명을 인자로 직접 받지 않음 | `< file` 리다이렉션 또는 파이프로 입력 전달 |
| `awk` 합계가 `0`으로 나옴 | 구분자 지정 오류로 잘못된 필드를 읽음 | `awk -F: '{print $4}'`로 대상 필드 확인 |
