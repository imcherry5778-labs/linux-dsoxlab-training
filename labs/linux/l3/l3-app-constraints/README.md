# 실습 — 사용자별 리소스 제한

## 핵심 복습

[**리소스 제한 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/processes/resource-limits/) (영문)

`ulimit`은 현재 셸의 제한을 확인하고 설정합니다. 영구 정책은 `/etc/security/limits.conf`와 `/etc/security/limits.d/*.conf`에 한 줄당 하나의 규칙(`<domain> <type> <item> <value>`)으로 선언하며, `pam_limits`가 로그인 시 이를 적용합니다. **소프트** 제한은 실제로 적용되는 값이고, **하드** 제한은 사용자가 넘을 수 없는 최대 상한입니다.

## 개념 및 실습 강의

아래 예제에서는 `nodeops` 사용자, `nproc` 항목, 그리고 시연용 systemd 유닛을 다룹니다. 실제 챌린지에서는 다른 계정, 다른 항목, 다른 값을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히고 결과를 스스로 입증할 수 있게 되는 것입니다. 아래의 모든 출력 결과는 AlmaLinux 10에서 얻은 것입니다.

### 소프트(soft) 제한, 하드(hard) 제한, 그리고 실제 값을 보여 주는 곳

모든 제한은 두 가지 값으로 존재합니다. 실제로 적용되며 사용자가 상한선까지 직접 올릴 수 있는 **소프트** 제한과, 특권 없이는 결코 넘을 수 없는 절대 상한인 **하드** 제한입니다. `ulimit -a`는 모든 항목을 나열하며, `-S`와 `-H`는 각각 소프트와 하드를 지정하고, `-n`은 `nofile`(열린 파일 수), `-u`는 `nproc`(사용자당 프로세스 수)를 가리킵니다.

```bash
ulimit -Sn ; ulimit -Hn     # 1024 다음 524288
ulimit -Su ; ulimit -Hu     # 3351 다음 3351
```

이 값들은 **현재 세션**의 제한입니다. 이미 실행 중인 프로세스에 대해 유일하게 신뢰할 수 있는 기준은 커널이 `/proc/<pid>/limits`에 노출하는 정보이며, `prlimit` 명령어로 깔끔하게 읽을 수 있습니다.

```bash
sudo prlimit --pid 1 --nofile
sudo grep -E "Max processes|Max open files" /proc/1/limits
```

```text
RESOURCE DESCRIPTION                    SOFT       HARD UNITS
NOFILE   max number of open files 1073741816 1073741816 files
Max processes             3351                 3351                 processes
Max open files            1073741816           1073741816           files
```

이 차이를 기억하세요. 현재 셸은 열린 파일 수가 1024로 제한되어 있지만, `systemd`(PID 1)는 10억을 넘습니다. 같은 머신의 두 프로세스라도 서로 다른 경로에서 제한을 물려받기 때문에 상한 값이 같지 않습니다.

### 사용자별 영구 제한 설정: limits.d와 pam_limits

`ulimit`으로 설정한 값은 터미널이 닫히면 함께 사라집니다. 다시 접속해도 유지되게 하려면 `/etc/security/limits.d/` 아래에 전용 파일을 만들어 선언해야 하며, 로그인 시 `pam_limits` 모듈이 이를 적용합니다. 한 줄에는 네 개의 필드가 들어갑니다. 도메인(사용자 이름, `@`를 붙인 그룹, 전체 사용자를 뜻하는 `*`), 유형(`soft` 또는 `hard`), 항목, 그리고 값입니다.

```bash
sudo useradd -m nodeops
sudo tee /etc/security/limits.d/70-nodeops.conf <<'EOF'
nodeops  soft  nproc  30
nodeops  hard  nproc  60
EOF
sudo runuser -l nodeops -c 'ulimit -Su; ulimit -Hu'
```

```text
30
60
```

`runuser -l`은 `su -`와 마찬가지로 **실제 로그인 세션**을 엽니다. 바로 이 시점에 `pam_limits`가 개입합니다. 이 AlmaLinux 10 환경에서는 `/etc/pam.d/su`와 `/etc/pam.d/sudo`가 모두 `pam_limits.so`를 불러오는 `system-auth`를 포함하므로, `sudo -u nodeops bash -c 'ulimit -Su'`도 마찬가지로 `30`을 반환합니다. 하지만 이 동작은 배포판의 PAM 스택 구성에 따라 달라지므로 여기에 의존하지 마세요. 언제나 로그인 세션에서 검증하는 것이 유일하게 보장되는 방법입니다.

