# 실습 — at으로 일회성 예약 작업 등록

## 핵심 복습

[**at 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/at/) (영문)

`at`은 나중에 **한 번만** 실행할 명령어를 대기열에 등록하며, 실제 실행은 `atd` 데몬이 담당합니다. 표준 입력으로 명령어를 넘겨 `echo 'cmd' | at <time>` 형태로 예약합니다. `atq`는 대기 중인 작업 목록을 출력하고, `at -c <n>`은 해당 작업의 실행 스크립트를 보여 주며, `atrm <n>`은 작업을 삭제합니다. cron과 달리 반복 실행되지 않습니다.

## 개념 및 실습 강의

아래 예제에서는 `/tmp/atelier-at` 디렉터리에서 타임스탬프 기록이나 `uptime` 명령어를 예약하는 실습을 진행합니다. 실제 챌린지에서는 다른 명령어와 다른 경로를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 아래의 모든 출력 결과는 UTC 시간대로 설정된 새 AlmaLinux 10 환경에서 직접 실행해 얻은 것입니다.

### 모두가 놓치기 쉬운 사전 준비: 패키지 설치와 서비스 시작

최소 설치(minimal) AlmaLinux 이미지에는 `at`이 기본적으로 설치되어 있지 않습니다.

```bash
rpm -q at
# package at is not installed
systemctl is-active atd
# inactive
systemctl is-enabled atd
# not-found
```

`not-found`는 "비활성화됨(disabled)"을 뜻하는 것이 아닙니다. 해당 유닛을 제공하는 패키지가 설치되어 있지 않아 유닛 자체가 존재하지 않는다는 뜻입니다. 바이너리가 없으므로 시각을 따지기도 전에 명령어가 실패합니다(`at: command not found`). 먼저 패키지를 설치하고, 설치 과정에서 정확히 어떤 일이 벌어지는지 확인합니다.

```bash
sudo dnf -y install at
```

```text
Installing       : at-3.2.5-14.el10_1.x86_64                              1/1
Running scriptlet: at-3.2.5-14.el10_1.x86_64                              1/1
Created symlink '/etc/systemd/system/multi-user.target.wants/atd.service' → '/usr/lib/systemd/system/atd.service'.
```

패키지 설치 과정에서 `atd`는 부팅 시 자동 실행되도록 **활성화**(`enabled`)되었지만, 아직 **시작되지는** 않았습니다.

```bash
systemctl status atd --no-pager
```

```text
○ atd.service - Deferred execution scheduler
     Loaded: loaded (/usr/lib/systemd/system/atd.service; enabled; preset: enabled)
     Active: inactive (dead)
```

`enabled`이면서 동시에 `inactive (dead)` 상태입니다. `enabled`라는 글자만 보고 다음으로 넘어가 점수를 잃기 딱 좋은 함정입니다. 활성화와 실행이 모두 필요하므로 `--now` 옵션을 함께 사용해야 합니다.

```bash
sudo systemctl enable --now atd
systemctl is-active atd
# active
```

반대 상황의 함정도 존재합니다. `atd`가 중지된 상태에서도 `at`은 작업을 **그대로 받아들입니다**. 단지 깨울 데몬이 없다는 경고만 출력할 뿐입니다.

```bash
sudo systemctl stop atd
echo '/bin/true' | at now + 2 minutes
```

```text
job 13 at Wed Jul 22 15:51:00 2026
Can't open /run/atd.pid to signal atd. No atd running?
```

작업은 `atq` 목록에 정상적으로 나타나지만, 서비스가 중지되어 있는 한 절대로 실행되지 않습니다. 따라서 대기열이 비어 있지 않다는 사실만으로는 아무것도 보장되지 않으므로 항상 서비스 상태를 함께 확인하세요.

### 명령어를 대기열에 등록하고 실행 후 사라지는 과정 확인하기

작업이 실행된 뒤 목록에서 사라지는 모습을 직접 지켜볼 수 있다는 점이 `at`과 cron의 결정적인 차이입니다.

```bash
mkdir -p /tmp/atelier-at
cd /tmp/atelier-at
atq                                   # 대기열이 비어 있으므로 출력 없음
echo 'date -Is >> /tmp/atelier-at/veille.log' | at now + 1 minute
```

```text
warning: commands will be executed using /bin/sh
job 1 at Wed Jul 22 15:47:00 2026
```

`commands will be executed using /bin/sh` 경고는 정상적인 안내 메시지이므로 수정할 필요가 없습니다. 숫자 `1`은 작업 식별자(job ID)로, 이후 `at -c`나 `atrm`에 전달할 번호입니다.

