# 실습 — grep과 정규표현식

## 핵심 복습

[**기초 정규표현식 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/regex-basics/) (영문)

`grep PATTERN file` 명령은 패턴과 일치하는 줄만 남깁니다. 정규표현식을 사용하면 패턴을 정교하게 지정할 수 있습니다. `^`와 `$`는 줄의 시작과 끝을 고정하는 앵커이며, `[0-9]`는 문자 클래스, `-E`는 확장 정규표현식(ERE) 활성화, `-v`는 필터 반전, `-o`는 일치한 텍스트만 출력, `-c`는 줄 내용 대신 일치한 줄 수를 세어 출력하는 옵션입니다.

## 개념 및 실습 강의

아래 예제에서는 직접 구성할 머신 인벤토리(`parc.csv`)와 실습 로그(`notes.txt`)를 대상으로 작업합니다. 실제 챌린지에서는 완전히 다른 파일, 다른 필드, 다른 질문을 다루게 됩니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 방법을 익히는 것입니다.

여기에 수록된 모든 출력 결과는 **GNU grep 3.11**과 `en_US.UTF-8` 로캘이 설정된 AlmaLinux 10.2 VM에서 직접 실행해 얻은 것입니다. 로캘 설정에 따라 결과가 달라지는 현상은 뒤에서 별도의 절로 자세히 다룹니다.

### 시연 환경 구성

`/var/log`를 무작정 뒤지는 대신 직접 시연 환경을 구성하세요. 이렇게 하면 경계 사례(edge case)를 원하는 대로 통제할 수 있고 출력 결과도 매번 재현할 수 있습니다.

```bash
mkdir -p ~/atelier-grep/config && cd ~/atelier-grep

{
  printf '# parc de demonstration - atelier grep\n'
  printf 'nom;service;port;version;etat\n'
  printf 'web-01;frontal;8080;1.2.3;actif\n'
  printf 'web-02;frontal;8080;1.10.0;ARRETE\n'
  printf 'db-01;base;5432;15.4;actif \n'
  printf 'cache-01;cache;6379;7.2;Actif\n'
  printf '\tproxy-01;frontal;3128;3.5;actif\n'
  printf '\n'
  printf 'bastion-01;acces;22;9.6;maintenance\n'
  printf 'export-nuit;sauvegarde;2049;4.0;actif\n'
  printf 'supervision;metrologie;9090;2.51;arrêté\n'
} > parc.csv

{
  printf 'Journal de l atelier\n'
  printf '\n'
  printf '2026-07-22 [INFO] [web-01] redemarrage planifie puis controle du redemarrage\n'
  printf '2026-07-22 [WARN] [db-01] sauvegarde de /etc/proxy.conf effectuee\n'
  printf '2026-07-22 [INFO] [proxy-01] fichier proxyXconf ignore par erreur\n'
  printf '2026-07-22 [ERREUR] [cache-01] le modele proxy-conf.tpl reste a jour\n'
  printf 'Le café de la salle est prêt, CAFÉ en majuscules aussi.\n'
  printf '\tcette ligne commence par une tabulation\n'
} > notes.txt

printf 'timeout=30\nupstream=web-01\n' > config/proxy.conf
printf 'timeout=15\nworkers=4\n'       > config/web.conf
ln -s config lien-config
```

이 파일에는 의도적으로 여섯 가지 함정이 심어져 있습니다. 주석 줄, 헤더 줄, **빈** 줄, **탭**으로 들여쓴 줄, 눈에 보이지 않는 **줄 끝 공백**이 붙은 줄, 그리고 세 가지 대소문자 표기와 악센트 문자가 섞인 상태 값입니다. `cat -A`를 실행하면 이 숨겨진 문자들이 드러납니다(`$`는 줄 끝을, `^I`는 탭을 표시합니다).

```bash
cat -A parc.csv
```

```text
# parc de demonstration - atelier grep$
nom;service;port;version;etat$
web-01;frontal;8080;1.2.3;actif$
web-02;frontal;8080;1.10.0;ARRETE$
db-01;base;5432;15.4;actif $
cache-01;cache;6379;7.2;Actif$
^Iproxy-01;frontal;3128;3.5;actif$
$
bastion-01;acces;22;9.6;maintenance$
export-nuit;sauvegarde;2049;4.0;actif$
supervision;metrologie;9090;2.51;arrM-CM-*tM-CM-)$
```

5번 줄을 잘 기억해 두세요. 단어 뒤에 공백이 하나 붙은 `actif $`입니다. 곧 중요한 역할을 하게 됩니다.

### 리터럴 패턴 검색하기

가장 단순한 경우부터 살펴보겠습니다. `-n`은 각 결과 앞에 줄 번호를 붙이고, `-i`는 대소문자를 구분하지 않습니다.

