# 실습 — cron으로 반복 예약 작업 등록

## 핵심 복습

[**cron 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/cron/) (영문)

cron 설정 한 줄은 다섯 개의 시간 필드(`minute hour day-of-month month day-of-week`)로 시작해 실행할 명령어로 이어집니다. 시스템 파일(`/etc/crontab` 및 `/etc/cron.d/`)은 다섯 개의 시간 필드와 명령어 사이에 **사용자** 필드를 하나 더 넣지만, 사용자 crontab(`crontab -e`, `crontab -l`)에는 이 필드가 없습니다. 필드에 `*`을 지정하면 "모든 값"을 의미합니다. 작업이 실행되려면 `crond` 서비스가 동작 중이어야 합니다.

## 개념 및 실습 강의

아래 예제에서는 `veille` 계정을 위해 `/usr/local/sbin/inventaire` 스크립트가 매분 실행되도록 설정하고 결과를 `/var/tmp/atelier`에 기록합니다. 실제 챌린지에서는 다른 스크립트, 다른 일정, 다른 경로를 요구합니다. 목표는 설정 절차를 익히고, 무엇보다 작업이 실제로 실행된다는 사실을 **증명하는 방법**을 배우는 것입니다. 아래의 모든 출력 결과는 AlmaLinux 10(`cronie` 패키지) 환경에서 직접 실행해 얻은 것입니다.

### 데몬부터 확인하기: 데몬이 멈춰 있으면 완벽한 crontab도 무용지물

가장 먼저 확인해야 할 습관이며, 엉뚱한 곳을 헤매며 한 시간을 허비하는 일을 막아 줍니다.

```bash
systemctl status crond      # RHEL, Alma, Rocky, Fedora
systemctl status cron       # Debian, Ubuntu
```

```text
● crond.service - Command Scheduler
     Loaded: loaded (/usr/lib/systemd/system/crond.service; enabled; preset: enabled)
     Active: active (running) since Wed 2026-07-22 13:30:02 UTC; 1h 41min ago
   Main PID: 1081 (crond)
```

핵심은 두 단어입니다. 지금 동작 중임을 뜻하는 `running`과 부팅 시 자동 실행됨을 뜻하는 `enabled`입니다. 둘 중 하나라도 빠져 있다면 `sudo systemctl enable --now crond`를 실행하세요.

### 세 가지 설정 위치와 구분 방법

| 위치 | 사용자 필드 | 개별 일정 지정 | 작성 주체 |
|---|---|---|---|
| `crontab -e` → `/var/spool/cron/<user>` | 없음 | 가능(5개 필드) | 해당 사용자 |
| `/etc/crontab` 및 `/etc/cron.d/*` | **있음**(6번째 위치) | 가능(5개 필드) | root, 패키지 |
| `/etc/cron.{hourly,daily,weekly,monthly}/` | 없음(root) | **불가** | root, 패키지 |

사용자 crontab은 반드시 `crontab -e`로 편집해야 하며, 파일을 직접 열어 수정해서는 안 됩니다. 일반 편집기와 달리 `crontab` 명령은 변경 사항을 적용하기 전에 구문 유효성을 검증합니다.

```bash
echo "* * * * /bin/true" | crontab -      # 시간 필드가 네 개뿐임
```

```text
"-":1: bad day-of-week
Invalid crontab file, can't install.
```

값의 범위도 함께 검사합니다. 예를 들어 `0 25 * * * /bin/true`를 넣으면 `"-":1: bad hour` 오류가 발생합니다. 실제로 생성되는 파일은 `/var/spool/cron/` 아래에 사용자별로 하나씩 저장되며, 권한은 `0600`입니다.

```bash
sudo ls -l /var/spool/cron/
```

```text
-rw-------. 1 veille veille 162 Jul 22 15:11 veille
```

> 연계 가이드에는 `/var/spool/cron/crontabs/`라고 안내되어 있는데, 이는 Debian과 Ubuntu의 경로입니다. 이 AlmaLinux 환경에서는 파일이 바로 `/var/spool/cron/<user>` 위치에 저장됩니다. 두 경로를 모두 알아 두세요.

다른 계정의 예약 목록을 확인하려면 root 권한으로 `crontab -l -u <user>`를 실행합니다. `/etc/cron.d/` 디렉터리의 파일은 명령어 앞에 사용자 이름이 들어가는 **여섯** 개의 필드를 가지며, 실행 계정이 꼭 root일 필요는 없습니다.

```text
# m h dom mon dow user command
* * * * * veille /usr/bin/id -un >> /var/tmp/atelier/systeme.log 2>&1
```

