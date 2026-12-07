# 실습 — systemd 서비스 유닛 생성 및 활성화

## 핵심 복습

[**systemd 서비스 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/systemd/services/) (영문)

`/etc/systemd/system/` 아래에 작성하는 `.service` 유닛은 `[Unit]`, `[Service]`(`Type=`, `ExecStart=`, `Restart=`), `[Install]`(`WantedBy=`) 섹션으로 구성됩니다. 유닛을 새로 작성하거나 수정한 뒤에는 반드시 `systemctl daemon-reload`를 실행해야 합니다. `enable`은 유닛을 타깃에 연결해 부팅 시 자동 실행되도록 만들고, `start`는 지금 즉시 실행하며, `enable --now`는 이 두 가지를 한 번에 수행합니다.

## 개념 및 실습 강의

아래 예제에서는 `/usr/local/bin/horodateur.sh` 스크립트를 기반으로 `horodateur`라는 서비스를 구성합니다. 실제 챌린지에서는 다른 프로그램, 다른 유닛 이름, 다른 검증 항목을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 전체 구성 절차와 디버깅 방법을 익히는 것입니다. 아래의 모든 출력 결과는 AlmaLinux 10, **systemd 257** 환경에서 직접 실행해 얻은 것입니다.

### 유닛 파일 작성과 로드

필요한 것은 두 가지입니다. 실행할 프로그램과, systemd에게 이 프로그램을 어떻게 실행할지 알려 주는 유닛 파일입니다. 먼저 **실행 비트**를 부여해 프로그램을 만듭니다(실행 권한 누락은 가장 흔한 실패 원인입니다).

```bash
sudo tee /usr/local/bin/horodateur.sh >/dev/null <<'EOF'
#!/bin/bash
echo "horodateur demarre (PID $$)"
while true; do date +%T > /run/horodateur.tick; sleep 5; done
EOF
sudo chmod 0755 /usr/local/bin/horodateur.sh
```

다음으로 관리자 전용 디렉터리인 `/etc/systemd/system/`에 유닛 파일을 작성합니다. 세 섹션이 각각 하나의 질문에 답합니다. `[Unit]`은 서비스의 설명을 담고, `[Service]`는 **프로세스를 어떻게 시작할지** 정의하며, `[Install]`은 부팅 시 **어떤 타깃에 연결할지** 지정합니다.

```bash
sudo tee /etc/systemd/system/horodateur.service >/dev/null <<'EOF'
[Unit]
Description=Horodateur de demonstration

[Service]
Type=simple
ExecStart=/usr/local/bin/horodateur.sh

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now horodateur.service
```

```text
Created symlink '/etc/systemd/system/multi-user.target.wants/horodateur.service' → '/etc/systemd/system/horodateur.service'.
```

바로 이 심볼릭 링크가 부팅 활성화의 **실체**입니다. `enable`은 `WantedBy=`에 지정한 타깃의 `.wants` 디렉터리에 이 링크를 만드는 일 외에 아무것도 하지 않습니다. `status` 명령으로 실제 상태를 확인합니다.

```text
● horodateur.service - Horodateur de demonstration
     Loaded: loaded (/etc/systemd/system/horodateur.service; enabled; preset: disabled)
     Active: active (running) since Wed 2026-07-22 15:30:40 UTC; 2s ago
   Main PID: 1780 (horodateur.sh)
     CGroup: /system.slice/horodateur.service
             ├─1780 /bin/bash /usr/local/bin/horodateur.sh
             └─1782 sleep 5
```

세 줄에 핵심 정보가 모두 담겨 있습니다. **Loaded**는 실제로 로드된 파일 경로와 부팅 시 활성화 여부를, **Active**는 현재 실행 상태를, **CGroup**은 서비스에 속한 프로세스 트리를 보여 줍니다. `enabled`와 `active`는 서로 독립적입니다. 하나는 다음 부팅을, 다른 하나는 지금 이 순간을 뜻합니다.

### 장애 유발 후 자동 복구 확인하기

선언만 해 두고 한 번도 장애를 일으켜 보지 않은 서비스는 아무것도 검증되지 않은 상태입니다. 메인 프로세스를 강제 종료하고 결과를 확인해 보겠습니다.

