# 실습 — systemd 타이머로 반복 작업 예약

## 핵심 복습

[**systemd 타이머 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/timers/) (영문)

`.timer` 유닛은 정해진 일정에 따라 `.service` 유닛을 실행합니다. 연결되는 서비스는 대개 `Type=oneshot`으로 정의하며, 타이머 유닛의 `[Timer]` 섹션에는 `OnCalendar=`을, `[Install]` 섹션에는 `WantedBy=timers.target`을 선언합니다. `systemctl daemon-reload`로 새 유닛을 반영한 뒤 `enable --now`로 즉시 시작하면서 영구 활성화합니다. 다음 실행 예정 시각은 `systemctl list-timers`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 시스템 부하(load)를 `/var/tmp/releve-charge.log`에 기록하는 `releve-charge` 타이머를 구성합니다. 실제 챌린지에서는 다른 유닛 이름, 다른 작업, 다른 일정을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 전체 절차를 익히고 타이머가 실제로 동작함을 증명하는 방법을 배우는 것입니다. 아래의 모든 출력 결과는 **systemd 257**이 동작하는 **AlmaLinux 10** VM에서 직접 실행해 얻은 것입니다.

### 유닛을 작성하기 전에 일정부터 검증하기

`systemd-analyze calendar`는 `OnCalendar=` 표현식을 받아 정규화하고 **다음 실행 시점**을 계산해 줍니다. 유닛 파일을 만들기 전에 가장 먼저 수행해야 할 단계입니다.

```bash
systemd-analyze calendar 'Mon..Fri *-*-* 08:00'
```

```text
  Original form: Mon..Fri *-*-* 08:00
Normalized form: Mon..Fri *-*-* 08:00:00
    Next elapse: Thu 2026-07-23 08:00:00 UTC
       From now: 16h left
```

`--iterations=3` 옵션을 추가하면 이어지는 실행 시점까지 함께 보여 주므로 첫 실행뿐 아니라 전체 **반복 주기**까지 검증할 수 있습니다. 도구로 확인한 대표적인 표현식은 다음과 같습니다.

| 표현식 | 정규화 형식 | 의미 |
|---|---|---|
| `daily` | `*-*-* 00:00:00` | 매일 자정 |
| `hourly` | `*-*-* *:00:00` | 매시 정각 |
| `Sat *-*-* 22:00:00` | 동일 | 매주 토요일 22:00 |
| `*:*:0/30` | `*-*-* *:*:00/30` | 30초마다 |

**시간대는 사소한 세부 사항이 아닙니다.** `Next elapse`는 사용자의 현지 시간대가 아니라 머신의 시간대를 기준으로 계산됩니다. 이 머신에서 `timedatectl`을 조회하면 `Time zone: UTC (UTC, +0000)`이 반환됩니다. 따라서 `OnCalendar=*-*-* 03:00:00`은 03:00 UTC에 실행되며, 프랑스 서머타임 기준으로는 오전 05:00에 해당합니다. `CEST` 시간대 머신에서 작성된 연계 가이드에는 `systemd-analyze calendar` 출력에 `(in UTC):` 줄이 추가로 보이지만, 여기서는 이미 로컬 시각이 UTC이므로 그 줄이 나타나지 **않습니다**. 머신의 시간대가 원하는 기준과 다르다면 `OnCalendar` 표현식 끝에 시간대를 명시할 수 있으며 계산도 그에 맞춰 수행됩니다.

```text
$ systemd-analyze calendar '*-*-* 03:00:00 Europe/Paris'
Normalized form: *-*-* 03:00:00 Europe/Paris
    Next elapse: Thu 2026-07-23 01:00:00 UTC
```

마지막으로 이 도구는 해석할 수 없는 구문을 **거부**하며, 바로 그 점이 핵심 가치입니다. 가장 흔한 실수는 `OnCalendar`에 cron 문법을 그대로 적는 것입니다.

```text
$ systemd-analyze calendar '*/15 * * * *'
Failed to parse calendar specification '*/15 * * * *': Invalid argument
```

이 경우 종료 코드 `1`을 반환합니다. 프랑스어로 요일을 적거나(`Lun *-*-* 06:00:00`) 존재하지 않는 시각(`*-*-* 25:00:00`)을 입력해도 동일하게 거부됩니다.

### `.service`와 `.timer` 유닛 쌍 구성하기

`/etc/systemd/system/` 아래에 두 개의 파일을 생성합니다. 먼저 **수행할 작업**을 정의하는 `oneshot` 서비스입니다. 시작해서 작업을 수행하고 종료됩니다.

```ini
# /etc/systemd/system/releve-charge.service
[Unit]
Description=Releve de la charge systeme

[Service]
Type=oneshot
ExecStart=/usr/local/bin/releve-charge.sh
```