반면 환경과 무관하게 절대 바뀌지 않는 규칙이 있습니다. **이미 실행 중인 프로세스는 시작 시점의 제한을 그대로 유지**한다는 점입니다. 프로세스가 돌아가는 상태에서 설정 파일을 수정해 보겠습니다.

```bash
sudo sed -i 's/nproc  30/nproc  45/' /etc/security/limits.d/70-nodeops.conf
sudo grep 'Max processes' /proc/$(pgrep -u nodeops -x sleep | head -1)/limits
sudo runuser -l nodeops -c 'ulimit -Su'
```

```text
Max processes             30                   60                   processes
45
```

실행 중인 프로세스는 여전히 30에 머물러 있고, 새로 연 세션에서만 45가 적용됩니다. "분명히 파일을 바꿨는데 왜 안 되지?" 하는 전형적인 상황이 바로 이것입니다. 새 세션을 열어야 반영됩니다.

실제로 걸려 보지 않은 제한은 몸에 익지 않습니다. 현재 `nodeops`의 `nproc` 제한은 45입니다. 프로세스 60개를 띄워 보겠습니다.

```bash
sudo runuser -l nodeops -c 'for i in $(seq 1 60); do sleep 20 & done; wait'
```

```text
-bash: fork: retry: Resource temporarily unavailable
[...]
-bash: fork: Resource temporarily unavailable
```

셸도 멈추지 않았고 머신도 멀쩡합니다. 커널이 상한을 넘는 `fork()` 호출만 조용히 거부했을 뿐입니다. 시스템 전체의 마비를 개별 계정의 국소적인 거부로 바꾸는 것, 그것이 바로 리소스 제한의 핵심 목적입니다. 테스트가 끝나면 `sudo pkill -u nodeops sleep`으로 정리하세요.

### 자주 혼동되는 세 가지 제한 유형

서비스에서 "제한을 건다"는 말은 서로 다른 세 가지 메커니즘을 포괄하며, 한계에 부딪혔을 때 나타나는 증상도 제각각입니다. 이 셋을 섞어 생각하면 장애 원인을 엉뚱한 곳에서 찾게 됩니다.

| 유형 | 유닛 지시어 | 동작 메커니즘 | 초과 시 증상 |
|---|---|---|---|
| cgroup별 리소스 제한 | `MemoryMax`, `CPUQuota`, `TasksMax` | 커널이 컨트롤 그룹에 적용하는 cgroup v2 | 프로세스 강제 종료(`oom-kill`), 속도 저하 또는 `fork` 거부 |
| ulimit에서 이어진 제한 | `LimitNOFILE`, `LimitNPROC` | 프로세스 시작 시 설정되는 `rlimit` | 시스템 콜 오류: `Too many open files` |
| 접근 보안 강화(하드닝) | `ProtectSystem`, `PrivateTmp`, `ReadOnlyPaths`, `NoNewPrivileges` | 네임스페이스와 전용 마운트 | `Read-only file system`, 파일 없음 |

세 유형의 공통점은 **어느 것도 `/etc/security/limits.conf`를 읽지 않는다**는 점입니다. systemd가 시작하는 서비스는 PAM 스택을 거치지 않으므로 `limits.d`를 완전히 무시합니다. 아무 지시어도 넣지 않고 `nodeops` 계정으로 실행되는 유닛에서 이를 직접 확인해 보겠습니다.

```bash
sudo tee /etc/systemd/system/atelier-fd.service <<'EOF'
[Unit]
Description=Atelier - service with no Limit* directive
[Service]
Type=simple
User=nodeops
ExecStart=/bin/sleep 600
EOF
sudo systemctl daemon-reload && sudo systemctl start atelier-fd.service
sudo grep 'Max processes' /proc/$(systemctl show -p MainPID --value atelier-fd.service)/limits
systemctl show --property=DefaultLimitNPROC
```

```text
Max processes             3351                 3351                 processes
DefaultLimitNPROC=3351
```

서비스가 분명히 `nodeops` 계정으로 실행되고 있는데도 제한 값은 45가 아니라 3351입니다. `limits.d`가 아니라 **서비스 관리자의 기본값**을 물려받았기 때문입니다. 이 주제에서 가장 흔히 저지르는 실수가 바로 이것입니다.

### 유닛에서의 ulimit 계열: LimitNOFILE

따라서 서비스의 제한은 유닛 파일 안에 직접 지정해야 합니다. 열린 파일 수 상한이 어떻게 무너지는지 보기 위해 제한을 의도적으로 낮추고, 실패할 때까지 파일을 계속 열다가 종료 코드 24로 빠져나오는 스크립트를 실행해 보겠습니다.