마지막으로 `/etc/cron.hourly/` 등의 주기별 디렉터리에 놓인 스크립트에는 실행 일정이 **전혀** 적혀 있지 않습니다. 이 스크립트들은 다른 메커니즘에 의해 일괄 실행됩니다. 실제 실행 시각을 정하는 것은 패키지가 제공하는 `/etc/cron.d/0hourly` 파일입니다.

```text
01 * * * * root run-parts /etc/cron.hourly
```

### 작업 실행을 직접 눈으로 확인하기: 유일하게 믿을 수 있는 증거

작업을 선언해 두는 것만으로는 아무것도 증명되지 않습니다. 확인이 끝날 때까지 임시로 **매분** 실행되도록 설정해 동작을 검증한 뒤, 원래 원하는 일정으로 되돌리세요.

```bash
sudo useradd -m veille
sudo -u veille mkdir -p /var/tmp/atelier
sudo install -m 0755 /dev/stdin /usr/local/sbin/inventaire <<'EOF'
#!/bin/bash
echo "$(date +%H:%M:%S) inventaire lance" >> /var/tmp/atelier/battement.log
EOF
sudo -u veille crontab -e     # 다음 내용 작성:  * * * * * /usr/local/sbin/inventaire
```

2분 뒤 첫 번째 증거인 확인용 로그 파일을 조회합니다.

```bash
cat /var/tmp/atelier/battement.log
```

```text
15:12:01 inventaire lance
15:13:02 inventaire lance
15:14:01 inventaire lance
```

두 번째 증거는 스크립트와 무관하게 시스템이 남기는 저널 로그입니다. 이때 필터 조건에 주의하세요.

```bash
sudo journalctl _COMM=crond --since "-5min"
```

```text
crond[1081]: (veille) RELOAD (/var/spool/cron/veille)
CROND[22276]: (veille) CMD (/usr/local/sbin/inventaire)
CROND[22390]: (veille) CMDEND (/usr/local/sbin/inventaire)
```

`RELOAD`는 데몬이 crontab 변경을 감지했음을, `CMD`는 명령어를 실행했음을, `CMDEND`는 실행이 끝났음을 뜻합니다.

> 연계 가이드에서는 `journalctl -u crond`를 소개합니다. 그러나 이 머신에서 해당 필터를 쓰면 `CMD` 줄이 **단 한 줄도** 나오지 않습니다. 같은 6분 구간에서 `-u crond`는 0건을, `_COMM=crond`는 29건을 출력합니다. 개별 작업 실행 로그가 `crond.service`가 아니라 `session-<n>.scope`에 귀속되기 때문입니다. `-u crond`로는 `BAD FILE MODE` 같은 데몬 자체의 메시지만 볼 수 있습니다. 따라서 `_COMM=crond` 필터를 사용하거나, 동일한 로그가 기록되는 `/var/log/cron` 파일을 확인하세요.

정상 동작을 증명했다면 이제 원래 목표로 한 일정(예: 매주 토요일 04시 15분을 뜻하는 `15 4 * * 6`)으로 되돌립니다.

### cron 실행 환경: 가장 흔한 첫 번째 함정

터미널에서 직접 치면 잘 되는데 cron에서만 실패하는 작업이라면 원인은 십중팔구 `PATH`입니다. 짐작하지 말고 **cron이 직접** `env`를 실행하도록 해 실제 환경을 측정해 보겠습니다.

```bash
# veille 계정의 crontab에 작성
* * * * * /usr/bin/env > /var/tmp/atelier/env-cron.txt 2>&1
```

```text
HOME=/home/veille
LANG=en_US.UTF-8
LOGNAME=veille
PATH=/usr/bin:/bin:/usr/sbin:/sbin
PWD=/home/veille
SHELL=/bin/sh
USER=veille
```

몇 가지 `XDG_*` 변수를 포함해 전부 14개뿐입니다. 반면 일반 로그인 세션에는 약 20개의 변수가 설정되어 있으며 `PATH`도 훨씬 깁니다.

```text
/home/veille/.local/bin:/home/veille/bin:/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/sbin
```

기억해야 할 세 가지 차이점이 있습니다.

- cron의 `PATH`에는 직접 작성한 스크립트를 주로 두는 `/usr/local/bin`과 `/usr/local/sbin`이 **모두 빠져 있습니다**.
- `SHELL`이 `/bin/bash`가 아니라 `/bin/sh`이므로, `[[ ]]`나 `source` 같은 bash 전용 문법이 보장되지 않습니다.
- `/etc/profile`이나 `~/.bashrc`에서 설정하는 `MAIL`, `HISTSIZE`, 애플리케이션 전용 환경 변수는 전혀 로드되지 않습니다.

같은 명령어를 절대 경로 없이 작성하면 어떻게 실패하는지 바로 확인할 수 있습니다.

```bash
* * * * * inventaire >> /var/tmp/atelier/chemin-relatif.log 2>&1
```

```text
/bin/sh: line 1: inventaire: command not found
```