```bash
grep -n actif parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
5:db-01;base;5432;15.4;actif 
7:	proxy-01;frontal;3128;3.5;actif
10:export-nuit;sauvegarde;2049;4.0;actif
```

파일에는 실행 중인 서비스를 나타내는 줄이 다섯 개인데 네 줄만 출력되었습니다. `cache-01`에 `Actif`라고 적혀 있기 때문입니다. `grep`은 기본적으로 대소문자를 구분합니다.

```bash
grep -in actif parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
5:db-01;base;5432;15.4;actif 
6:cache-01;cache;6379;7.2;Actif
7:	proxy-01;frontal;3128;3.5;actif
10:export-nuit;sauvegarde;2049;4.0;actif
```

기억해 두어야 할 습관이 있습니다. 검색 결과가 예상보다 적게 나왔다면 데이터가 없다고 단정 짓기 전에 먼저 `-i` 옵션을 붙여 다시 실행해 보세요.

### `^`와 `$` 앵커로 위치 고정하기

앵커는 문자를 소비하지 않고 일치가 발생해야 할 **위치**만 고정합니다. `^`는 줄의 시작, `$`는 줄의 끝을 가리킵니다.

```bash
grep -n "^web" parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
4:web-02;frontal;8080;1.10.0;ARRETE
```

앵커를 붙이면 줄의 다른 위치에 `web`이 포함된 항목은 모두 제외됩니다. 앵커 없이 세 파일 전체로 검색 범위를 넓히면 인벤토리 항목이 아닌 줄들까지 함께 잡힙니다.

```bash
grep -n web parc.csv notes.txt config/proxy.conf
```

```text
parc.csv:3:web-01;frontal;8080;1.2.3;actif
parc.csv:4:web-02;frontal;8080;1.10.0;ARRETE
notes.txt:3:2026-07-22 [INFO] [web-01] redemarrage planifie puis controle du redemarrage
config/proxy.conf:2:upstream=web-01
```

`grep`에 여러 파일을 넘기면 각 줄 앞에 파일 이름이 접두사로 붙습니다. `-h`는 이 파일 이름 접두사를 제거하고, `-H`는 파일이 하나일 때도 파일 이름을 강제로 표시합니다.

두 앵커를 나란히 붙인 `^$`는 빈 줄을 의미합니다.

```bash
grep -n "^$" parc.csv
```

```text
8:
```

이제 함정을 살펴보겠습니다. **줄의 끝**에 기록된 상태가 `actif`인 머신을 찾아 보겠습니다.

```bash
grep -n "actif$" parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
7:	proxy-01;frontal;3128;3.5;actif
10:export-nuit;sauvegarde;2049;4.0;actif
```

5번 줄이 사라졌습니다. 단순 패턴 `grep actif`에서는 잡혔던 줄이 `$` 앵커를 붙이자 누락되었습니다. 이 줄의 맨 끝에 공백이 하나 들어 있어 `actif`가 마지막 문자가 아니기 때문입니다. 이런 종류의 문제는 화면에서 눈에 띄지 않으므로 가장 먼저 다음 진단 명령을 실행합니다.

```bash
grep -n actif parc.csv | cat -A
```

```text
3:web-01;frontal;8080;1.2.3;actif$
5:db-01;base;5432;15.4;actif $
7:^Iproxy-01;frontal;3128;3.5;actif$
10:export-nuit;sauvegarde;2049;4.0;actif$
```

해결책은 줄 끝의 공백 문자를 허용하는 것입니다.

```bash
grep -nE "actif[[:blank:]]*$" parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
5:db-01;base;5432;15.4;actif 
7:	proxy-01;frontal;3128;3.5;actif
10:export-nuit;sauvegarde;2049;4.0;actif
```

같은 함정은 줄의 시작 부분에도 존재합니다. 7번 줄은 탭 문자로 시작하므로 `^proxy`로는 아무것도 찾지 못합니다.

```bash
grep -n "^proxy" parc.csv ; echo "code=$?"
```

```text
code=1
```

```bash
grep -nE "^[[:blank:]]*proxy" parc.csv
```

```text
7:	proxy-01;frontal;3128;3.5;actif
```

`[[:blank:]]`는 스페이스와 탭을 모두 포함하지만, `" "`만으로는 탭을 잡지 못합니다.

### 마침표, 문자 클래스, 이스케이프

`.`은 **임의의 한 문자**와 일치합니다. 매우 편리하지만 원치 않는 항목까지 잡아들이는 가장 흔한 함정이기도 합니다. 로그에서 `proxy.conf` 파일을 언급하는 줄을 찾아 보겠습니다.

```bash
grep -n "proxy.conf" notes.txt
```