권한을 `0755`로 부여한 실행 스크립트는 다음과 같습니다.

```bash
#!/usr/bin/bash
set -euo pipefail
printf "%s charge=%s\n" "$(date -Is)" "$(cut -d' ' -f1-3 /proc/loadavg)" >> /var/tmp/releve-charge.log
echo "releve ajoute a /var/tmp/releve-charge.log"
```

이어서 동일한 기본 이름을 가진 타이머 유닛에 **실행 일정**을 정의합니다.

```ini
# /etc/systemd/system/releve-charge.timer
[Unit]
Description=Declenche le releve de charge toutes les 30 secondes

[Timer]
OnCalendar=*:*:0/30

[Install]
WantedBy=timers.target
```

`releve-charge.timer`가 `releve-charge.service`를 트리거하는 것은 순전히 **이름 지정 규칙** 덕분입니다. 그 외에 둘을 연결하는 설정은 없습니다. 다른 이름의 서비스를 연결하려면 `[Timer]` 섹션에 `Unit=` 지시어를 명시해야 합니다.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now releve-charge.timer
```

```text
Created symlink '/etc/systemd/system/timers.target.wants/releve-charge.timer' → '/etc/systemd/system/releve-charge.timer'.
```

활성화해야 하는 대상은 서비스가 아니라 **타이머**입니다. 서비스에는 `[Install]` 섹션이 없으므로 활성화할 항목 자체가 없습니다.

```text
$ systemctl is-enabled releve-charge.service releve-charge.timer
static
enabled
```

`static`은 "로드할 수는 있지만 단독으로 활성화할 수는 없음"을 뜻합니다. `systemctl enable releve-charge.service`를 시도하면 아무 작업도 수행하지 않고 긴 경고(`The unit files have no installation config...`)만 출력됩니다. 설정 오류가 아니라 타이머로 구동되는 서비스의 정상적인 동작입니다.

### 타이머 실행 직접 확인하기

타이머를 선언해 두기만 해서는 아무것도 증명되지 않습니다. `systemctl list-timers`를 실행하면 다음 실행 시각과 마지막 실행 시각을 확인할 수 있습니다.

```text
$ systemctl list-timers releve-charge.timer
NEXT                        LEFT LAST                        PASSED UNIT                ACTIVATES
Wed 2026-07-22 15:14:00 UTC  18s Wed 2026-07-22 15:13:34 UTC 7s ago releve-charge.timer releve-charge.service
```

> 인자 없이 `systemctl list-timers`를 실행하면 **활성** 상태의 타이머만 표시됩니다. 로드되었지만 비활성 상태인 타이머까지 모두 보려면 `--all` 옵션을 추가하세요. 시작에 실패한 타이머는 바로 그 목록에서 찾을 수 있습니다.

**서비스**의 저널에는 매 실행 기록이 남습니다. `-o short-precise` 옵션을 붙이면 밀리초 단위까지 출력되며, 다음 절에서 이 정보가 유용하게 쓰입니다.

```text
$ journalctl -u releve-charge.service --since '-3min' -o short-precise
Jul 22 15:12:32.142488 atelier systemd[1]: Starting releve-charge.service...
Jul 22 15:12:32.154136 atelier releve-charge.sh[20009]: releve ajoute a /var/tmp/releve-charge.log
Jul 22 15:12:32.155840 atelier systemd[1]: Finished releve-charge.service...
[...]
Jul 22 15:13:34.504436 atelier systemd[1]: Starting releve-charge.service...
Jul 22 15:13:34.513676 atelier releve-charge.sh[20030]: releve ajoute a /var/tmp/releve-charge.log
```

스크립트의 `echo` 출력은 별도 리다이렉션 없이도 저널에 자동으로 기록됩니다. 서비스의 표준 출력이 journald로 전달되기 때문입니다. 이는 cron이 제공하지 못하는 장점입니다. 마지막으로 실제로 기록된 결과 파일이 가장 확실한 증거입니다.

```text
2026-07-22T15:12:32+00:00 charge=0.00 0.00 0.00
2026-07-22T15:13:06+00:00 charge=0.00 0.00 0.00
2026-07-22T15:13:34+00:00 charge=0.00 0.00 0.00
```

### cron으로는 할 수 없는 기능들

**`AccuracySec` — 타이머가 늦게 시작되는 이유.** 방금 확인한 타임스탬프를 다시 살펴보세요. 일정은 15:12:30, 15:13:00, 15:13:30으로 지정했는데 실제 서비스는 15:12:32, 15:13:06, 15:13:34에 시작되었습니다. 매번 일정하지 않게 2초에서 6초씩 늦어졌습니다. 시계 오차가 아니라 의도된 설정 때문입니다.

```text
$ systemctl show releve-charge.timer -p AccuracyUSec -p RandomizedDelayUSec -p Persistent
AccuracyUSec=1min
RandomizedDelayUSec=0
Persistent=no
```

기본적으로 systemd는 여러 타이머의 깨어남을 묶어 프로세서 전력을 절약하기 위해 **1분**의 오차 범위를 허용합니다. `[Timer]` 섹션에 `AccuracySec=1s`를 추가하고 `daemon-reload`와 `restart`를 실행하면 트리거 시점이 초 단위로 정확해집니다(15:14:00.226, 15:14:30.226, 15:15:00.226). 매분 정각에 정확히 실행되는 cron에 익숙한 사용자들이 가장 당황하는 부분입니다.

**`RandomizedDelaySec` — 실행 시점을 분산하는 기능.** 같은 타이머에 `RandomizedDelaySec=5s`를 지정하면 15:16:30, 15:17:00, 15:17:30으로 예정된 세 번의 실행이 각각 15:16:31.2, 15:17:02.0, 15:17:34.2에 시작됩니다. 매번 다른 무작위 지연 시간이 적용됩니다. 수십 대의 서버가 모두 03:00에 깨어나 백업을 시작하는 환경에서 백업 서버가 과부하로 무너지는 일을 막아 주는 핵심 기능입니다.

**`Persistent=true` — 놓친 실행을 보충하는 기능.** 이 메커니즘은 타이머가 시작되는 즉시 `/var/lib/systemd/timers/` 아래에 생성되는 타임스탬프 파일을 기반으로 동작합니다.

```text
$ sudo ls -l /var/lib/systemd/timers/
-rw-r--r--. 1 root root 0 Jul 22 13:50 stamp-logrotate.timer
-rw-r--r--. 1 root root 0 Jul 22 15:16 stamp-releve-charge.timer
```

파일 크기는 **0바이트**입니다. 마지막 실행 시각은 파일 내용이 아니라 `mtime` 속성에 저장됩니다. 타이머가 시작될 때 systemd는 이 시각을 일정과 비교해 놓친 실행이 있다면 즉시 서비스를 실행합니다. 머신을 재부팅하지 않고도 타임스탬프를 과거로 돌려 이를 직접 확인할 수 있습니다. `OnCalendar=daily`와 `Persistent=true`가 설정된 타이머에서 다음을 실행해 보겠습니다.

```bash
sudo systemctl stop releve-charge.timer
sudo touch -d '2 days ago' /var/lib/systemd/timers/stamp-releve-charge.timer
sudo systemctl start releve-charge.timer      # 현재 시각 15:20:31
```

```text
Jul 22 15:20:31.118653 atelier systemd[1]: Starting releve-charge.service...
Jul 22 15:20:31.124488 atelier systemd[1]: Finished releve-charge.service...
```

다음 정규 실행 예정 시각은 자정이지만, `start`를 실행한 **바로 그 순간**에 서비스가 즉시 실행되었습니다. `Persistent=true`가 없으면 똑같이 조작해도 아무 일도 일어나지 않고 타임스탬프조차 다시 읽지 않습니다. 파일의 `mtime`은 이틀 전 그대로 남아 있으며 서비스는 조용히 자정을 기다립니다.

> 워크숍 VM을 재부팅할 수 없어 **머신 부팅 시점**의 보충 실행은 직접 관찰하지 못했습니다. 여기서 검증한 것은 디스크의 타임스탬프 파일, 타이머 활성화 시 일정과의 비교, 그에 따른 즉시 실행이라는 핵심 메커니즘 자체입니다. 부팅 시에도 systemd는 정확히 같은 로직을 적용합니다.

### 서비스가 실패했을 때의 동작

이번에는 존재하지 않는 디렉터리에 기록하도록 스크립트를 일부러 망가뜨려 보겠습니다. 예상 밖의 결과가 나옵니다.

```text
     Active: inactive (dead) since Wed 2026-07-22 15:18:31 UTC
    Process: 20373 ExecStart=/usr/local/bin/releve-charge.sh (code=exited, status=0/SUCCESS)