따라서 **모든 곳에 절대 경로를 사용**하는 것을 원칙으로 삼으세요. 만약 스크립트 자체를 수정할 수 없다면 crontab 상단, 작업 항목들보다 앞쪽에 환경 변수를 명시적으로 선언하면 됩니다.

```text
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
```

### 리다이렉션하지 않은 출력이 향하는 곳

cron 작업에는 연결된 터미널이 없습니다. 기본적으로 출력은 `MAILTO`에 지정된 수신자에게 이메일로 전송됩니다(`/etc/crontab`의 기본값은 `MAILTO=root`). 이 머신에는 메일 에이전트가 설치되어 있지 않습니다.

```bash
rpm -q postfix s-nail
```

```text
package postfix is not installed
package s-nail is not installed
```

그렇다고 출력이 그냥 사라지지는 않습니다. `cronie`가 출력을 `CMDOUT` 라벨을 붙여 저널에 복사해 남깁니다. `* * * * * /bin/echo "bilan pret"` 항목을 실행하면 다음과 같이 기록됩니다.

```text
CROND[22872]: (veille) CMD (/bin/echo "bilan pret")
CROND[22857]: (veille) CMDOUT (bilan pret)
```

실제로 확인해 보면, crontab 상단에 `MAILTO=""`를 설정하더라도 이 `CMDOUT` 줄은 **사라지지 않습니다**. `MAILTO`는 메일 발송만 제어할 뿐 저널 기록에는 영향을 주지 않기 때문입니다. 출력을 제어하는 유일한 방법은 직접 리다이렉션하는 것입니다. 출력을 보존하려면 `>> /var/tmp/atelier/inventaire.log 2>&1`, 버리려면 `> /dev/null 2>&1`을 붙이세요.

마지막으로 큰 실수로 이어지기 쉬운 세부 사항이 하나 있습니다. crontab에서 `%` 기호는 "명령어 종료, 뒤따르는 내용은 표준 입력으로 전달"을 뜻합니다. 아래 두 줄과 저널에 기록되는 결과를 비교해 보세요.

```text
* * * * * /bin/date "+%F"  >> /var/tmp/atelier/pourcent-brut.log 2>&1
* * * * * /bin/date "+\%F" >> /var/tmp/atelier/pourcent-echappe.log 2>&1
```