```text
4:2026-07-22 [WARN] [db-01] sauvegarde de /etc/proxy.conf effectuee
5:2026-07-22 [INFO] [proxy-01] fichier proxyXconf ignore par erreur
6:2026-07-22 [ERREUR] [cache-01] le modele proxy-conf.tpl reste a jour
```

세 줄이 출력되었지만 그중 두 줄은 찾으려던 파일과 무관합니다. `.`이 `X`와 `-`까지 일치시켜 버렸기 때문입니다. **리터럴** 마침표를 찾으려면 반드시 이스케이프해야 합니다.

```bash
grep -n "proxy\.conf" notes.txt
```

```text
4:2026-07-22 [WARN] [db-01] sauvegarde de /etc/proxy.conf effectuee
```

문자 클래스 `[...]`는 대괄호 안에 나열된 문자 중 **단 한 글자**와 일치합니다. POSIX 문자 클래스는 배포판에 관계없이 이식성이 뛰어납니다.

| 클래스 | 동등한 표현 | 용도 |
|---|---|---|
| `[[:digit:]]` | `[0-9]` | 숫자 |
| `[[:alpha:]]` | `[a-zA-Z]` | 알파벳 문자 |
| `[[:alnum:]]` | `[a-zA-Z0-9]` | 알파벳과 숫자 |
| `[[:blank:]]` | 스페이스와 탭 | 수평 공백 |
| `[[:space:]]` | `[ \t\n]` | 모든 공백 문자 |
| `[[:upper:]]` / `[[:lower:]]` | `[A-Z]` / `[a-z]` | 대문자 / 소문자 |

**대괄호 안의 첫 번째 위치**에 놓인 `^`는 "다음 문자를 제외한 모든 문자"를 뜻합니다. 예를 들어 `[^;]`는 세미콜론이 아닌 임의의 한 문자와 일치합니다. 패턴 맨 앞에서 줄의 시작을 가리키는 `^` 앵커와 혼동하지 마세요.

```bash
grep -nE "^[[:alpha:]]+;" parc.csv
```

```text
2:nom;service;port;version;etat
11:supervision;metrologie;9090;2.51;arrêté
```

첫 번째 필드가 오직 알파벳으로만 구성된 줄은 두 줄뿐이며, 나머지 줄은 모두 숫자나 하이픈을 포함하고 있습니다.

마지막으로, 악센트가 붙은 문자도 엄연히 별개의 문자이므로 자동으로 유추되지 않습니다.

```bash
grep -n "arrete" parc.csv ; echo "code=$?"
```

```text
code=1
```

```bash
grep -n "arr.t." parc.csv
```

```text
11:supervision;metrologie;9090;2.51;arrêté
```

악센트를 뺀 패턴으로는 11번 줄이 존재하는데도 아무것도 찾지 못합니다. 덧붙여 `.`이 `ê`와 `é`에 제대로 일치했다는 점에 주목하세요. UTF-8 로캘에서 `.`은 바이트가 아니라 **문자** 단위로 셉니다. 이 내용은 아래에서 다시 자세히 다루겠습니다.

### BRE 대 ERE: `-E` 옵션이 바꾸는 것

`grep`은 두 가지 정규표현식 방언(dialect)을 지원합니다.

| 방언 | 활성화 방법 | 수량자, 선택(OR), 그룹화 |
|---|---|---|
| **BRE** (기본) | `grep` 기본값 | **이스케이프 필요**: `\+` `\?` `\{n,m\}`, 수직선, `\(\)` |
| **ERE** (확장) | `grep -E` | **그대로 작성**: `+` `?` `{n,m}`, 수직선, `()` |

위와 아래의 표에서는 수직선이라고 풀어서 표기했습니다. 이는 "또는"을 의미하는 선택(alternation) 문자인 `|`을 가리킵니다.

두 줄이면 차이를 확인할 수 있습니다. 중지되었거나 **또는** 유지보수 중인 머신을 찾아 보겠습니다.

```bash
grep -n "ARRETE|maintenance" parc.csv ; echo "code=$?"
```

```text
code=1
```

결과도 없고 오류 메시지도 없습니다. BRE에서 `|`는 선택 기호가 아니므로 `grep`이 문자 그대로 `ARRETE|maintenance`를 찾았기 때문입니다. 조용히 결과를 놓치는 거짓 음성(false negative)이야말로 가장 까다로운 상황입니다. 올바른 표기법은 다음 두 가지입니다.

```bash
grep -n "ARRETE\|maintenance" parc.csv    # BRE, 이스케이프 사용
grep -nE "ARRETE|maintenance" parc.csv    # ERE, 더 읽기 쉬움
```

```text
4:web-02;frontal;8080;1.10.0;ARRETE
9:bastion-01;acces;22;9.6;maintenance
```