```bash
sudo kill -9 $(systemctl show -p MainPID --value horodateur)
sleep 2 && systemctl is-active horodateur
```

```text
failed
```

```text
× horodateur.service - Horodateur de demonstration
     Active: failed (Result: signal) since Wed 2026-07-22 15:30:49 UTC; 2s ago
    Process: 1780 ExecStart=/usr/local/bin/horodateur.sh (code=killed, signal=KILL)
```

서비스가 중단된 채 그대로 멈춰 있습니다. 기본값인 `Restart=no`는 아무것도 다시 시작하지 않기 때문입니다. `journalctl -u horodateur.service`를 보면 타임스탬프와 함께 같은 내용이 기록되어 있습니다. 이제 `[Service]` 섹션에 재시작 정책을 추가합니다.

```ini
Restart=on-failure
RestartSec=2s
```

이 상태로 별도 조치를 하지 않으면 `systemctl`은 **모든** 명령어를 실행할 때마다 경고를 출력합니다.

```text
Warning: The unit file, source configuration file or drop-ins of horodateur.service changed on disk. Run 'systemctl daemon-reload' to reload units.
```

이 경고는 단순한 안내 문구가 아닙니다. 구성을 다시 불러오기 전까지 systemd는 메모리에 들고 있던 이전 버전으로 계속 동작하며, 직접 조회해 보면 이를 확인할 수 있습니다.

```bash
sudo systemctl restart horodateur          # 경고 출력 후 재시작
systemctl show -p Restart --value horodateur
```

```text
no
```

디스크의 파일에는 `on-failure`가 적혀 있지만 systemd는 여전히 `no`를 적용하고 있습니다. 파일을 아무리 수정해도 "효과가 없다"며 한 시간을 허비하는 전형적인 원인입니다. `sudo systemctl daemon-reload`를 실행하고 나서야 같은 조회 명령이 비로소 `on-failure`를 반환합니다. 이제 전후 PID를 기록하면서 두 번째 강제 종료를 시도해 보겠습니다.

```bash
sudo systemctl daemon-reload && sudo systemctl restart horodateur
systemctl show -p MainPID --value horodateur     # 1940
sudo kill -9 1940
sleep 4 && systemctl is-active horodateur && systemctl show -p MainPID --value horodateur
```

```text
active
1950
```

PID가 바뀌었습니다. systemd가 프로그램을 자동으로 다시 시작한 것입니다. 저널에는 전체 경과가 순서대로 기록되며, 여기서 `Scheduled restart job` 줄을 알아볼 수 있어야 합니다.

```text
Jul 22 15:31:02 atelier systemd[1]: horodateur.service: Main process exited, code=killed, status=9/KILL
Jul 22 15:31:02 atelier systemd[1]: horodateur.service: Failed with result 'signal'.
Jul 22 15:31:04 atelier systemd[1]: horodateur.service: Scheduled restart job, restart counter is at 1.
Jul 22 15:31:04 atelier systemd[1]: Started horodateur.service - Horodateur de demonstration.
```

`Restart=on-failure`는 0이 아닌 종료 코드, 시그널 종료, 타임아웃이 발생했을 때만 재시작합니다. 반면 `Restart=always`는 정상 종료 후에도 무조건 재시작하므로 잘못된 설정을 가려 버릴 수 있습니다.

### `Type=`: systemd가 서비스 시작 완료를 판단하는 기준

`Type=`은 프로그램을 실행하는 방식 자체를 바꾸는 것이 아니라, systemd가 **서비스가 시작되었다고 판단하는 기준**을 바꿉니다. 잘못 선택하면 진단 결과가 완전히 엇나가게 됩니다.