Jul 22 15:18:31 atelier releve-charge.sh[20373]: /usr/local/bin/releve-charge.sh: line 2: /srv/archives/releve-charge.log: No such file or directory
Jul 22 15:18:31 atelier systemd[1]: Finished releve-charge.service...
```

**아무것도 기록되지 않았는데도 `SUCCESS`로 표시됩니다.** systemd는 오직 프로세스의 종료 코드만으로 성공 여부를 판단하며, 셸 스크립트는 기본적으로 **마지막** 명령어의 종료 코드를 반환합니다. 여기서는 마지막 `echo`가 성공했기 때문에 전체가 성공으로 처리되었습니다. 스크립트 상단에 `set -euo pipefail`을 추가하면 첫 번째 실패 명령에서 즉시 중단되어 판정 결과가 달라집니다.

```text
× releve-charge.service - Releve de la charge systeme
     Active: failed (Result: exit-code) since Wed 2026-07-22 15:19:33 UTC
    Process: 20423 ExecStart=/usr/local/bin/releve-charge.sh (code=exited, status=1/FAILURE)
```

유닛은 관리자가 해제하기 전까지 실패 상태로 남아 있으므로, 언제든 조회할 수 있는 실패 목록에 기록됩니다.

```text
$ systemctl list-units --failed
● releve-charge.service loaded failed failed Releve de la charge systeme
```

아무도 읽지 않는 이메일만 보내고 끝나는 cron과의 결정적인 차이점입니다. 원인을 수정한 뒤에는 `sudo systemctl reset-failed releve-charge.service`로 실패 표시를 초기화합니다.

**반면 잘못된 일정은 이론과 다르게 동작합니다.** systemd 257에서는 잘못된 `OnCalendar` 설정이 조용히 넘어가지 않습니다. `enable --now`가 실패하고 타이머가 시작을 거부합니다.

```text
Failed to start essai-syntaxe.timer: Unit essai-syntaxe.timer has a bad unit file setting.
     Loaded: bad-setting (Reason: Unit essai-syntaxe.timer has a bad unit file setting.)
    Trigger: n/a