`+`에서도 똑같은 일이 벌어집니다.

```bash
grep -n "web-0[0-9]+" parc.csv ; echo "code=$?"
```

```text
code=1
```

BRE에서 `+`는 일반 문자로 취급되므로, 이 패턴은 숫자 뒤에 문자 그대로 `+`가 오는 문자열을 찾으려 했습니다. 알파벳, 하이픈, 숫자 순서로 이루어진 이름을 찾아 동일한 목록을 반환하는 올바른 두 가지 형식은 다음과 같습니다.

```bash
grep -n  "^[a-z]\+-[0-9]\+" parc.csv   # BRE
grep -nE "^[a-z]+-[0-9]+"   parc.csv   # ERE
```

```text
3:web-01;frontal;8080;1.2.3;actif
4:web-02;frontal;8080;1.10.0;ARRETE
5:db-01;base;5432;15.4;actif 
6:cache-01;cache;6379;7.2;Actif
9:bastion-01;acces;22;9.6;maintenance
```

반복 횟수를 제한하는 수량자도 같은 규칙을 따릅니다. ERE에서는 `{n,m}`, BRE에서는 `\{n,m\}`으로 씁니다. 아래 두 명령은 모두 네 자리 포트 번호를 찾아 완전히 같은 결과를 출력합니다.

```bash
grep -nE ";[0-9]{4};" parc.csv
grep -n  ";[0-9]\{4\};" parc.csv
```

```text
3:web-01;frontal;8080;1.2.3;actif
4:web-02;frontal;8080;1.10.0;ARRETE
5:db-01;base;5432;15.4;actif 
6:cache-01;cache;6379;7.2;Actif
7:	proxy-01;frontal;3128;3.5;actif
10:export-nuit;sauvegarde;2049;4.0;actif
11:supervision;metrologie;9090;2.51;arrêté
```

`bastion-01`은 제외되었습니다. 포트가 두 자리인 `22`이기 때문입니다.

0회 또는 1회 출현을 뜻하는 `?`는 임의로 만든 세 단어로 확인해 보겠습니다.

```bash
printf 'arret\narrete\narretee\n' | grep -E "arrete?$"
```

```text
arret
arrete
```

마지막으로 그룹화에 사용하는 괄호입니다.

```bash
grep -nE "^(web|db)-" parc.csv     # ERE
grep -n  "^\(web\|db\)-" parc.csv  # BRE, 동일한 결과
```

```text
3:web-01;frontal;8080;1.2.3;actif
4:web-02;frontal;8080;1.10.0;ARRETE
5:db-01;base;5432;15.4;actif 
```

실무 원칙은 간단합니다. 패턴에 `+`, `?`, `{n,m}`, `|`, `()` 중 하나라도 들어가면 곧바로 `-E`를 사용하세요. 이것만 지켜도 거짓 음성의 절반은 피할 수 있습니다.

### `-w`: 완전한 단어 일치

`grep`은 기본적으로 단어가 아니라 **부분 문자열**을 찾습니다. `port` 필드를 찾아 보겠습니다.

```bash
grep -n port parc.csv
```

```text
2:nom;service;port;version;etat
10:export-nuit;sauvegarde;2049;4.0;actif
```

10번 줄은 잘못 걸린 결과(거짓 양성)입니다. `export` 안에 `port`가 들어 있기 때문입니다. `-w` 옵션은 패턴의 양쪽에 단어 경계가 있을 때만 일치시킵니다.

```bash
grep -nw port parc.csv
```

```text
2:nom;service;port;version;etat
```

세미콜론은 단어 경계로 인정되지만 `export`의 `x`는 그렇지 않습니다. `-w`는 BRE 패턴 `\<port\>`와 동일하며, 다른 프로그래밍 언어의 `\b`와 같은 역할을 합니다.

### `-o`: 일치한 부분만 출력하기

기본적으로 `grep`은 일치하는 줄 전체를 출력합니다. `-o`를 붙이면 일치한 부분만 한 줄에 하나씩 출력합니다. 로그에서 심각도 수준을 추출해 보겠습니다.

```bash
grep -oE "\[[^]]+\]" notes.txt
```

```text
[INFO]
[web-01]
[WARN]
[db-01]
[INFO]
[proxy-01]
[ERREUR]
[cache-01]
```

왜 `.*` 대신 `[^]]+`를 썼을까요? 수량자는 기본적으로 **탐욕적**(greedy)이어서 가능한 한 가장 길게 일치하려 하기 때문입니다.

```bash
grep -oE "\[.*\]" notes.txt
```

```text
[INFO] [web-01]
[WARN] [db-01]
[INFO] [proxy-01]
[ERREUR] [cache-01]
```