| Type | systemd의 판단 기준 | 용도 |
|------|------------------------|----------|
| `simple` | `exec()` 결과를 기다리지 않고 fork 직후 시작 완료로 간주 | 기존 기본값 |
| `exec` | `exec()`가 성공했을 때 시작 완료로 간주 | 포그라운드 바이너리에 적합한 기본 선택 |
| `forking` | 부모 프로세스가 종료(반환)되었을 때 시작 완료로 간주 | 전통적인 데몬(`PIDFile=`과 함께 사용) |
| `oneshot` | 명령어 실행이 완전히 끝났을 때 시작 완료로 간주 | 일회성 작업 |
| `notify` | 프로그램이 `sd_notify()`를 호출했을 때 시작 완료로 간주 | systemd 연동용으로 설계된 애플리케이션 |

가장 흔한 함정은 **스스로 백그라운드로 빠져나가는** 프로그램입니다. `Type=simple`을 쓰면 systemd는 자신이 띄운 첫 프로세스만 추적하는데, 그 프로세스가 곧바로 종료되므로 서비스가 끝났다고 판단해 버립니다. 두 줄짜리 스크립트(`/usr/bin/sleep 600 &` 실행 후 `echo` 출력)로 이를 확인할 수 있습니다.

```text
○ demo-detache.service - Programme qui passe en arriere-plan
     Active: inactive (dead)

Jul 22 15:31:25 atelier detache.sh[2083]: fils lance en arriere-plan, PID 2085
Jul 22 15:31:25 atelier systemd[1]: demo-detache.service: Deactivated successfully.
```

단순히 `inactive`로 표시되는 데 그치지 않습니다. 백그라운드로 띄운 자식 프로세스까지 cgroup과 함께 종료되어 버려 `pgrep -a "sleep 600"`은 **아무것도** 반환하지 않습니다. 같은 파일을 `Type=forking`으로 바꾸고 `daemon-reload`를 실행하면 기대한 대로 동작하며, systemd가 살아남은 자식 프로세스를 메인 프로세스로 인수합니다.

```text
     Active: active (running) since Wed 2026-07-22 15:31:33 UTC; 2s ago
    Process: 2208 ExecStart=/usr/local/bin/detache.sh (code=exited, status=0/SUCCESS)
   Main PID: 2209 (sleep)
```

대칭되는 두 번째 함정은 `RemainAfterExit=yes`입니다. 이 옵션은 `oneshot`과 함께 쓸 때만 의미가 있습니다. 디렉터리를 준비하는 `Type=oneshot` 유닛은 작업이 끝나자마자 `inactive (dead)` 상태로 돌아가는데, 동작 자체는 정상이라도 `list-units`에서 상태를 파악하기 어렵습니다. 이 지시어를 추가하면 완료 후에도 `active (exited)` 상태를 유지합니다.

```text
# Type=oneshot alone:               Active: inactive (dead)
# Type=oneshot + RemainAfterExit=yes:
     Active: active (exited) since Wed 2026-07-22 15:31:42 UTC; 22ms ago
    Process: 2349 ExecStart=/usr/bin/install -d -m 0755 /var/tmp/atelier-demo (code=exited, status=0/SUCCESS)
```

반대로 `Type=simple`에 이 옵션을 붙이는 것은 아무 의미가 없습니다. 해당 프로세스는 계속 살아 있어야 하므로 "종료 후 유지"라는 개념 자체가 성립하지 않습니다.

### 유닛 파일의 위치: `/etc`, `/usr/lib`, 그리고 드롭인(drop-in)

유닛 파일이 놓이는 디렉터리는 두 곳이며 서로 지위가 다릅니다. `/usr/lib/systemd/system/`은 **패키지**의 영역으로, 다음 `dnf update` 시 덮어쓰입니다. 반면 `/etc/systemd/system/`은 **관리자**의 영역이며 우선순위가 더 높습니다. 두 디렉터리에 같은 이름의 파일을 각각 두고 `systemctl show -p Description --value demo-prio`로 조회해 보면 우선순위가 명확히 드러납니다.

```text
# file only in /usr/lib/ :   Version fournie par le paquet
# after adding it in /etc/ : Version posee par administrateur
```

따라서 `/usr/lib` 안의 파일은 **절대 직접 수정하지 마세요**. 대신 전용 도구 두 가지를 활용하면 안전하게 처리할 수 있습니다. `systemctl edit --full <unit>`은 유닛 파일 전체를 `/etc/systemd/system/`으로 복사해 편집기로 엽니다. `--full` 없이 `systemctl edit <unit>`을 실행하면 변경할 지시어만 담는 조각 파일인 **드롭인**(drop-in)을 생성합니다.