```ini
[Service]
Type=oneshot
User=nodeops
LimitNOFILE=64
ExecStart=/usr/local/bin/atelier-ouvre-fd
```

```bash
sudo systemctl daemon-reload && sudo systemctl start atelier-fd.service
sudo journalctl -u atelier-fd.service -n 4 --no-pager -o short
```

```text
Job for atelier-fd.service failed because the control process exited with error code.
[...] atelier-ouvre-fd[23651]: stoppe apres 61 fichiers : [Errno 24] Too many open files: '/etc/hostname'
[...] systemd[1]: atelier-fd.service: Main process exited, code=exited, status=24/n/a
[...] systemd[1]: atelier-fd.service: Failed with result 'exit-code'.
```

여기서 읽어야 할 정보는 세 가지입니다. 애플리케이션 오류 메시지(`Too many open files`), systemd가 기록한 **종료 코드**(`status=24`), 그리고 종료 결과(`exit-code`)입니다. 열린 파일 개수가 64가 아니라 61에서 멈춘 이유는 표준 입력, 표준 출력, 표준 오류가 이미 파일 디스크립터 3개를 차지하고 있기 때문입니다.

속성을 읽을 때는 주의가 필요합니다. `systemctl show`는 하드 제한과 소프트 제한을 구분해서 보여 줍니다. 여기서는 `systemctl show -p LimitNOFILE -p LimitNOFILESoft atelier-fd.service`가 `LimitNOFILE=64`와 `LimitNOFILESoft=64`를 반환하지만, 지시어를 넣지 않았을 때는 같은 쌍이 `524288`과 `1024`로 표시됩니다. 리소스가 막히는 서버에서 흔히 마주치는 전형적인 "소프트 제한 1024" 상태입니다.

### cgroup 계열: MemoryMax와 커널이 실제로 적용한 값

`MemoryMax`는 유닛에 할당된 **컨트롤 그룹**의 메모리에 상한을 둡니다. 상한을 48 MiB 이하로 두고 200 ms마다 8 MiB 단위로 메모리를 할당하는 시연 서비스를 구성해 보겠습니다.

```ini
[Service]
Type=simple
MemoryMax=48M
ExecStart=/usr/local/bin/atelier-mange-ram 0
```

상한 아래에 머무르는 동안에는 cgroup 트리에서 적용된 제한과 현재 사용량을 확인할 수 있습니다.

```bash
sudo cat /sys/fs/cgroup/system.slice/atelier-ram.service/memory.max
systemctl show -p MemoryMax -p MemoryCurrent atelier-ram.service
systemd-cgls /system.slice/atelier-ram.service --no-pager
```

```text
50331648
MemoryCurrent=28487680
MemoryMax=50331648
CGroup /system.slice/atelier-ram.service:
└─23843 /usr/bin/python3 /usr/local/bin/atelier-mange-ram 24
```

`48M`은 커널 쪽에 `50331648`바이트로 기록됩니다. `systemctl show`가 출력하는 값은 유닛 파일의 텍스트가 아니라 실제로 cgroup에 반영된 값입니다. 이제 서비스가 상한을 초과하도록 두겠습니다.

```bash
systemctl status atelier-ram.service --no-pager
```

```text
Active: failed (Result: oom-kill) since Wed 2026-07-22 15:48:59 UTC; 2s ago
Process: 23969 ExecStart=/usr/local/bin/atelier-mange-ram 0 (code=killed, signal=KILL)
Mem peak: 48M
[...] systemd[1]: atelier-ram.service: A process of this unit has been killed by the OOM killer.
[...] systemd[1]: atelier-ram.service: Main process exited, code=killed, status=9/KILL
```

`LimitNOFILE` 때와는 증상이 완전히 다릅니다. 애플리케이션 오류 코드는 없고, `SIGKILL` 시그널과 `oom-kill` 결과가 남습니다. 프로세스를 종료한 주체는 **cgroup**의 OOM killer이므로 해당 서비스만 종료되었을 뿐 머신 전체는 전혀 흔들리지 않습니다. 같은 계열의 나머지 두 지시어도 동일한 방식으로 검증합니다.

```bash
systemctl show -p CPUQuotaPerSecUSec -p TasksMax atelier-cpu.service   # CPUQuota=20% TasksMax=25
sudo cat /sys/fs/cgroup/system.slice/atelier-cpu.service/cpu.max /sys/fs/cgroup/system.slice/atelier-cpu.service/pids.max
```

```text
CPUQuotaPerSecUSec=200ms
TasksMax=25
20000 100000
25
```