`.*`이 첫 번째 닫는 대괄호, 공백, 그리고 뒤따르는 여는 대괄호까지 한꺼번에 삼켜 버려 한 줄에서 두 개가 아닌 하나의 일치만 나왔습니다. POSIX 환경에서 이를 피하는 정석은 언제나 같습니다. `.` 대신 구분자를 제외하는 **부정 문자 클래스**를 사용하세요. 여기서는 `[^]]`, CSV 필드에는 `[^;]`, 태그에는 `[^>]`를 씁니다.

`-o`는 특정 필드를 뽑아낸 뒤 개수를 집계할 때 특히 자주 쓰입니다. 각 줄의 마지막 필드, 즉 마지막 `;` 뒤에 오는 모든 내용을 추출해 보겠습니다.

```bash
grep -v "^#" parc.csv | grep -oE "[^;]+$" | sort | uniq -c | sort -rn
```

```text
      3 actif
      1 maintenance
      1 etat
      1 arrêté
      1 ARRETE
      1 Actif
      1 actif 
```

실제 상태는 네 종류뿐인데 일곱 개 항목으로 나뉘었습니다. `Actif`와 끝에 공백이 붙은 `actif `가 별도로 집계되었고, 헤더인 `etat`까지 끼어들었습니다. 단순 추출만으로는 정확한 집계가 되지 않습니다. 먼저 데이터 외의 줄을 걸러 내고 대소문자와 공백을 정규화해야 합니다. 바로 그 과정이 실무의 핵심입니다.

### `-c`는 출현 횟수가 아니라 줄 수를 셉니다

로그 파일에는 `redemarrage`라는 단어가 한 줄에 두 번 등장합니다.

```bash
grep -c redemarrage notes.txt
```

```text
1
```

```bash
grep -o redemarrage notes.txt | wc -l
```

```text
2
```

`-c`는 "패턴이 한 번 등장했다"가 아니라 "패턴을 포함한 줄이 하나 있다"고 답합니다. 패턴의 **출현 횟수**를 세려면 반드시 `-o`로 분리한 뒤 `wc -l`에 넘겨야 합니다. 매우 흔한 혼동이며, 보고서 수치를 조용히 왜곡시키는 원인이 됩니다.

여러 파일을 대상으로 실행하면 `-c`는 파일 이름을 접두사로 붙여 파일별 줄 수를 각각 출력합니다.

```bash
grep -c timeout config/*.conf
```

```text
config/proxy.conf:1
config/web.conf:1
```

### `-v`: 일치하지 않는 줄만 남기기

`-v`는 선택 결과를 반전합니다. 앵커와 조합하면 설정 파일에서 불필요한 줄을 정리하는 깔끔한 도구가 됩니다.

```bash
grep -vnE "^[[:blank:]]*(#|$)" parc.csv
```

```text
2:nom;service;port;version;etat
3:web-01;frontal;8080;1.2.3;actif
4:web-02;frontal;8080;1.10.0;ARRETE
5:db-01;base;5432;15.4;actif 
6:cache-01;cache;6379;7.2;Actif
7:	proxy-01;frontal;3128;3.5;actif
9:bastion-01;acces;22;9.6;maintenance
10:export-nuit;sauvegarde;2049;4.0;actif
11:supervision;metrologie;9090;2.51;arrêté
```

이 패턴은 "줄의 시작, 선택적인 공백, 그다음 `#` **또는** 줄의 끝"을 의미합니다. 주석인 1번 줄과 빈 줄인 8번 줄이 걸러졌습니다. 참고로 `-v`는 줄 전체 단위로 동작하므로, 한 줄 안에서 "이 단어만 빼고 나머지"를 선택하는 용도로는 쓸 수 없습니다.

### 디렉터리 트리 검색하기: `-r`, `-R`, `-l`

`-r`은 하위 디렉터리까지 재귀적으로 내려가며 검색합니다.

```bash
grep -rn timeout .
```

```text
./config/proxy.conf:1:timeout=30
./config/web.conf:1:timeout=15
```

심볼릭 링크 `lien-config`도 같은 `config` 디렉터리를 가리키고 있는데 그 안의 파일들은 출력되지 않았습니다. 빠뜨린 것이 아닙니다. **`-r`은 탐색 도중 만나는 심볼릭 링크를 따라가지 않습니다**. 반면 `-R`은 모든 심볼릭 링크를 따라갑니다.

```bash
grep -Rn timeout .
```

```text
./config/proxy.conf:1:timeout=30
./config/web.conf:1:timeout=15
./lien-config/proxy.conf:1:timeout=30
./lien-config/web.conf:1:timeout=15
```

각 파일이 경로별로 한 번씩, 총 두 번 검색되었습니다. 기억해 둘 미묘한 차이가 하나 있습니다. `-r`이라도 명령줄 인수로 **명시적으로 지정한** 심볼릭 링크는 따라갑니다.