```

하지만 유효한 일정이 **최소 하나 이상** 함께 들어 있으면 이야기가 달라집니다. 잘못된 줄만 조용히 무시된 채 타이머는 정상적으로 시작되며, 오직 `systemd-analyze verify`로만 오류를 잡아낼 수 있습니다.

```text
$ systemd-analyze verify essai-syntaxe.timer
/etc/systemd/system/essai-syntaxe.timer:6: Failed to parse calendar specification, ignoring: Lun *-*-* 06:00:00
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `list-timers` 목록에 타이머가 보이지 않음 | 타이머가 비활성 상태(`--all` 옵션으로 조회) |
| `Loaded: bad-setting` | 타이머의 유일한 `OnCalendar` 값이 잘못되어 systemd가 유닛을 거부함 |
| 타이머는 동작하지만 일부 일정이 무시되는 것 같음 | 여러 줄 중 잘못된 `OnCalendar` 줄이 섞여 있음(`systemd-analyze verify` 실행) |
| 파일을 생성했는데 유닛이 존재하지 않음 | `systemctl daemon-reload` 미실행 |
| 서비스가 몇 초 늦게 실행됨 | `AccuracySec`(기본값 1분) 또는 `RandomizedDelaySec` 설정 |
| 서비스가 예상과 다른 시각에 실행됨 | 머신 시간대 차이(`timedatectl` 확인 또는 `OnCalendar`에 시간대 명시) |
| 작업은 실패했는데 `status=0/SUCCESS`로 표시됨 | 스크립트가 오류를 가림(`set -euo pipefail` 추가) |
| `Active: failed` | `journalctl -u <name>.service`로 원인 확인 후 수정, `systemctl reset-failed` 실행 |
| 머신 종료 후 놓친 작업이 보충 실행되지 않음 | `[Timer]` 섹션에 `Persistent=true` 누락 |
| `systemctl enable <name>.service`가 경고를 출력함 | 정상 동작(서비스는 `static`이며 활성화 대상은 **타이머**) |

예정 시각까지 기다리지 않고 작업만 즉시 테스트하려면 타이머를 거치지 않고 `sudo systemctl start releve-charge.service`로 서비스를 직접 실행하면 됩니다.

### 실습 환경 원복

잊고 방치한 타이머는 계속 실행됩니다. 완전히 제거하려면 다음 네 단계를 순서대로 진행합니다.

```bash
sudo systemctl disable --now releve-charge.timer
sudo rm -f /etc/systemd/system/releve-charge.timer /etc/systemd/system/releve-charge.service
sudo systemctl daemon-reload
sudo systemctl reset-failed
```

`disable --now`는 타이머를 중지하는 **동시에** `timers.target.wants/` 안의 심볼릭 링크까지 제거합니다. `rm`만 실행해서는 이 링크가 정리되지 않습니다. 마지막으로 두 가지 확인 단계를 반드시 실행하세요. `systemctl list-timers --all`과 `systemctl list-units --failed`입니다. `/var/lib/systemd/timers/` 아래의 `stamp-<name>.timer` 파일은 유닛을 삭제한 뒤에도 남아 있는데, 시스템에 해를 끼치지는 않지만 깔끔한 초기 상태로 되돌리려면 함께 삭제하는 편이 좋습니다.