```bash
atq
# 1	Wed Jul 22 15:47:00 2026 a ansible
```

출력에는 세 가지 정보가 담겨 있습니다. 작업 번호, 예약된 시각, 그리고 대기열 문자(`a`)와 소유자입니다. 1분 뒤에 다시 확인해 보겠습니다.

```bash
cat /tmp/atelier-at/veille.log
# 2026-07-22T15:47:00+00:00
atq
# (아무것도 남지 않음)
at -c 1
# Cannot find jobid 1
```

작업은 **정확히 예약된 초에** 실행된 뒤 대기열에서 자동으로 제거되었습니다. `at` 작업은 한 번 실행되면서 소진되므로 별도로 정리할 필요가 없고 다시 반복되지도 않습니다. 직접 삭제하기 전까지 계속 남아 반복 실행되는 crontab 항목과의 가장 큰 차이점입니다.

`atd`의 저널에는 실행 이력이 기록됩니다.

```bash
sudo journalctl -u atd --since '10 min ago' --no-pager
```

```text
Jul 22 15:45:55 systemd[1]: Started atd.service - Deferred execution scheduler.
Jul 22 15:47:00 atd[1787]: Starting job 1 (a0000101c5e1b3) for user 'ansible' (1001)
```

예약한 작업이 "아무 일도 하지 않은 것처럼" 보일 때 가장 먼저 확인해야 할 곳입니다. `Starting job` 줄이 없다면 작업 자체가 시작되지 않은 것이고, 그 줄이 있다면 예약한 명령어 자체에 문제가 있는 것입니다.

### 예약 작업의 실제 내용 확인하기: `at -c`

`at -c <number>`를 실행하면 `atd`가 실제로 실행할 전체 스크립트를 볼 수 있습니다. 처음 보면 놀라운 점이 있습니다. 사용자가 입력한 명령어는 맨 아래에 있으며, 그 앞에 서른 줄가량의 코드가 붙어 있습니다. 시작 부분과 끝부분을 살펴보겠습니다.

```text
#!/bin/sh
# atrun uid=1001 gid=1001
# mail ansible 0
umask 22
SHELL=/bin/bash; export SHELL
PWD=/tmp/atelier-at; export PWD
LOGNAME=ansible; export LOGNAME
HOME=/home/ansible; export HOME
[...]
cd /tmp/atelier\-at || {
	 echo 'Execution directory inaccessible' >&2
	 exit 1
}
${SHELL:-/bin/sh} << 'marcinDELIMITER52285d1c'
date -Is >> /tmp/atelier-at/veille.log
marcinDELIMITER52285d1c
```

한 줄짜리 명령어지만 실제 스크립트는 34줄에 달합니다. 무엇보다 끝에서 두 번째 블록에 있는 `cd` 명령을 꼭 기억하세요. `at`은 작업을 등록할 당시의 **현재 디렉터리**를 기억해 두었다가 실행 직전에 그 위치로 이동합니다. 만약 그사이에 해당 디렉터리가 삭제되었다면 작업은 `Execution directory inaccessible` 오류를 내고 사용자가 예약한 명령어를 실행하지 않은 채 중단됩니다.

또한 `at -c`를 사용하면 실행 시각까지 기다리지 않고도 대기열에 올라간 작업이 실제로 의도한 명령어를 담고 있는지 즉시 검증할 수 있습니다.

### 실행 시점이 아니라 등록 시점에 고정되는 환경 변수

스크립트 상단에 나열된 수많은 `VAR=...; export VAR` 줄들은 **명령어를 입력한 순간**의 환경 변수를 그대로 복사해 둔 것입니다. 나중에 실행될 때 다시 읽어 들이지 않습니다. 네 줄이면 이를 직접 증명할 수 있습니다.

```bash
export ETIQUETTE=avant-soumission
echo 'echo $ETIQUETTE > /tmp/atelier-at/etiquette.txt' | at now + 1 minute
export ETIQUETTE=change-apres-coup
```

1분 뒤 현재 세션의 변수 값은 `change-apres-coup`이지만, 작업이 파일에 기록한 값은 다릅니다.

```bash
cat /tmp/atelier-at/etiquette.txt
# avant-soumission
```

직접 정의한 환경 변수도 그대로 전달되며, 앞서 본 `PWD=/tmp/atelier-at` 옆에 `ETIQUETTE=avant-soumission; export ETIQUETTE`가 기록되어 있음을 `at -c 12`로 확인할 수 있습니다. 이는 양방향으로 중요한 실무적 의미를 가집니다.