```bash
grep -rn timeout lien-config
```

```text
lien-config/proxy.conf:1:timeout=30
lien-config/web.conf:1:timeout=15
```

상위 디렉터리로 되돌아가는 심볼릭 링크가 있으면 `-R`이 순환 루프를 감지해 경고하지만, 이미 파일들을 한 번 더 탐색한 뒤에야 멈춥니다.

```bash
mkdir -p boucle && ln -s .. boucle/remonte
grep -Rn timeout boucle
```

```text
boucle/remonte/config/proxy.conf:1:timeout=30
boucle/remonte/config/web.conf:1:timeout=15
boucle/remonte/lien-config/proxy.conf:1:timeout=30
boucle/remonte/lien-config/web.conf:1:timeout=15
grep: boucle/remonte/boucle: warning: recursive directory loop
```

명령이 멈춰 버리지는 않지만 결과가 중복되고 표준 오류에 경고가 섞여 나옵니다. 평소에는 `-r`을 우선 사용하고, 꼭 필요한 이유를 알고 있을 때만 `-R`을 사용하세요.

재귀 검색과 함께 자주 쓰이는 옵션이 두 가지 더 있습니다. `-l`은 일치하는 파일 이름만 출력하므로 `xargs`와 연결할 때 유용합니다.

```bash
grep -rl timeout .
```

```text
./config/proxy.conf
./config/web.conf
```

`--include`는 탐색 대상을 특정 **파일 이름** 패턴으로 제한합니다. 파일 안에서 찾는 검색 패턴과 혼동하지 마세요.

```bash
grep -rn --include="*.conf" timeout .
```

```text
./config/proxy.conf:1:timeout=30
./config/web.conf:1:timeout=15
```

### 반환 코드와 조건문에서의 `grep -q`

스크립트에서 `grep`을 활용할 수 있게 해 주는 핵심 요소가 바로 반환 코드입니다. 값은 세 가지입니다.

| 코드 | 의미 |
|---|---|
| `0` | 일치하는 줄이 하나 이상 있음 |
| `1` | 일치하는 줄이 없음(오류가 **아님**) |
| `2` | 오류 발생: 파일을 읽을 수 없거나 정규표현식이 잘못됨 |

```bash
grep -q actif parc.csv;    echo "trouve      -> $?"
grep -q inconnu parc.csv;  echo "pas trouve  -> $?"
grep -q actif absent.csv;  echo "erreur      -> $?"
```

```text
trouve      -> 0
pas trouve  -> 1
grep: absent.csv: No such file or directory
erreur      -> 2
```

`-q`(quiet) 옵션은 표준 출력에 아무것도 내보내지 않습니다. 반환 코드만 필요한 조건 검사에서는 이 옵션을 사용하세요. 다만 표준 오류로 나가는 **오류 메시지**까지 숨기지는 않습니다. 위 예시에서도 `-q`를 썼는데 `No such file or directory` 메시지가 그대로 출력되었습니다. 오류 메시지까지 숨기려면 `-s`를 함께 붙이며, 이때도 반환 코드는 `2`로 유지됩니다.

```bash
grep -qs actif absent.csv ; echo "code=$?"
```

```text
code=2
```

또한 `-q`는 **첫 번째 일치 항목을 찾자마자 즉시 중단**합니다. 무한 스트림으로 이를 직접 확인할 수 있습니다. 첫 번째 명령어는 즉시 종료되어 제어권을 돌려주지만, 두 번째 명령어는 멈추지 않고 계속 실행되다가 3초 후 `timeout`에 의해 강제 종료됩니다(종료 코드 `124`).

```bash
timeout 5 bash -c 'yes correspondance | grep -q correspondance'      ; echo "code=$?"
timeout 3 bash -c 'yes correspondance | grep correspondance >/dev/null' ; echo "code=$?"
```

```text
code=0
code=124
```

스크립트에서 자주 쓰이는 전형적인 사용 패턴입니다.

```bash
if grep -q "^bastion-01;" parc.csv; then
  echo "bastion-01 est inventorie"
else
  echo "absent"
fi

if grep -q "^switch-01;" parc.csv; then
  echo "switch-01 est inventorie"
else
  echo "switch-01 absent de l inventaire"
fi
```

```text
bastion-01 est inventorie
switch-01 absent de l inventaire
```

`1`과 `2`를 구분하는 일은 매우 중요합니다. 단순히 "0이 아닌 코드"만 검사하는 스크립트는 "머신이 인벤토리에 없음"과 "인벤토리 파일을 찾을 수 없음"을 구별하지 못합니다. 후자는 단순한 `else` 분기가 아니라 경고를 띄워야 할 장애 상황입니다.