`systemd-cgtop --depth=2 -b -n 1 --order=memory` 명령어는 사용량 순으로 cgroup을 정렬해 주므로, 상한을 정하기 전에 어떤 유닛이 메모리를 가장 많이 쓰는지 파악할 때 유용합니다.

### 접근 보안 강화(하드닝): PrivateTmp와 ProtectSystem

세 번째 유형은 수치를 세는 대신 **숨기거나 잠급니다**. `PrivateTmp=yes`는 서비스에 독립된 전용 `/tmp`를 부여합니다. 서비스가 그 안에 파일을 하나 쓰도록 해 보겠습니다.

```ini
[Service]
Type=oneshot
PrivateTmp=yes
ExecStart=/bin/sh -c "echo trace-du-service > /tmp/marqueur-atelier.txt; ls -l /tmp"
```

```text
# seen by the service, in the journal
-rw-r--r--. 1 root root 17 Jul 22 15:49 marqueur-atelier.txt

# seen from the system, at the same moment
$ ls -l /tmp/marqueur-atelier.txt
ls: cannot access '/tmp/marqueur-atelier.txt': No such file or directory
```

파일은 실제로 존재하지만, 이름에 유닛명이 드러나는 비공개 마운트 안에 들어 있습니다.

```bash
sudo sh -c 'cat /tmp/systemd-private-*-atelier-tmp.service-*/tmp/marqueur-atelier.txt'
```

```text
trace-du-service
```

서비스가 분명히 파일을 썼다고 로그에 남겼는데 `/tmp`에서 찾을 수 없어 당황하는 원인이 바로 이것입니다. 한편 `ProtectSystem=strict`는 `ReadWritePaths`에 명시한 경로를 제외한 전체 파일 시스템을 읽기 전용으로 다시 마운트합니다.

```ini
[Service]
ProtectSystem=strict
ReadWritePaths=/var/log
ExecStart=/bin/sh -c "echo essai > /etc/atelier-marqueur.conf"
```

```text
sh[24181]: /bin/sh: line 1: /etc/atelier-marqueur.conf: Read-only file system
systemd[1]: atelier-lecture.service: Main process exited, code=exited, status=1/FAILURE
```

서비스는 여전히 `root`로 실행되지만, 보안 강화(하드닝)는 UID와 무관하게 더 낮은 계층에서 작동합니다. 실행 후에도 해당 파일은 어디에도 생성되지 않습니다.

### 확인 및 트러블슈팅

파일에 **적혀 있는** 지시어가 곧 **활성화된** 지시어는 아닙니다. 철자가 틀린 키는 오류 없이 조용히 무시되며, systemd는 기본값을 그대로 유지합니다.

```bash
sudo systemd-analyze verify /etc/systemd/system/atelier-typo.service
systemctl show -p MemoryMax atelier-typo.service
```

```text
/etc/systemd/system/atelier-typo.service:6: Unknown key 'MemoryMaximum' in section [Service], ignoring.
MemoryMax=infinity
```

언제나 같은 습관을 유지하세요. **설정한 값**과 **실제로 적용된 값**을 반드시 비교해야 합니다.

| 증상 | 추정 원인 | 확인할 곳 |
|---|---|---|
| `limits.d`를 설정했는데도 서비스가 기본값으로 유지됨 | 서비스는 `pam_limits`를 거치지 않음 | 유닛 파일에 `Limit*` 설정 후 `daemon-reload` 및 재시작 |
| 새로 설정한 제한이 반영되지 않음 | 변경 이전에 열린 세션 또는 실행된 프로세스임 | 새 세션 열기; 실행 중인 프로세스는 `/proc/<pid>/limits` 확인 |
| 계정이 자신의 제한을 높이지 못함 | 하드 제한보다 높은 값을 요청함 | `hard` 값 상향 조정(`root` 권한 필요) |
| 지시어가 아무 효과가 없는 것처럼 보임 | 알 수 없는 키가 로드 시 무시됨 | `systemd-analyze verify` 후 `systemctl show -p <property>` 확인 |

판단은 세 가지 명령어와 경로로 충분합니다. systemd가 인식한 값은 `systemctl show -p <property> <unit>`, 커널이 기록한 값은 `/sys/fs/cgroup/system.slice/<unit>/`, 프로세스가 실제로 적용받는 값은 `/proc/<pid>/limits`에서 확인합니다. 마지막으로 시연용 서비스가 `failed` 상태가 되면 `systemctl reset-failed`를 실행하기 전까지 `systemctl list-units --failed` 목록에 계속 남습니다. 유닛 파일을 삭제하고 `daemon-reload`만 실행해서는 이 흔적이 지워지지 않습니다.
