# 실습 — 크래시 루프에 빠진 systemd 서비스 진단

## 핵심 복습

[**systemd로 시작되지 않는 Linux 서비스 트러블슈팅**](https://www.stephane-robert.info/en/docs/linux/troubleshoot/service-wont-start/) (영문)

`ExecStart`가 매번 같은 이유로 실패하는데 `Restart=` 지시어가 끝없이 다시 시작하도록 설정되어 있으면 서비스는 재시작 루프에 빠집니다. 연계 가이드에서는 트러블슈팅을 다섯 단계로 정리합니다. 상태 확인, 로그 확인, 설정 점검, 수정, 재시작 및 검증입니다. 대부분의 장애는 `systemctl status`와 `journalctl` 두 명령어로 원인을 파악할 수 있습니다. 이때 종료 코드가 진단의 방향을 결정합니다. 125 미만이면 프로그램 자체에서 반환한 오류이고, 200 이상이면 systemd가 실행 환경을 준비하는 과정에서 실패한 것이므로 프로그램이 아니라 유닛 설정에 오류가 있습니다.

## 개념 및 실습 강의

아래 예시는 실습용 머신에 시연을 위해 만든 `releve-metriques` 서비스를 기준으로 설명합니다. 실제 챌린지에서는 이름도 다르고 장애 유형도 다른 별도의 서비스가 주어집니다. 여기서 응용해야 할 것은 특정 복구 명령어가 아니라 로그와 상태를 읽는 순서입니다.

### 세 가지 확인 절차, 항상 같은 순서로

이 실습은 하나의 방법론을 다룹니다. 절차는 세 단계로 압축되며, 명령어 자체만큼이나 실행 순서가 중요합니다.

1. `systemctl status <unit>` 명령으로 현재 상태, 종료 코드, 최근 저널 로그 10줄을 확인합니다.
2. `journalctl -u <unit> -b --no-pager` 명령으로 현재 부팅에서 발생한 해당 유닛의 전체 저널을 조회합니다.
3. 저널에서는 마지막이 아니라 **최초** 오류 메시지를 찾습니다.

이 세 번째 규칙이 입문자와 실무자를 가르는 핵심입니다. 실습 머신에서 실제로 관찰한 결과로 그 이유를 확인해 보겠습니다. `releve-metriques` 서비스가 루프를 돌고 있을 때 저널의 끝부분은 다음과 같습니다.

```text
Jul 22 15:47:16 atelier systemd[1]: releve-metriques.service: Scheduled restart job, restart counter is at 4.
Jul 22 15:47:18 atelier systemd[1]: releve-metriques.service: Scheduled restart job, restart counter is at 5.
Jul 22 15:47:18 atelier systemd[1]: releve-metriques.service: Start request repeated too quickly.
Jul 22 15:47:18 atelier systemd[1]: Failed to start releve-metriques.service - Releve de metriques (atelier).
```

이 네 줄은 장애 원인을 전혀 알려 주지 않습니다. 루프가 끝난 상황, 즉 다섯 번째 시도의 증상만 보여 줄 뿐입니다. 실제 원인은 같은 저널의 맨 앞부분에 기록되어 있습니다.

```text
Jul 22 15:47:12 atelier systemd[1]: Started releve-metriques.service - Releve de metriques (atelier).
Jul 22 15:47:12 atelier releve-metriques[1338]: erreur: fichier de configuration illisible: /etc/releve-metriques.conf
Jul 22 15:47:12 atelier systemd[1]: releve-metriques.service: Main process exited, code=exited, status=78/CONFIG
```

따라서 `tail`이 아니라 항상 `journalctl -u <unit> -b --no-pager | head -20`을 실행하는 습관을 들여야 합니다.

> **저널이 재부팅 이후에도 항상 보존되는 것은 아닙니다.** 실습 머신에는
> `/var/log/journal` 디렉터리가 없으므로 저널이 메모리에만 유지되며,
> `journalctl --list-boots`에서도 현재 부팅 기록 하나만 확인됩니다. 즉, 머신을
> 재부팅하면 장애의 증거가 모두 사라집니다. 따라서 반드시 재부팅 **이전에**
> 진단해야 하며, `ls -d /var/log/journal` 명령으로 저널 영속성 여부를 먼저
> 확인하세요.

### 시그니처 1: 바이너리를 실행하지 못한 경우 (`203/EXEC`)

첫 번째 장애 유형은 유닛의 `ExecStart`가 존재하지 않는 경로를 가리키는 경우입니다.

```bash
systemctl status releve-metriques.service
```

```text
● releve-metriques.service - Releve de metriques (atelier)
     Loaded: loaded (/etc/systemd/system/releve-metriques.service; disabled; preset: disabled)
     Active: activating (auto-restart) (Result: exit-code) since Wed 2026-07-22 15:43:22 UTC; 809ms ago
    Process: 3530 ExecStart=/usr/local/sbin/releve-metriques (code=exited, status=203/EXEC)
   Main PID: 3530 (code=exited, status=203/EXEC)
```

여기서 세 가지 단서를 한눈에 읽을 수 있습니다. `activating (auto-restart)`는 서비스가 안정화되지 못하고 systemd가 재시도 사이에 머물러 있음을 뜻하고, `Result: exit-code`는 프로세스가 외부에서 강제 종료된 것이 아니라 스스로 종료되었음을 나타내며, 마지막으로 `status=203/EXEC`가 핵심 오류 코드입니다. 저널을 확인하면 원인이 명확히 드러납니다.

```text
(etriques)[3527]: releve-metriques.service: Unable to locate executable '/usr/local/sbin/releve-metriques': No such file or directory
(etriques)[3527]: releve-metriques.service: Failed at step EXEC spawning /usr/local/sbin/releve-metriques: No such file or directory
```

함정에 주의하세요. 같은 `203/EXEC` 코드라도 서로 다른 두 가지 원인을 포함합니다. 스크립트 파일을 배치했지만 실행 비트를 부여하지 않은 경우(`-rw-r--r--`)에도 종료 코드는 동일하지만, 오류 메시지가 달라집니다.

```text
(etriques)[3720]: releve-metriques.service: Unable to locate executable '/usr/local/sbin/releve-metriques': Permission denied
```

`No such file or directory`는 경로 오류를, `Permission denied`는 권한 모드 오류를 가리킵니다. 따라서 종료 코드만으로는 부족하며, 반드시 코드와 메시지를 함께 보고 판단해야 합니다.

### 시그니처 2: 프로그램이 설정을 거부한 경우

스크립트에 실행 권한을 부여해도 루프는 계속되지만, 시그니처가 완전히 달라집니다.

```text
    Process: 3798 ExecStart=/usr/local/sbin/releve-metriques (code=exited, status=78)
   Main PID: 3798 (code=exited, status=78)
```

```text
releve-metriques[3795]: erreur: fichier de configuration illisible: /etc/releve-metriques.conf
systemd[1]: releve-metriques.service: Main process exited, code=exited, status=78/CONFIG
```

여기서 종료 코드는 **125 미만**이므로 systemd가 아니라 프로그램 자체에서 반환한 것입니다. 함께 기록된 메시지도 프로그램이 직접 출력한 것입니다(`systemd[1]` 대신 `releve-metriques[3795]` 접두사가 붙어 있음에 주목하세요). 바로 이 메시지가 어떤 파일이 없는지 알려 줍니다. 유용한 세부 차이로, `systemctl status`는 숫자 그대로 `78`만 표시하지만 저널은 systemd가 `sysexits.h` 규약을 알고 있기 때문에 `78/CONFIG`로 해석해 보여 줍니다.

파일은 존재하지만 내용이 잘못된 경우에도 동일한 종료 코드가 나오고 메시지만 바뀝니다. `/etc/releve-metriques.conf`에 키 이름을 잘못 기재하면 다음과 같이 기록됩니다.

```text
releve-metriques[3835]: erreur: cle intervalle absente ou non numerique dans /etc/releve-metriques.conf (lu: '')
```

즉, 종료 코드가 애플리케이션 코드라면 프로그램의 저널 로그가 유일하게 유효한 정보원이며, 프로그램이 기대하는 조건을 직접 읽어 확인해야 합니다(`systemctl cat <unit>` 명령으로 `ExecStart` 경로를 확인한 뒤 해당 파일을 열어 볼 수 있습니다).

### 시그니처 3: systemd가 실행 환경을 준비하지 못한 경우 (`217/USER`, `200/CHDIR`)

세 번째 유형은 프로그램이 아예 시작조차 하지 못하고 그 이전에 systemd가 실패하는 경우입니다. 유닛에 존재하지 않는 작업 디렉터리를 추가하면 다음과 같이 출력됩니다.

```text
    Process: 3960 ExecStart=/usr/local/sbin/releve-metriques (code=exited, status=200/CHDIR)
```

```text
(etriques)[3957]: releve-metriques.service: Changing to the requested working directory failed: No such file or directory
(etriques)[3957]: releve-metriques.service: Failed at step CHDIR spawning /usr/local/sbin/releve-metriques: No such file or directory
```

여기에 머신에 존재하지 않는 `User=`까지 추가로 지정하면 다음과 같습니다.

```text
    Process: 4066 ExecStart=/usr/local/sbin/releve-metriques (code=exited, status=217/USER)
```

```text
(etriques)[4064]: releve-metriques.service: Failed to determine user credentials: No such process
(etriques)[4064]: releve-metriques.service: Failed at step USER spawning /usr/local/sbin/releve-metriques: No such process
```

여기서 두 가지 교훈을 얻을 수 있습니다. 첫째, 실패 단계 이름(`Failed at step USER`, `step CHDIR`, `step EXEC`)이 문제가 된 지시어(`User=`, `WorkingDirectory=`, `ExecStart=`)를 직접 지목합니다. 둘째, 실습 머신에는 두 오류가 동시에 있었는데도 `217/USER` 하나만 보고되었습니다. systemd는 가장 먼저 실패한 단계에서 즉시 중단하기 때문입니다. 따라서 원인 하나를 수정하면 숨어 있던 다음 원인이 드러날 수 있으므로, 수정할 때마다 상태를 다시 확인해야 합니다.

혼동하지 않도록 알아 둘 세부 사항이 하나 더 있습니다. 위 로그 줄의 발신자는 `systemd[1]`이 아니라 `(etriques)[3957]`으로 표시됩니다. 이는 systemd가 방금 포크(fork)한 자식 프로세스의 이름이 잘려 출력된 것일 뿐, 별도의 프로그램이 아닙니다.

### 시간을 아껴 주는 두 가지 도구

**`systemctl show -p <property>`는 실제 적용된 상태를 조회하며**, 디스크에 저장된 파일 내용만 읽는 것이 아닙니다. 이 차이는 이론적인 이야기가 아닙니다. `/etc/systemd/system/<unit>.service.d/` 아래에 배치된 드롭인(drop-in) 조각 파일은 메인 유닛 파일을 수정하지 않고도 동작을 바꿉니다. 실습 머신의 메인 파일에는 `RestartSec=2s`가 적혀 있지만, 실제 적용 상태를 조회하면 다음과 같습니다.

```bash
systemctl show releve-metriques.service -p Restart -p RestartUSec -p FragmentPath -p DropInPaths
```

```text
Restart=always
RestartUSec=1s
FragmentPath=/etc/systemd/system/releve-metriques.service
DropInPaths=/etc/systemd/system/releve-metriques.service.d/10-atelier.conf
```

이 출력에는 두 가지 주의할 점이 있습니다. 조회하는 속성 이름이 유닛 파일의 지시어 이름과 항상 같지는 않다는 점(파일의 `RestartSec=`가 `show`에서는 `RestartUSec=`로 바뀜)과, 오버라이드 존재 여부를 빠르게 확인하는 유일한 수단이 `DropInPaths`라는 점입니다. `systemctl cat <unit>`은 각 조각 파일을 순서대로 보여 주고, `show`는 이를 모두 병합한 최종 결과를 보여 줍니다. `--value` 옵션을 붙이면 값만 출력되므로 스크립트에서 바로 활용하기 좋습니다.

```bash
for p in ActiveState SubState ExecMainStatus NRestarts; do
    printf "%-15s %s\n" "$p" "$(systemctl show releve-metriques.service -p "$p" --value)"
done
```

```text
ActiveState     failed
SubState        failed
ExecMainStatus  78
NRestarts       5
```

**`journalctl -u <unit> -b --no-pager -o short-precise`는 밀리초 단위로 타임스탬프를 표시하므로** 루프의 주기를 한눈에 파악할 수 있습니다.

```text
15:47:15.696923 releve-metriques[1343]: erreur: fichier de configuration illisible: /etc/releve-metriques.conf
15:47:16.957531 releve-metriques[1345]: erreur: fichier de configuration illisible: /etc/releve-metriques.conf
15:47:18.208049 systemd[1]: releve-metriques.service: Scheduled restart job, restart counter is at 5.
15:47:18.208454 systemd[1]: releve-metriques.service: Start request repeated too quickly.
15:47:18.208506 systemd[1]: Failed to start releve-metriques.service - Releve de metriques (atelier).
```

약 1.25초마다 한 주기가 돌다가 결국 중단됩니다. 기본값으로 systemd는 `StartLimitIntervalSec=10s` 창 안에서 최대 `StartLimitBurst=5`회의 시작만 허용하며, 이를 초과하면 재시도를 포기하고 그 사실을 명시적으로 기록한 뒤(`Start request repeated too quickly`) 유닛을 `failed` 상태로 전환합니다. 따라서 서비스가 더 이상 루프를 돌지 않는다고 해서 복구된 것은 아닙니다. 그저 재시도를 포기했을 뿐일 수 있으므로 항상 `NRestarts`와 실제 상태를 함께 확인하세요.

> **재시작 주기가 너무 느리면 제한 횟수에 도달하지 않습니다.** 원본 유닛 파일의
> `RestartSec=2s` 설정에서는 실습 머신이 21회나 재시작되었는데도 안전장치가
> 한 번도 작동하지 않았습니다. 2.25초 주기로는 10초 창 안에서 허용 횟수를
> 초과하지 못하기 때문입니다. 이 경우 서비스는 `failed` 상태로 전환되지 않은 채
> 무한히 맴돌며 `systemctl list-units --failed` 목록에도 나타나지 않습니다.

### `active`와 `enabled`는 다릅니다: 재부팅으로 영속성 검증

복구 작업은 재부팅 후에도 유지되어야 비로소 완료됩니다. 기대하는 설정을 적용하면 서비스는 다시 정상 동작합니다.

```bash
systemctl is-active releve-metriques.service   # active
systemctl is-enabled releve-metriques.service  # disabled
```

이 두 결과는 모순 없이 공존합니다. `is-active`는 현재 상태를, `is-enabled`는 다음 부팅 시 동작을 나타냅니다. 참고로 이 정보는 `systemctl status`의 `Loaded:` 줄에서도 유닛 경로 뒤 괄호 안에 이미 표시되어 있습니다. `systemctl reboot`을 실행해 보면 차이가 명확해집니다.

```text
$ systemctl is-active releve-metriques.service
inactive
$ systemctl is-enabled releve-metriques.service
disabled
```

전날 복구해 둔 서비스가 재부팅과 함께 멈춰 버렸습니다. `enable`은 유닛의 `[Install]` 섹션이 지정하는 디렉터리에 누락된 심볼릭 링크를 생성합니다.

```bash
sudo systemctl enable --now releve-metriques.service
```

```text
Created symlink '/etc/systemd/system/multi-user.target.wants/releve-metriques.service' → '/etc/systemd/system/releve-metriques.service'.
```

두 번째 재부팅 후 동일하게 검증합니다.

```text
$ systemctl is-active releve-metriques.service
active
$ systemctl is-enabled releve-metriques.service
enabled
```

`enable --now`는 `enable`과 `start`를 한 번에 수행합니다. 마지막으로 `is-active`와 `is-enabled`는 스크립트에서 활용할 수 있는 종료 코드도 반환합니다. 긍정 응답이면 `0`, `inactive`이면 `3`, `disabled`이면 `1`을 반환합니다.

### 문제 해결 (트러블슈팅)

| 확인되는 증상 | 점검할 항목 |
|---|---|
| `Active: activating (auto-restart)` | 크래시 루프가 진행 중입니다. 저널의 최초 오류 메시지로 올라가 확인하세요 |
| `status=203/EXEC` + `No such file or directory` | `ExecStart=`에 지정된 경로가 잘못되었습니다 |
| `status=203/EXEC` + `Permission denied` | 바이너리에 실행 비트가 누락되었습니다 |
| `status=200/CHDIR` | `WorkingDirectory=`가 존재하지 않는 디렉터리를 가리킵니다 |
| `status=217/USER` | 유닛의 `User=`에 지정된 사용자가 머신에 존재하지 않습니다 |
| 125 미만의 종료 코드 | 프로그램이 스스로 종료했습니다. 프로그램 자체가 출력한 저널 로그를 확인하세요 |
| `Start request repeated too quickly` | 시작 제한 횟수에 도달해 서비스가 재시도를 포기했습니다 |
| 재부팅 이전의 저널이 보이지 않음 | 휘발성 저널 상태이며 `/var/log/journal` 디렉터리가 없습니다 |
| 유닛을 수정했는데도 변화가 없음 | `daemon-reload`를 누락했거나 드롭인(drop-in)이 우선 적용되고 있습니다(`systemctl show -p DropInPaths`) |

시연용 서비스를 제거하고 깨끗한 상태로 되돌리려면 다음 명령을 실행하세요.

```bash
sudo systemctl disable --now <unit>
sudo rm -f /etc/systemd/system/<unit>.service
sudo rm -rf /etc/systemd/system/<unit>.service.d
sudo systemctl daemon-reload
sudo systemctl reset-failed
systemctl list-units --failed        # 실패한 유닛이 0개로 표시되어야 함
```

`reset-failed`는 `failed` 상태를 해제하고 재시작 카운터를 0으로 초기화합니다. 이 명령을 실행하지 않으면 복구를 마친 유닛도 여전히 실패 상태로 표시될 수 있습니다.