### 로캘에 따라 달라지는 문자 클래스의 의미

이 VM에서 `locale`을 실행하면 `LANG=en_US.UTF-8`이고 `LC_ALL`은 비어 있습니다. 아래의 결과는 이 설정에 따라 달라집니다. 명령 앞에 `LC_ALL=C`를 붙이면 해당 명령에만 로캘을 일시적으로 변경할 수 있습니다.

```bash
echo "café prêt" | grep -oE "[[:alpha:]]+"
```

```text
café
prêt
```

```bash
echo "café prêt" | LC_ALL=C grep -oE "[[:alpha:]]+"
```

```text
caf
pr
t
```

`C` 로캘에서는 `é`와 `ê`가 알파벳 문자로 취급되지 않아 악센트가 포함된 단어가 조각조각 잘려 버립니다. 대소문자 무시 비교에도 같은 영향이 미치므로 `-i` 옵션이 더 이상 `CAFÉ`와 `café`를 같은 글자로 보지 못합니다.

```bash
grep -oi "CAFÉ" notes.txt
```

```text
café
CAFÉ
```

```bash
LC_ALL=C grep -oi "CAFÉ" notes.txt
```

```text
CAFÉ
```

마침표(`.`) 역시 마찬가지입니다. UTF-8에서는 문자 수를 세지만 `C` 로캘에서는 바이트 수를 셉니다.

```bash
echo "café" | grep -c "^c.f.$"
echo "café" | LC_ALL=C grep -c "^c.f.$"
```

```text
1
0
```

패턴 `^c.f.$`는 네 글자를 요구합니다. UTF-8에서는 `é`가 한 글자이므로 줄이 일치하지만, `C` 로캘에서는 `é`가 두 바이트(`0xC3 0xA9`)로 계산되어 전체가 5바이트가 되므로 패턴이 실패합니다.

이 차이는 의미 해석에 그치지 않고 처리 속도에서도 극적으로 나타납니다. 테스트용으로 만든 138 MiB 크기 파일에 POSIX 문자 클래스를 포함한 같은 `grep` 명령을 실행하면, UTF-8에서는 7.7초가 걸리지만 `C` 로캘에서는 0.12초밖에 걸리지 않습니다.

```bash
yes "ligne de test avec du texte accentué café prêt et des chiffres 12345" \
  | head -2000000 > /tmp/gros.txt
time grep -c "[[:alpha:]]\+345" /tmp/gros.txt
time LC_ALL=C grep -c "[[:alpha:]]\+345" /tmp/gros.txt
rm -f /tmp/gros.txt
```

실습 VM에서 각각 세 번씩 측정한 결과는 `7.73 / 7.73 / 7.70 s` 대 `0.13 / 0.12 / 0.12 s`로 무려 60배 차이입니다. UTF-8에서는 `grep`이 멀티바이트 문자를 일일이 디코딩해야 하지만 `C` 로캘에서는 바이트를 직접 비교하기 때문입니다.

실무적인 결론은 분명합니다. 스크립트에서 `LC_ALL=C`를 강제하면 `grep` 속도가 크게 빨라지고 정렬 결과도 일관되지만, 악센트 문자에 의존하는 패턴은 모두 깨집니다. 이 장단점을 정확히 알고 선택한 뒤 스크립트에 주석으로 남겨 두세요.

### 셸로부터 패턴 보호하기

셸은 `grep`이 패턴을 보기도 **전에** `*`, `?`, `$`, `[`, 공백을 먼저 해석해 버립니다. `proxy.conf`와 `web.conf`가 들어 있는 디렉터리에서 다음 명령을 실행해 보겠습니다.

```bash
printf 'inclure *.conf au demarrage\n' > config/liste.txt
cd config
grep *.conf liste.txt ; echo "code=$?"
```

```text
code=1
```

파일 안에 `*.conf` 문자열이 분명히 있는데도 아무것도 찾지 못했습니다. 셸이 `*.conf`를 현재 디렉터리의 일치하는 파일 목록으로 치환해 버렸기 때문입니다. 결국 `grep`에는 `grep proxy.conf web.conf liste.txt`가 전달되어, 나머지 두 파일에서 `proxy.conf`라는 패턴을 찾게 된 것입니다. 패턴을 따옴표로 감싸거나, 순수한 리터럴 검색을 위해 `-F` 옵션을 사용하면 문제가 해결됩니다.

```bash
grep "\*\.conf" liste.txt
grep -F "*.conf" liste.txt
cd ..
```

```text
inclure *.conf au demarrage
inclure *.conf au demarrage
```

각 명령마다 한 줄씩 출력되어 두 방식 모두 같은 결과를 찾았습니다.

