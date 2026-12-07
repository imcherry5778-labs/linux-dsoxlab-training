# 실습 — 적재된 eBPF 프로그램 점검 및 실행 주체 추적

## 핵심 복습

[**연계 가이드에서 eBPF 공격 표면 살펴보기**](https://www.stephane-robert.info/en/docs/linux/going-deeper/ebpf/hardening/attack-surface-bpf/) (영문)

eBPF를 사용하면 Linux 커널 내부에 작은 프로그램을 적재할 수 있습니다. 이 프로그램들은
확장된 권한으로 실행되므로 뛰어난 관측 가능성(observability) 도구가 되는 동시에,
은밀히 숨기 좋은 공간이 되기도 합니다. 다행인 점은 **적재된 모든 프로그램을 확인할 수
있다**는 것입니다. 어떤 도구로 적재했든 `bpftool` 명령어로 전체 목록을 조회할 수
있습니다. 이 실습에서는 점검의 네 단계를 익힙니다. 프로그램을 **목록으로 조회**하고,
해당 프로그램을 보유한 **프로세스를 찾고**, 그 프로세스를 실행한 **systemd 유닛까지
거슬러 올라간** 다음, 다시 살아나지 않도록 해당 유닛을 **중지**하는 절차입니다.
전형적인 함정은 프로그램을 찾지 못하는 것이 아니라, 프로세스만 종료하고 프로그램이
사라졌다고 착각하는 데 있습니다.

## 개념 및 실습 강의

아래 예제에서는 직접 만들고 나중에 삭제할 시연용 프로브와 서비스(`demo-sonde`,
`demo-horloge`, `demo-veilleur`)를 사용합니다. 실제 과제에서는 다른 문제가 주어지므로,
여기서 익힌 원리를 그대로 응용해 해결하세요. 본문에 수록된 출력 결과는 초기 상태의
AlmaLinux 10.2(커널 6.12, `bpftool` 7.7)와 Ubuntu 24.04(커널 6.8, `bpftool` 7.4)에서
직접 실행해 얻은 것입니다. 실습 머신에서는 첫 번째 예제의 목록에 아래 출력보다 한 줄이
더 나타납니다. 바로 그 항목이 과제에서 밝혀내야 할 대상이므로, 강의를 모두 마칠 때까지
건드리지 마세요. 프로그램 번호와 프로세스 번호는 실행할 때마다 바뀝니다.

두 도구는 실습 환경 준비 과정에서 이미 설치되어 있습니다. 설치 여부와 응답하는 버전을
확인하려면 다음 명령을 실행하세요.

```bash
command -v bpftool bpftrace
sudo bpftool version
```

```text
/usr/sbin/bpftool
/usr/bin/bpftrace
bpftool v7.7.0
using libbpf v1.7
features: llvm, skeletons
```

위 출력은 AlmaLinux 기준이며, Ubuntu 24.04에서는 `bpftool v7.4.0`과 `libbpf v1.4`가
표시됩니다. 프로그램 목록을 조회하려면 root 권한이 필요하므로, 이 실습에서는 모든 조회
명령에 `sudo`를 붙입니다.

### 적재된 프로그램 목록 조회: `bpftool prog show`

커널은 자신이 보유한 모든 eBPF 프로그램의 레지스트리를 관리하며, `bpftool prog show`가
이를 출력합니다. 각 프로그램은 하나의 블록으로 표시되는데, 첫 줄에 식별 정보가 나오고
그 아래에 세부 정보가 들여쓰기되어 이어집니다. 다음 명령은 각 블록의 첫 줄만 추려낸 뒤
두 번째 필드인 프로그램 **유형별**로 개수를 셉니다.

```bash
sudo bpftool prog show | grep -E '^[0-9]+:' | awk '{print $2}' | sort | uniq -c | sort -rn
```

```text
     12 cgroup_skb
      7 cgroup_device
      1 socket_filter
      1 lsm
```

Ubuntu 24.04에서의 출력은 다음과 같습니다.

```text
      6 cgroup_skb
      6 cgroup_device
      1 tracing
```

프로그램의 **유형**은 해당 프로그램이 커널의 어느 지점에 연결되어 있으며 무엇을 할 수
있는지 알려 줍니다. `cgroup_skb`는 프로세스 그룹의 네트워크 패킷을 필터링하고,
`cgroup_device`는 장치 접근을 제어하며, `lsm`은 보안 결정 과정에 개입하고, `kprobe`는
커널 함수에 연결되며, `perf_event`는 성능 이벤트 발생 시 실행됩니다. 따라서 정상적인
유휴 머신의 목록은 **짧고 모두 설명 가능하며**, 이 범주에서 벗어나는 항목은 조사가
필요합니다. 특정 항목의 상세 정보를 보려면 식별자를 지정하세요.

```bash
sudo bpftool prog show id 47
```

```text
47: lsm  name restrict_filesystems  tag 7673068478f99ef8  gpl
	loaded_at 2026-10-17T05:44:08+0000  uid 0
	xlated 520B  jited 297B  memlock 4096B  map_ids 22
	btf_id 48
	pids systemd(1)
```

첫 줄은 순서대로 **식별자**(`47`), **유형**(`lsm`), 프로그램 **이름**, **지문**(`tag`),
라이선스(`gpl`)를 보여 줍니다. 이어지는 줄에는 적재 시각, 적재한 사용자(`uid 0`은
root), 코드 크기, 그리고 도구 버전에 따라 `pids` 줄이 표시됩니다. AlmaLinux에서는 이
줄에 프로그램을 보유한 프로세스 이름과 PID가 표시됩니다(여기서는 PID 1인 `systemd`).
반면 Ubuntu 24.04에는 이 줄이 없습니다. `sd_fw_egress`, `sd_fw_ingress`, `sd_devices`
프로그램은 이름이 `sd_`로 시작하는데, 이는 systemd가 소속 서비스의 네트워크와 장치를
필터링하기 위해 적재한 프로그램입니다.

### 일회용 프로브 두 개를 적재해 "외부" 프로그램 확인하기

아무도 배포하지 않은 프로그램이 어떻게 보이는지 확인하기 위해 `bpftrace`로 프로브 두
개를 적재해 보겠습니다. `bpftrace`는 한 줄짜리 프로브를 eBPF 프로그램으로 컴파일해
커널에 적재하는 도구입니다. `systemd-run` 명령어를 사용하면 각 프로브를 직접 이름을
붙인 **임시** 유닛 안에서 실행할 수 있습니다.

```bash
sudo systemd-run --unit=demo-sonde bpftrace -e 'kprobe:vfs_read { @n = count(); }'
sudo systemd-run --unit=demo-horloge bpftrace -e 'profile:hz:19 { @n = count(); }'
```

```text
Running as unit: demo-sonde.service; invocation ID: 0272031155e8484ea48befef263010a3
Running as unit: demo-horloge.service; invocation ID: a58728f60e2145659cab0afcc47aebba
```

첫 번째 프로브는 커널 함수 `vfs_read`의 호출 횟수를 세며, 두 번째 프로브는 타이머
클록에 맞춰 초당 19회 실행됩니다. systemd가 적재하는 알려진 항목을 제외하고 목록을
다시 조회해 보겠습니다.

```bash
sudo bpftool prog show | grep -E '^[0-9]+:' | grep -vE 'cgroup_(skb|device)'
```

```text
47: lsm  name restrict_filesystems  tag 7673068478f99ef8  gpl
69: socket_filter  tag 6418a962837b40fa
260: perf_event  name profile_hz_19_1  tag 3037f536e6e8b280  gpl
268: kprobe  name kprobe_vfs_read_1  tag 3037f536e6e8b280  gpl
```

프로그램 두 개가 새로 나타났습니다. 하나는 `perf_event` 유형이고, 다른 하나는
`kprobe` 유형입니다. **프로그램 유형은 서비스가 아니라** `bpftrace`가 컴파일한 프로브의
종류에 따라 결정된다는 점에 주목하세요. Ubuntu 24.04의 `bpftrace` 0.20은 프로그램
이름을 다르게 붙이지만 유형은 동일합니다.

```text
2: tracing  name hid_tail_call  tag 7cc47bbf07148bfe  gpl
64: perf_event  name 19  tag 8c75940e7e21306d  gpl
68: kprobe  name vfs_read  tag 8c75940e7e21306d  gpl
```

### 프로그램을 보유한 프로세스 찾기

AlmaLinux에서는 상세 출력의 `pids` 줄에서 바로 답을 얻을 수 있습니다.

```bash
sudo bpftool prog show id 268
```

```text
268: kprobe  name kprobe_vfs_read_1  tag 3037f536e6e8b280  gpl
	loaded_at 2026-10-17T05:51:41+0000  uid 0
	xlated 512B  jited 296B  memlock 4096B  map_ids 119,120,122,123
	btf_id 316
	pids bpftrace(19797)
```

Ubuntu 24.04에서는 같은 상세 출력에 `pids` 줄이 표시되지 않습니다. 이럴 때는 성능
이벤트 메커니즘(kprobe, uprobe, tracepoint)으로 연결된 **프로브를 보유한 프로세스**를
출력하는 `bpftool perf show` 명령어를 사용합니다.

```bash
sudo bpftool perf show
```

```text
pid 4408  fd 7: prog_id 68  kprobe  func vfs_read  offset 0
```

이 출력은 프로세스의 **PID**, 파일 디스크립터 번호(`fd`), **프로그램
식별자**(`prog_id`), 그리고 프로브가 연결된 대상을 보여 줍니다. 그러나 이 명령어가 모든
항목을 보여 주지는 않습니다. `perf_event` 유형의 `profile` 프로브는 이 목록에 나타나지
않으며, Ubuntu에서는 `bpftool link show`에도 표시되지 않습니다. 반면 AlmaLinux에서는
`link show`가 링크와 해당 프로세스 목록을 출력하며, **링크에는 자체 유형이 따로
있다**는 중요한 사실을 확인시켜 줍니다.

```bash
sudo bpftool link show | grep -A3 'prog 268'
```

```text
25: perf_event  prog 268  
	kprobe ffffffff87116ee4 vfs_read  
	bpf_cookie 0
	pids bpftrace(19797)
```

프로그램 `268`은 `kprobe` 유형이지만, 이를 연결하는 링크는 `perf_event` 유형입니다.
"프로그램의 유형"을 물었을 때 기준이 되는 것은 링크의 유형이 아니라 `bpftool prog
show` 첫 줄의 유형입니다.

이제 버전에 상관없이 어느 환경에서나 동작하는 방법을 살펴보겠습니다. eBPF 프로그램을
보유한 프로세스는 대상이 `anon_inode:bpf-prog`인 파일 디스크립터를 계속 열어 두고
있습니다. `/proc/<pid>/fd` 디렉터리에 이 정보가 노출되므로 `find`로 한 번에 모두 찾을
수 있습니다.

```bash
sudo find /proc -maxdepth 3 -path '/proc/[0-9]*/fd/*' -lname 'anon_inode:bpf-prog' 2>/dev/null
```

```text
/proc/1/fd/14
/proc/1/fd/61
/proc/1/fd/63
...
/proc/19797/fd/8
/proc/19801/fd/8
```

PID 1은 수많은 시스템 프로그램을 보유하는 `systemd`이므로 이상할 것이 없습니다. 나머지
두 PID가 바로 앞서 실행한 프로브의 프로세스입니다. `systemd`도 아니고 본인이 실행한
것도 아닌 PID가 보인다면 바로 그 프로세스를 조사해야 합니다.

마지막으로 모든 `bpftool` 버전은 `--json`(또는 `-j`) 옵션으로 JSON 출력을 지원하므로,
열 기반 텍스트보다 훨씬 쉽게 필터링할 수 있습니다. 두 실습 머신에 모두 설치되어 있는
`jq`를 함께 쓰면 systemd의 기본 항목을 깔끔하게 걸러낼 수 있습니다.

```bash
sudo bpftool prog show --json | jq -c '.[] | select(.type | startswith("cgroup") | not) | {id,type,name,pids}'
```

```text
{"id":47,"type":"lsm","name":"restrict_filesystems","pids":[{"pid":1,"comm":"systemd"}]}
{"id":69,"type":"socket_filter","name":null,"pids":null}
{"id":260,"type":"perf_event","name":"profile_hz_19_1","pids":[{"pid":19801,"comm":"bpftrace"}]}
{"id":268,"type":"kprobe","name":"kprobe_vfs_read_1","pids":[{"pid":19797,"comm":"bpftrace"}]}
```

Ubuntu 24.04에서는 `pids` 필드가 `null`로 나오므로 `bpftool perf show`나
`/proc/<pid>/fd`를 통해 PID를 확인합니다.

### 프로세스에서 systemd 유닛으로 추적하기

PID만으로는 그 프로세스를 누가 실행했는지 알 수 없습니다. systemd 환경에서는 각 서비스가
고유한 **cgroup** 안에서 실행되며, 그 경로의 마지막 요소가 바로 유닛 이름입니다. 예제의
PID `19797`을 기준으로 이를 확인하는 세 가지 방법은 다음과 같습니다.

```bash
cat /proc/19797/cgroup
ps -o unit= -p 19797
systemctl status 19797 --no-pager | head -4
```

```text
0::/system.slice/demo-sonde.service
demo-sonde.service
● demo-sonde.service - [systemd-run] /bin/bpftrace -e "kprobe:vfs_read { @n = count(); }"
     Loaded: loaded (/run/systemd/transient/demo-sonde.service; transient)
  Transient: yes
     Active: active (running) since Sat 2026-10-17 05:51:41 UTC; 4s ago
```

`systemctl status` 명령어는 유닛 이름 대신 PID를 바로 인자로 받을 수 있어 가장
간편합니다. 유닛 파일 경로(`Loaded`)와 실행 명령줄까지 함께 보여 주므로 정확히 무엇이
실행되었는지 한눈에 파악할 수 있습니다.

### 유닛 중지 시 커널에서 해제되는 항목

커널은 더 이상 어떤 프로세스나 핀 고정 지점(pinning point)도 해당 eBPF 프로그램을
보유하지 않을 때 프로그램을 해제합니다. 유닛을 중지하면 프로세스가 종료되므로 프로그램도
함께 해제됩니다.

```bash
sudo systemctl stop demo-sonde demo-horloge
sudo bpftool prog show | grep -E '^[0-9]+:' | grep -vE 'cgroup_(skb|device)'
sudo bpftool perf show
```

```text
47: lsm  name restrict_filesystems  tag 7673068478f99ef8  gpl
69: socket_filter  tag 6418a962837b40fa
```

두 프로브가 목록에서 사라졌고 `bpftool perf show`도 아무것도 출력하지 않습니다.
`systemd-run`으로 만든 유닛은 임시 유닛이므로 한 번 중지하면 어디에도 남지 않아 실제
서비스와는 동작이 다릅니다. 이제 실제 서비스의 경우를 살펴보겠습니다.

### 서비스가 다시 실행되지 않도록 차단하기

실제 서비스는 유닛 파일에 정의되어 있으며, 대개 `Restart=always`와 자동 시작 설정이
함께 들어 있습니다. 아무 일도 하지 않는 시연용 서비스를 하나 만들어 보겠습니다.

```bash
sudo tee /etc/systemd/system/demo-veilleur.service >/dev/null <<'EOF'
[Unit]
Description=Veilleur de demonstration

[Service]
ExecStart=/usr/bin/sleep infinity
Restart=always

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now demo-veilleur.service
systemctl is-enabled demo-veilleur
systemctl is-active demo-veilleur
```

```text
Created symlink '/etc/systemd/system/multi-user.target.wants/demo-veilleur.service' → '/etc/systemd/system/demo-veilleur.service'.
enabled
active
```

유닛에는 **두 가지 독립적인 상태**가 있습니다. *active*(현재 실행 중) 상태와
*enabled*(`multi-user.target.wants`에 생성된 링크를 통해 다음 부팅 시 자동 실행됨)
상태입니다. 두 상태는 별도로 관리됩니다. `Restart=always`가 설정되어 있으므로
프로세스만 종료해 봐야 소용이 없습니다.

```bash
ancien=$(systemctl show -p MainPID --value demo-veilleur)
sudo kill "$ancien"; sleep 1
echo "ancien $ancien, nouveau $(systemctl show -p MainPID --value demo-veilleur)"
```

```text
ancien 19970, nouveau 19979
```

systemd가 눈 깜짝할 사이에 새 프로세스를 다시 실행했습니다. 프로세스가 아니라 **유닛**을
중지해야 합니다. 하지만 중지만 해서는 다음 부팅 때 서비스가 다시 시작되는 것을 막을 수
없습니다.

```bash
sudo systemctl stop demo-veilleur
systemctl is-active demo-veilleur
systemctl is-enabled demo-veilleur
```

```text
inactive
enabled
```

서비스가 중지되기는 했지만 여전히 `enabled` 상태이므로 재부팅하면 다시 살아납니다.
`systemctl disable` 명령어는 자동 시작 링크를 제거하며, `--now` 옵션을 함께 쓰면 중지와
비활성화를 한 번에 처리할 수 있습니다.

```bash
sudo systemctl disable demo-veilleur
systemctl is-enabled demo-veilleur
```

```text
Removed '/etc/systemd/system/multi-user.target.wants/demo-veilleur.service'.
disabled
```

`disabled` 상태는 유닛이 존재하되 자동으로 시작되지는 않음을 뜻합니다. 세 번째 상태인
`masked`는 수동 시작까지 금지하는 상태로, 유닛을 `/dev/null`을 가리키는 링크로
대체합니다. 단, `systemctl mask`는 **실제 유닛 파일을 덮어쓰기를 거부합니다**.

```bash
sudo systemctl mask demo-veilleur
```

```text
Failed to mask unit: File '/etc/systemd/system/demo-veilleur.service' already exists
```

따라서 마스킹은 패키지가 설치한 유닛(`/usr/lib/systemd/system` 아래에 파일이 있는 경우)
또는 유닛 파일을 삭제한 뒤처럼 `/etc/systemd/system`에 실제 파일이 없을 때만 적용할 수
있습니다. 또 다른 방법은 **유닛 파일 제거**인데, 여기에도 함정이 숨어 있습니다. 유닛을
다시 시작한 뒤 **중지하지 않은 채** 파일만 삭제해 보겠습니다.

```bash
sudo systemctl start demo-veilleur
sudo rm /etc/systemd/system/demo-veilleur.service
sudo systemctl daemon-reload
systemctl is-active demo-veilleur
systemctl is-enabled demo-veilleur
pgrep -a sleep
```

```text
active
not-found
21088 /usr/bin/sleep infinity
```

파일은 사라졌지만(`not-found`) 프로세스는 여전히 실행 중입니다. 유닛 파일을 삭제한다고
해서 이미 실행 중인 프로세스가 종료되지는 않습니다. 따라서 안전한 작업 순서는 **먼저
중지**, 그다음 비활성화, 그리고 필요한 경우 마지막에 제거입니다. 이제 시연을 깔끔하게
마무리해 보겠습니다. 고아가 된 프로세스는 메모리에 아직 남아 있는 유닛 이름으로 중지할 수
있습니다.

```bash
sudo systemctl stop demo-veilleur
sudo systemctl mask demo-veilleur
systemctl is-enabled demo-veilleur
sudo systemctl unmask demo-veilleur
ls /etc/systemd/system | grep demo
```

```text
Created symlink '/etc/systemd/system/demo-veilleur.service' → '/dev/null'.
masked
Removed '/etc/systemd/system/demo-veilleur.service'.
Removed '/etc/systemd/system/multi-user.target.wants/demo-veilleur.service'.
```

유닛 파일을 삭제했으므로 마스킹이 가능해지며(`masked` 상태), `unmask`를 실행하면
`/dev/null`로의 링크와 `multi-user.target.wants`에 남아 있던 끊어진 시작 링크를 모두
제거합니다. 이제 머신이 시연 이전의 원래 상태로 돌아왔습니다.

### 점검 과정에서 건드리지 말아야 할 항목

점검의 목적은 무작정 모든 것을 중지하는 것이 아니라 정확한 판단을 내리는 것입니다.
`sd_*` 프로그램과 커널 자체 프로그램은 **정상적인 항목**입니다. 이를 해제하면 머신의
서비스들이 네트워크 필터링이나 장치 제어 기능을 잃게 됩니다. 그러므로 조치를 취하기 전에
반드시 대상 하나를 정확히 특정해야 합니다(프로그램 하나, PID 하나, 유닛 하나). 작업을
마친 뒤에는 시스템이 자체적으로 적재한 프로그램이 목록에서 사라지지 않았는지 다시
확인하세요.