```bash
sudo systemctl edit --drop-in=redemarrage.conf horodateur.service
```

```text
Successfully installed edited file '/etc/systemd/system/horodateur.service.d/redemarrage.conf'.
```

이 조각 파일에는 단 두 줄(`[Service]`와 `RestartSec=10s`)만 들어가며, 나머지 설정은 원본 유닛 파일을 그대로 따르므로 패키지 업데이트도 유지됩니다. `systemctl cat`을 실행하면 파일별로 중첩된 최종 구성을 보여 주고, `status` 출력에도 드롭인(drop-in)이 표시됩니다.

```text
    Drop-In: /etc/systemd/system/horodateur.service.d
             └─redemarrage.conf
```

`systemctl show -p RestartUSec --value horodateur.service`를 조회하면 `10s`가 반환됩니다. 드롭인(drop-in)이 원본 파일의 `RestartSec=2s`를 정상적으로 재정의한 것입니다.

### 일부러 오류를 일으켜 진단 방법 익히기

자주 발생하는 세 가지 실수와, 그때 시스템이 실제로 보이는 반응을 확인해 보겠습니다. 먼저 `ExecStart`에 **상대 경로**를 지정하면 시작을 시도하기도 전에 로드 단계에서 거부됩니다. 유닛은 `Loaded: bad-setting` 상태가 되고 `systemctl start`는 1을 반환합니다.

```text
/etc/systemd/system/demo-fautes.service:6: Neither a valid executable name nor an absolute path: ./horodateur.sh
demo-fautes.service: Unit configuration has fatal error, unit will not be started.
```

한 가지 알아 둘 세부 차이가 있습니다. **슬래시 없는 단순 이름**은 허용됩니다. `ExecStart=horodateur.sh`는 오류 없이 시작되는데, systemd가 정해진 디렉터리 목록에서 해당 파일을 찾기 때문입니다(`man systemd.service`: "Searched directories include `/usr/local/bin/`, `/usr/bin/`"). 금지되는 것은 bare name(단순 파일명)이 아니라 **상대** 경로입니다. 그럼에도 모호함을 없애기 위해 항상 절대 경로를 작성하세요.

**알 수 없는 지시어**는 서비스 실행을 막지 않습니다. 오타(`Restrt=on-failure`)가 있어도 systemd는 그 키를 **무시**하고 서비스를 그대로 시작합니다. 결국 설정했다고 믿은 재시작 정책은 아예 적용되지 않은 상태가 됩니다. 경고 메시지는 매번 `daemon-reload` 시 시스템 저널에 기록되지만 보통 눈에 띄지 않습니다.

```text
Jul 22 15:31:48 atelier systemd[1]: /etc/systemd/system/demo-fautes.service:7: Unknown key 'Restrt' in section [Service], ignoring.
```

`[Install]` 섹션이 **없으면** `systemctl enable`은 **어떠한 링크도** 만들지 않으면서도 종료 코드 **0**을 반환합니다. 따라서 `$?`만 검사하는 스크립트는 활성화가 성공했다고 착각합니다. 문제를 드러내는 것은 화면에 출력되는 안내 문구뿐입니다.

```text
The unit files have no installation config (WantedBy=, RequiredBy=, UpheldBy=,
Also=, or Alias= settings in the [Install] section, [...])
```

이때 `systemctl is-enabled`는 `static`을 반환합니다. 활성화 여부를 판단할 때는 절대로 `enable`의 종료 코드를 믿지 말고 반드시 `is-enabled` 결과를 확인하세요.

이러한 실수들은 서비스를 처음 시작하기 **전에** `systemd-analyze verify <file>`로 미리 잡아낼 수 있습니다. 이 도구는 systemd와 동일한 방식으로 유닛을 읽어 들이며, 단순 구문 검사를 넘어 `ExecStart=`에 지정된 실행 파일이 실제로 존재하는지까지 검증합니다.