```text
CROND[22742]: (veille) CMD (/bin/date "+)
CROND[22722]: (veille) CMDOUT (/bin/sh: -c: line 1: unexpected EOF while looking for matching `"')
CROND[22786]: (veille) CMD (/bin/date "+%F" >> /var/tmp/atelier/pourcent-echappe.log 2>&1)
```

첫 번째 줄은 `%` 위치에서 잘려 버렸습니다. 뒤쪽의 리다이렉션마저 사라졌고 파일도 생성되지 않습니다. 반면 `\%`로 이스케이프한 두 번째 줄은 정상적으로 `2026-07-22`를 파일에 기록합니다. crontab 안에서는 **모든** `%`를 이스케이프하세요.

### cron이 거부하는 조건과 실습 환경 원복 방법

`/etc/cron.d/`에 세 개의 파일을 두고 3분 동안 관찰하면 서로 다른 결과가 나타납니다.

| 파일 | 권한 | 결과 |
|---|---|---|
| `atelier-systeme` | `0644` | 실행됨 |
| `atelier.avec.point` | `0644` | **마찬가지로 실행됨** |
| `atelier-droits` | `0666` | 실행되지 않음 |

> 널리 알려진 통념과 달리 `cronie`는 `/etc/cron.d/` 안에서 이름에 점(`.`)이 들어간 파일을 거부하지 **않습니다**. 실제로 `atelier.avec.point`는 세 줄의 로그를 정상적으로 기록했습니다. 반면 소유자 외 다른 사용자에게 쓰기 권한이 열려 있는 파일은 조용히 넘어가지 않고 명시적으로 거부합니다.

```text
crond[1081]: (root) BAD FILE MODE (/etc/cron.d/atelier-droits)
```

이 메시지는 `journalctl -u crond`로도 확인할 수 있는 드문 로그 중 하나입니다. `/etc/cron.d/`에 두는 파일은 반드시 `0644 root:root`로 설정하세요.

주기별 디렉터리의 실행 대상 선별은 `run-parts` 규칙을 따르며, 정각까지 기다리지 않고도 어떤 파일이 실행될지 미리 확인할 수 있습니다.

```bash
sudo run-parts --test /etc/cron.hourly
```

```text
/etc/cron.hourly/0anacron
/etc/cron.hourly/atelier-menage
/etc/cron.hourly/atelier-menage.sh
```

권한이 `0644`인 네 번째 파일 `atelier-non-exec`은 목록에 나타나지 않습니다. **실행 비트가 필수**이기 때문입니다. 반면 `.sh` 확장자를 가진 파일은 통과했습니다.

> 연계 가이드에는 `run-parts`가 점(`.`)이 포함된 파일명을 무시한다고 적혀 있습니다. 하지만 이곳에 설치된 버전(`crontabs` 패키지)에서는 그렇지 않습니다. `/usr/bin/run-parts` 스크립트를 직접 읽어 보면 제외되는 접미사가 고정 목록(`.rpmsave`, `.rpmorig`, `.rpmnew`, `.swp`, `.cfsaved`, `,v` 및 `~`나 `,`로 끝나는 이름)으로 정해져 있습니다. 점 포함 파일 무시 규칙은 Debian의 동작이며 이곳의 규칙이 아닙니다. 그래도 확장자는 배포판 간 이식성이 없으므로 가급적 붙이지 않는 것이 좋습니다.

cron은 사용자 접근도 제어합니다. `/etc/cron.allow`와 `/etc/cron.deny` 파일이 `crontab` 명령어 사용 권한을 필터링합니다. `veille` 계정으로 세 가지 상태를 테스트한 결과는 다음과 같습니다.

| 파일 상태 | `veille` 계정의 `crontab -l` 결과 |
|---|---|
| `cron.deny`가 존재하고 비어 있으며 `cron.allow`는 없음 | crontab 목록 표시 |
| 두 파일 모두 없음 | `You (veille) are not allowed to use this program` |
| `cron.allow`에 `root`만 기재됨 | `You (veille) are not allowed to use this program` |

두 번째 경우는 RHEL 계열 배포판의 기본 정책을 보여 줍니다. 두 파일이 모두 없으면 오직 root만 cron을 사용할 수 있습니다. AlmaLinux에서 일반 사용자가 기본적으로 cron을 쓸 수 있는 이유는 **비어 있는** `/etc/cron.deny` 파일을 기본으로 제공하기 때문이므로, 이 파일을 함부로 삭제하지 마세요.

정리 작업을 할 때 주의할 명령어가 있습니다. `crontab -r`은 확인 절차 없이 전체 테이블을 삭제해 버리는데, 키보드에서 `r` 키는 `e` 키 바로 옆에 있습니다. `cronie`는 이런 실수를 완화하기 위해 백업 복사본을 남겨 두며, `sudo -u veille crontab -r`을 실행하면 그 경로를 스스로 안내합니다.

```text
Backup of veille's previous crontab saved to /home/veille/.cache/crontab/crontab.bak
```

하지만 모든 환경에 이런 안전장치가 있는 것은 아닙니다. 변경 전에는 `crontab -l > ~/crontab-sauvegarde.txt`로 백업하고, 필요할 때 `crontab ~/crontab-sauvegarde.txt`로 복원하는 습관을 들이세요. 시연 환경 전체를 원복하고 확인하는 명령은 다음과 같습니다.

```bash
sudo -u veille crontab -r
sudo rm -f /etc/cron.d/atelier-* /usr/local/sbin/inventaire
sudo rm -rf /var/tmp/atelier
sudo userdel -r veille
sudo crontab -l -u veille    # no crontab for veille
ls /etc/cron.d/              # 0hourly만 남아 있음
```

잊고 방치한 매분 실행 작업은 서버에 남길 수 있는 최악의 유산입니다. 마지막 두 줄의 확인 단계는 절대 생략하지 마세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 아무것도 실행되지 않고 `CMD` 줄도 없음 | `crond` 중지 상태(`systemctl status crond` 확인) |
| `journalctl -u crond` 출력이 비어 보임 | 잘못된 필터 사용(`_COMM=crond` 또는 `/var/log/cron` 사용) |
| `Invalid crontab file, can't install.` | 시간 필드가 5개 미만이거나 값이 허용 범위를 벗어남 |
| 작업 로그에 `command not found` 발생 | cron의 축소된 `PATH` 때문(절대 경로 사용) |
| 터미널에서는 동작하지만 cron에서는 실패 | 프로필 환경 변수 부재, `SHELL=/bin/sh` 환경 |
| `CMD (...)`에서 명령어가 중간에 잘림 | 이스케이프하지 않은 `%` 존재(`\%`로 작성) |
| `/etc/cron.d/`의 파일이 무시됨 | 과도한 파일 권한(저널에서 `BAD FILE MODE` 확인) |
| `/etc/cron.hourly/`의 스크립트가 실행되지 않음 | 실행 비트 누락(`run-parts --test`로 확인) |
| `You (…) are not allowed to use this program` | `/etc/cron.allow` 또는 `/etc/cron.deny` 접근 제한 |
| 출력 흔적을 찾을 수 없음 | 리다이렉션과 메일 에이전트 모두 없음(`CMDOUT` 줄 확인) |