- 작업을 등록한 시점에 현재 세션에 존재하는 환경(변수, `PATH`, `HOME`, 현재 디렉터리)은 작업에도 그대로 전달됩니다.
- 반대로 `at`을 실행한 시점에 세션에 **없던** 내용은 30초 뒤에 정의하더라도 작업에서는 절대 볼 수 없습니다.

따라서 특수한 환경(확장된 `PATH`나 `source`로 불러온 환경 파일 등)에서 등록한 작업은 다른 환경에서 그대로 재현되지 않습니다. 그래서 가이드에서 강조하는 원칙을 습관으로 삼아야 합니다. 예약 명령어에는 항상 **절대 경로**를 사용하고, 복잡한 한 줄 명령을 즉석에서 입력하는 대신 별도로 테스트해 둔 스크립트를 사용하세요.

### 시각 표기법: 허용되는 형식과 주의할 함정

허용되는 시각 형식은 짐작하지 말고 직접 확인해 두어야 합니다. 아래 표의 명령은 모두 **7월 22일 수요일 15시 46분**에 등록한 결과입니다.

| 입력한 표현 | `at` 응답 |
|---|---|
| `now + 5 minutes` | `job 2 at Wed Jul 22 15:51:00 2026` |
| `teatime` | `job 3 at Wed Jul 22 16:00:00 2026` |
| `midnight` | `job 4 at Thu Jul 23 00:00:00 2026` |
| `9:00` | `job 5 at Thu Jul 23 09:00:00 2026` |
| `10:30 tomorrow` | `job 6 at Thu Jul 23 10:30:00 2026` |
| `10:30 08152026` | `job 8 at Sat Aug 15 10:30:00 2026` |

`teatime`은 **16:00**을 뜻하며, `midnight`은 다음 날 자정으로 넘어갑니다. 이러한 키워드는 시험에서 매우 편리하지만, 직감에 의존하지 말고 `at`이 실제로 반환하는 날짜와 시각을 반드시 확인하세요.

**오늘 이미 지난 시각을 입력하면 아무 경고 없이 다음 날로 연기됩니다.** 15시 46분에 `at 9:00`을 입력했더니 `Thu Jul 23 09:00:00`을 반환했습니다. 작업은 오류 없이 등록되고 다음 날 실행됩니다. 아무도 경고해 주지 않으므로 오늘 아침을 의도했다면 실행 시점을 놓치고 나서야 뒤늦게 알게 됩니다. 항상 반환된 날짜를 다시 확인하세요.

**반면 실제로 과거에 해당하는 시점은 거부됩니다.**

```bash
echo '/bin/true' | at now - 1 hour
# at: refusing to create job destined in the past
```

날짜 표기에서도 네 자리 단축 형식은 예상과 다르게 동작합니다.

```bash
echo '/bin/true' | at 0815
# job 7 at Thu Jul 23 08:15:00 2026
```

`0815`는 8월 15일이 아니라 **08시 15분**으로 해석되었습니다. 축약된 월/일 형식을 쓰려면 연도까지 함께 적어야 합니다.

```bash
echo '/bin/true' | at 10:30 0815
# syntax error. Last token seen: 0815
# Garbled time
```

`Garbled time`은 구문 오류 시 나오는 일반적인 거부 메시지이며, 바로 윗줄에 파싱이 실패한 위치가 표시됩니다. 존재하지 않는 시각을 입력했을 때도 마찬가지입니다.

```bash
echo '/bin/true' | at 25:00
# Problem in hours specification. Last token seen: 25:00
# Garbled time
```

이 두 가지 거부 사례는 모두 종료 코드 `1`을 반환하며 **작업을 전혀 생성하지 않습니다**. 반면 `10:30 08152026`, `10:30 Aug 15`, `10:30 15.08.2026`의 세 가지 표기는 모두 정확히 같은 시점을 가리킵니다.

마지막으로 `at -f <file>` 옵션은 표준 입력 대신 스크립트 파일의 내용을 읽어 예약합니다. 명령어가 한 줄을 넘어가면 가이드에서도 이 방식을 권장합니다.

```bash
printf '%s\n' '/usr/bin/uptime >> /tmp/atelier-at/uptime.log' > /tmp/atelier-at/tache.sh
at -f /tmp/atelier-at/tache.sh now + 5 minutes   # job 14 at Wed Jul 22 15:54:00 2026
```