같은 습관은 `$`에도 그대로 적용됩니다.

```bash
printf 'prix: 10$\n' > /tmp/prix.txt
grep    "prix: 10$" /tmp/prix.txt ; echo "code=$?"
grep -F "prix: 10$" /tmp/prix.txt ; echo "code=$?"
```

```text
code=1
prix: 10$
code=0
```

`-F`를 쓰지 않으면 `$`가 줄 끝 앵커로 해석되어 결코 일치할 수 없는 패턴이 됩니다. 규칙은 간단합니다. **패턴은 항상 작은따옴표로 감싸고**, 정규표현식이 필요 없는 문자열이라면 `-F`를 함께 전달하세요.

이 유형의 마지막 고전적인 사례는 `grep`이 자기 자신을 찾아내는 경우입니다.

```bash
ps -ef | grep chronyd
```

```text
chrony       707       1  0 13:30 ?        00:00:00 /usr/sbin/chronyd -n -F 2
ansible    15077   15075  0 14:01 ?        00:00:00 grep chronyd
```

(프로세스 번호와 시각은 여러분의 머신과 다르지만, 두 번째 줄이 나타나는 현상은 같습니다.) `ps`가 방금 출력한 프로세스 목록에 `grep` 프로세스 자신이 포함되어 버립니다. 두 번째 필터를 이어 붙여 이를 걸러 낼 수 있습니다.

```bash
ps -ef | grep chronyd | grep -v grep
```

```text
chrony       707       1  0 13:30 ?        00:00:00 /usr/sbin/chronyd -n -F 2
```

### 일치 항목의 전후 문맥 함께 보기

로그를 분석할 때는 일치한 한 줄만으로는 부족한 경우가 많습니다. `-A N`은 일치한 줄 뒤로 N줄, `-B N`은 앞으로 N줄, `-C N`은 앞뒤 양쪽으로 N줄을 함께 출력합니다. 문맥 줄은 `:` 대신 `-` 접두사가 붙어 원래 일치한 줄과 쉽게 구분할 수 있습니다.

```bash
grep -n -A1 "WARN" notes.txt
```

```text
4:2026-07-22 [WARN] [db-01] sauvegarde de /etc/proxy.conf effectuee
5-2026-07-22 [INFO] [proxy-01] fichier proxyXconf ignore par erreur
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 데이터가 있는데도 결과가 나오지 않음 | 대소문자 차이: `-i`를 붙여 다시 실행 |
| `+`, `?`, `{}`, `()` 또는 수직선이 포함된 패턴에서 결과가 나오지 않음 | ERE 패턴을 BRE로 실행함: `-E`를 추가하거나 이스케이프 처리 |
| `$` 앵커를 쓰면 일부 줄이 누락됨 | 눈에 보이지 않는 줄 끝 공백: `cat -A`로 확인하고 `[[:blank:]]*$`로 허용 |
| `^` 앵커를 쓰면 일부 줄이 누락됨 | 들여쓰기된 줄: `^[[:blank:]]*`로 앞쪽 공백 허용 |
| 마침표가 포함된 패턴에서 결과가 너무 많이 나옴 | `.`이 모든 문자에 일치함: 리터럴 마침표는 `\.`로 작성 |
| 부분 일치 때문에 결과가 너무 많이 나옴 | 단어가 아닌 부분 문자열로 검색됨: `-w` 옵션 추가 |
| `-o` 실행 시 한 줄에서 일치가 하나만 나옴 | `.*`의 탐욕적 일치: 부정 문자 클래스 `[^X]*` 사용 |
| 개수가 예상보다 적게 나옴 | `-c`는 줄 수를 셈: `grep -o` 후 `wc -l`로 출현 횟수 집계 |
| `*` 또는 `$`가 포함된 패턴에서 엉뚱한 결과가 나옴 | 셸이 패턴을 먼저 해석함: 작은따옴표로 감싸거나 `-F` 사용 |
| 악센트 문자를 못 찾거나 단어가 잘림 | 로캘 영향: `LC_ALL=C` 유무를 비교해 확인 |
| 심볼릭 링크 너머의 파일이 무시됨 | `-r`은 탐색 중 심볼릭 링크를 따라가지 않음: 이유를 알고 있을 때만 `-R` 사용 |
| `grep: ...: No such file or directory` | 반환 코드 `2`의 오류 상태이며, "일치 없음"이 아님 |
| `grep: Invalid regular expression` | 닫히지 않은 대괄호·괄호 또는 BRE에서 잘못된 ERE 구문 사용 |
| `Binary file ... matches` | 바이너리 파일로 인식됨: `-a`로 텍스트 취급 강제 |

### 시연 환경 정리하기

```bash
rm -rf ~/atelier-grep /tmp/prix.txt
```