```text
demo-fautes.service: Command /usr/local/bin/absent.sh is not executable: No such file or directory
rc=1
```

정상적인 유닛이라면 아무 출력 없이 0을 반환합니다. 다만 심각도 차이에 유의하세요. 잘못된 경로와 존재하지 않는 실행 파일은 `rc=1`을 반환하지만, 알 수 없는 키는 경고만 출력하고 `rc=0`을 반환합니다.

이 마지막 사례는 `Type=simple`의 함정을 잘 보여 줍니다. 존재하지 않는 파일을 `ExecStart`에 적어 두어도 `systemctl start`는 종료 코드 **0**을 반환하고, 서비스는 직후에 곧바로 실패합니다(`start rc=0` 직후 `is-active`를 조회하면 `failed` 반환).

```text
Jul 22 15:32:42 atelier systemd[1]: demo-fautes.service: Main process exited, code=exited, status=203/EXEC
```

**203/EXEC**는 가장 빈번하게 마주치는 실패 코드로, 바이너리가 없거나 실행 권한이 없거나 경로에 오타가 있을 때 발생합니다. `Type=simple` 서비스에서는 `start`의 종료 코드를 절대 신뢰하지 말고, 반드시 `sleep 3 && systemctl is-active <unit>`으로 실행 후 상태를 확인하세요.

### 깔끔한 원복과 문제 해결 (트러블슈팅)

유닛 파일만 삭제해서는 충분하지 않습니다. 활성화 심볼릭 링크와 `failed` 상태가 그대로 남기 때문입니다.

```bash
sudo systemctl disable --now horodateur.service
sudo rm -f  /etc/systemd/system/horodateur.service
sudo rm -rf /etc/systemd/system/horodateur.service.d
sudo systemctl daemon-reload && sudo systemctl reset-failed
systemctl list-units --failed
```

`disable`은 심볼릭 링크를 제거하고(`Removed '/etc/systemd/system/multi-user.target.wants/horodateur.service'.`), `daemon-reload`는 systemd가 해당 유닛을 잊게 만들며, `reset-failed`는 실패 기록을 지웁니다. 최종 확인은 `0 loaded units listed.` 한 줄로 끝납니다.

| 증상 | 추정 원인 | 해결 방법 |
|---------|--------------|-----|
| 파일을 수정해도 반영되지 않음 | systemd가 메모리의 이전 구성을 계속 사용 | `systemctl daemon-reload` 실행 후 `restart` |
| `start`는 성공했는데 서비스가 죽어 있음 | `Type=simple`은 `exec()` 성공 여부를 기다리지 않음 | `sleep 3 && systemctl is-active <unit>` 확인 또는 `Type=exec` 사용 |
| `203/EXEC` 오류로 `failed` 상태가 됨 | 실행 파일이 없거나 실행 권한이 없음 | `ExecStart=` 경로에 `ls -l` 확인 후 `chmod +x` 적용 |
| `start` 직후 `inactive (dead)` 상태가 됨 | 프로그램이 스스로 백그라운드로 분기함 | `Type=forking` 사용 또는 포그라운드 모드로 실행 |
| `enable`을 실행해도 링크가 생기지 않음 | `[Install]` 섹션이 없음 | `WantedBy=multi-user.target` 추가 후 `daemon-reload` 및 재활성화 |
| `Loaded: bad-setting` 상태가 됨 | 치명적 설정 오류(대개 상대 경로 `ExecStart`) | `systemd-analyze verify <file>`로 원인 확인 |
| 특정 지시어가 무시되는 것 같음 | 지시어 키 이름 오타 | `journalctl -b \| grep "Unknown key"`로 확인 |
| 서비스가 실행 중이지만 재부팅하면 사라짐 | 부팅 시 활성화되지 않음 | `systemctl enable <unit>` 실행 후 `is-enabled` 확인 |

그 밖의 종료 코드(`217/USER`, `200/CHDIR`), `systemd-analyze security`를 활용한 보안 강화(하드닝), 그리고 타깃에 관한 내용은 페이지 상단에 링크된 연계 가이드에서 다루고 있습니다.