### 대기열 조회 및 작업 취소: `atq`와 `atrm`

`atq`와 `at -l`은 같은 명령어이며, `atrm`과 `at -r`도 마찬가지입니다. 대기열은 **사용자별**로 분리되어 있습니다. 일반 사용자는 자신이 등록한 작업만 볼 수 있고, `root`는 모든 사용자의 작업을 볼 수 있습니다. `sudo`로 작업을 하나 등록한 뒤 비교해 보겠습니다.

```bash
atq | tail -2
# 13	Wed Jul 22 15:51:00 2026 a ansible
# 14	Wed Jul 22 15:54:00 2026 a ansible

sudo atq | tail -2
# 14	Wed Jul 22 15:54:00 2026 a ansible
# 15	Wed Jul 22 16:19:00 2026 a root
```

root 권한으로 등록한 `15`번 작업은 일반 계정의 `atq`에서는 보이지 않습니다. 등록한 작업을 찾을 수 없다면 가장 먼저 어느 계정으로 생성했는지 점검하세요.

작업 삭제 시에는 하나 이상의 작업 번호를 넘깁니다(`atrm 4`). 자신의 대기열을 한 번에 비우려면 첫 번째 열에서 작업 번호만 추출해 삭제합니다.

```bash
for j in $(atq | cut -f1); do atrm "$j"; done
atq                  # 출력 없음: 대기열이 비어 있음
```

주의하세요. 위 반복문은 **자신의** 대기열만 비웁니다. `root`의 작업을 정리하려면 `sudo atq`와 `sudo atrm`을 사용해야 합니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| `at: command not found` | 패키지 미설치 | `rpm -q at` 확인 후 `sudo dnf -y install at` 실행 |
| `systemctl is-enabled atd`가 `not-found`를 반환 | 패키지가 없어 유닛 자체가 존재하지 않음 | `at` 패키지 설치 |
| `Can't open /run/atd.pid to signal atd` | `atd`가 중지됨(작업은 대기열에 그대로 들어감) | `sudo systemctl enable --now atd` 실행 |
| `atd`가 `enabled`인데 작업이 실행되지 않음 | 부팅 시 활성화만 되어 있고 시작되지 않음 | `systemctl is-active atd`로 활성 상태 확인 |
| `Garbled time` | 인식할 수 없는 시각 형식 | 바로 윗줄의 `Last token seen:` 확인 |
| `at: refusing to create job destined in the past` | 현재보다 이전 시점 지정 | 미래 시점으로 지정 |
| 작업이 하루 늦게 실행됨 | 오늘 이미 지난 시각이 경고 없이 내일로 연기됨 | `at`이 반환한 날짜와 시각을 다시 확인 |
| `Cannot find jobid <n>` | 작업이 이미 실행되었거나 삭제됨 | `atq` 확인(`at` 작업은 실행 후 사라짐) |
| `Execution directory inaccessible` | 작업 등록 당시의 현재 디렉터리가 사라짐 | `at -c <n>`으로 기록된 `cd` 경로 확인 |
| 작업은 실행되었으나 출력이 보이지 않음 | 출력이 터미널이 아니라 메일로 전송됨 | 파일로 리다이렉션 |
| `You do not have permission` | `at.allow` / `at.deny` 접근 제어 정책 | `sudo cat /etc/at.allow /etc/at.deny` 확인 |

끝에서 두 번째 항목은 실제로 확인해 볼 가치가 있습니다. 작업이 표준 출력에 남긴 텍스트는 원래 소유자에게 이메일로 발송됩니다. 그런데 메일 전송 에이전트(MTA)가 없는 머신에서는 출력이 그대로 유실됩니다. `echo 'echo bonjour-depuis-la-tache' | at now + 1 minute`을 실행한 뒤 저널을 보면 다음과 같습니다.

```text
Jul 22 15:50:00 atd[2067]: Starting job 16 (a0001001c5e1b6) for user 'ansible' (1001)
Jul 22 15:50:00 atd[2070]: Exec failed for mail command: No such file or directory
```

작업은 정상적으로 실행되었지만 출력은 어디에도 남아 있지 않습니다. 따라서 가이드에서 권장하는 대로 이메일에 의존하지 말고 `>> /tmp/atelier-at/tache.log 2>&1`처럼 로그 파일에 명시적으로 기록하세요.

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행합니다.

```bash
for j in $(atq | cut -f1); do atrm "$j"; done
sudo sh -c 'for j in $(atq | cut -f1); do atrm "$j"; done'
rm -rf /tmp/atelier-at
```
