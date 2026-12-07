# 실습 — tuned 성능 프로파일

## 핵심 복습

[**tuned 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/tuned/) (영문)

`tuned`는 커널과 sysfs 튜닝 설정을 이름으로 묶어 한꺼번에 적용합니다. `tuned-adm list`는 사용 가능한 프로파일 목록을, `tuned-adm active`는 현재 활성 프로파일을 보여 주며, `tuned-adm profile <name>`으로 프로파일을 전환합니다. 선택한 프로파일은 `/etc/tuned/active_profile`에 저장되므로 재부팅 후에도 유지됩니다. 이 기능이 동작하려면 `tuned` 서비스가 실행 중이어야 합니다.

## 개념 및 실습 강의

아래 예제에서는 `balanced`, `powersave`, 그리고 직접 만든 `atelier-demo` 프로파일 사이를 오가며 전환합니다. 실제 챌린지에서는 다른 용도에 맞는 다른 프로파일을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설정 방법과 프로파일이 실제로 적용되었는지 검증하는 절차를 익히는 것입니다. 모든 출력 결과는 `tuned-2.27.0`이 설치된 AlmaLinux 10 VM에서 수집했습니다.

### 프로파일의 저장 위치와 현재 활성 프로파일 확인

프로파일은 `tuned.conf` 파일을 담고 있는 하나의 디렉터리입니다. 프로파일이 저장되는 위치는 두 곳이며, 이에 따른 우선순위 규칙이 존재합니다.

| 위치 | 내용 |
|---|---|
| `/usr/lib/tuned/profiles/<name>/tuned.conf` | 배포판이 제공하는 기본 프로파일(직접 수정 금지) |
| `/etc/tuned/profiles/<name>/tuned.conf` | 사용자가 작성하는 로컬 프로파일 |

시스템 프로파일과 이름이 같은 로컬 프로파일은 시스템 프로파일을 **대체**합니다. 실제로 `/etc/tuned/profiles/powersave/tuned.conf`에 `summary=Version locale de powersave` 한 줄만 넣어 확인해 보면 `tuned-adm list`에 해당 설명이 표시되며, 로컬 디렉터리를 삭제하자마자 다시 시스템 기본 설명으로 돌아옵니다.

현재 상태는 세 곳에서 확인할 수 있으며, 각각 알려 주는 의미가 다르므로 세 가지 모두 알아 두어야 합니다.

```bash
tuned-adm active                  # 현재 데몬이 적용 중인 프로파일
cat /etc/tuned/active_profile     # 다음 부팅 시 다시 적용될 프로파일
cat /etc/tuned/profile_mode       # auto(권장 자동 선택) 또는 manual(수동 지정)
```

아무 작업도 하지 않은 시연 VM의 초기 상태는 다음과 같습니다.

```text
Current active profile: virtual-guest
virtual-guest
auto
```

`auto`는 아무도 프로파일을 수동으로 고르지 않았다는 뜻입니다. 이때 `tuned`는 `tuned-adm recommend`에 판단을 맡기며, 이 도구는 머신의 역할을 조사해 여기서는 `virtual-guest`를 반환합니다. `tuned-adm profile <name>`을 한 번이라도 실행하면 모드가 `manual`로 바뀌며, 이후로는 자동 권장 값을 참조하지 않습니다.

```bash
tuned-adm list
```

```text
Available profiles:
- balanced                    - General non-specialized tuned profile
- balanced-battery            - Balanced profile biased towards power savings changes for battery
- desktop                     - Optimize for the desktop use-case
- hpc-compute                 - Optimize for HPC compute workloads
- latency-performance         - Optimize for deterministic performance at the cost of increased power consumption
- network-latency             - ... focused on low latency network performance
- powersave                   - Optimize for low power consumption
[...]
Current active profile: virtual-guest
```

프로파일은 머신의 **용도**에 따라 선택합니다. 응답 시간에 민감한 워크로드에는 `latency-performance` 또는 `network-latency`, 배터리 구동 환경에는 `powersave`, 가상 머신에는 `virtual-guest`, 판단이 애매할 때는 `balanced`를 사용합니다. 전체 목록과 비교표는 연계 가이드에서 확인할 수 있습니다. 프로파일을 잘못 고르더라도 시스템이 망가지지는 않습니다. 기껏해야 최적화가 덜 될 뿐이며, `tuned-adm profile`을 다시 실행하면 바로 수정할 수 있습니다.

### 프로파일이 실제로 조정하는 것: sysctl 파일이 아닌 플러그인

`tuned.conf` 파일을 열어 보면 프로파일이 단순한 `sysctl` 목록이 아니라는 점을 바로 알 수 있습니다. 대괄호로 묶인 각 섹션이 하나의 **플러그인**입니다.

```bash
sed -n '1,20p' /usr/lib/tuned/profiles/balanced/tuned.conf
```

```text
[main]
summary=General non-specialized tuned profile

[modules]
cpufreq_conservative=+r

[cpu]
governor=schedutil|ondemand|powersave
energy_perf_bias=normal
boost=1

[acpi]
platform_profile=balanced
[...]
[scsi_host]
alpm=med_power_with_dipm
```

`[cpu]`는 CPU 주파수 거버너를 제어하고, `[modules]`는 커널 모듈을 적재하거나 해제하며, `[scsi_host]`는 `/sys`에 값을 쓰고, `[vm]`과 `[sysctl]`은 커널 매개변수를 설정합니다. 가상 머신에서 프로파일 적용이 부분적으로 실패할 수 있는 이유가 바로 여기에 있습니다. 일부 플러그인이 제어하려는 하드웨어를 하이퍼바이저가 노출하지 않기 때문입니다.

`include=` 키워드를 사용하면 기존 프로파일을 통째로 복사하지 않고 **파생**할 수 있습니다.

```bash
grep -rn '^include' /usr/lib/tuned/profiles/*/tuned.conf
```

```text
/usr/lib/tuned/profiles/balanced-battery/tuned.conf:7:include=balanced
/usr/lib/tuned/profiles/desktop/tuned.conf:7:include=balanced
/usr/lib/tuned/profiles/hpc-compute/tuned.conf:8:include=latency-performance
/usr/lib/tuned/profiles/network-latency/tuned.conf:7:include=latency-performance
[...]
```

배포판에 기본 포함된 프로파일의 대부분은 파생 프로파일입니다. 서너 개의 기본 프로파일 위에 목적별 변형을 덧붙이는 구조로 되어 있습니다.

### 사용자 정의 프로파일 작성하기

실무에서는 기본 제공되는 열다섯 가지 프로파일 중 하나를 그대로 쓰기보다 "이 프로파일을 바탕으로 내 설정 두 가지를 덧붙이고 싶다"는 요구가 훨씬 많습니다. 이때는 복사하지 말고 파생하세요.

```bash
sudo mkdir -p /etc/tuned/profiles/atelier-demo
sudo tee /etc/tuned/profiles/atelier-demo/tuned.conf <<'EOF'
[main]
summary=Profil de demonstration derive de balanced
include=balanced

[sysctl]
vm.swappiness = 45
net.core.somaxconn = 2048
EOF
```

서비스를 재시작하지 않아도 프로파일 목록에 즉시 나타납니다.

```text
- atelier-demo                - Profil de demonstration derive de balanced
```

이제 프로파일을 적용하고 전후 값을 비교해 보겠습니다.

```bash
sysctl -n vm.swappiness net.core.somaxconn     # 30과 4096
sudo tuned-adm profile atelier-demo
sysctl -n vm.swappiness net.core.somaxconn     # 45와 2048
```

`tuned-adm profile_info`를 실행하면 읽어 들인 `summary`가 실제로 로컬 파일에 작성한 내용임을 함께 확인할 수 있습니다.

### `tuned-adm verify`로 검증하고 실제 로그 읽기

`tuned-adm verify`는 현재 시스템의 실제 상태를 다시 읽어 활성 프로파일이 기대하는 설정값과 비교합니다. "지금도 내 프로파일이 그대로 적용되어 있는가?"라는 질문에 답해 주는 명령어입니다. 일부러 설정 이탈(drift)을 일으켜 보겠습니다.

```bash
sudo sysctl -w vm.swappiness=90
sudo tuned-adm verify
```

```text
Verification failed, current system settings differ from the preset profile.
You can mostly fix this by restarting the TuneD daemon, e.g.:
  systemctl restart tuned
```

이 메시지는 **무엇이** 어긋났는지 알려 주지 않습니다. 자세한 내용은 오직 `/var/log/tuned/tuned.log`에서만 확인할 수 있습니다.

```text
ERROR  tuned.plugins.base: verify: failed: 'vm.swappiness' = '90', expected '45'
INFO   tuned.plugins.base: verify: passed: 'net.core.somaxconn' = '2048'
```

`sudo systemctl restart tuned`를 실행하면 프로파일이 다시 적용되면서 `vm.swappiness`가 45로 돌아옵니다.

한편 이 VM에서는 설정을 건드리지 **않았더라도** `verify`가 다음 항목들 때문에 실패합니다.

```text
ERROR  verify: failed: 'module 'cpufreq_conservative' is not loaded'
ERROR  verify: failed: device host0: 'alpm' = 'max_performance', expected 'med_power_with_dipm'
ERROR  verify: failed: device cpu0: 'boost' = 'None', expected '1'
```

이 세 줄은 모두 방금 작성한 `tuned.conf`가 아니라 상속받은 `balanced` 프로파일에서 비롯된 것입니다. 이는 `include=`가 정상적으로 동작하고 있다는 구체적인 증거이기도 합니다. 동시에 연계 가이드에서 언급하는 가상 머신 환경의 "정상적인" 실패 사례입니다. `cpufreq_conservative` 모듈은 커널에 내장되어 있고(`modprobe: FATAL: Module cpufreq_conservative is builtin`), 가상 디스크는 전력 관리 제어를 거부합니다(`Errno 95 Operation not supported`). 물리 하드웨어에서는 `verify`가 통과해야 합니다.

> 알아 두어야 할 함정: 프로파일을 진단할 때 `journalctl -u tuned`는 도움이 되지 않습니다. 프로파일을 완전히 전환하는 동안에도 systemd가 남긴 `Starting`/`Started` 다섯 줄만 출력합니다. 플러그인별, 항목별 상세 기록은 모두 `/var/log/tuned/tuned.log`에 저장됩니다.

### 몇 시간을 허비하게 만드는 함정: tuned와 `/etc/sysctl.d/`

이 VM에서 커널 기본값이 60인 `vm.swappiness`가 30으로 설정되어 있지만, 이를 선언한 sysctl 파일은 **하나도** 없습니다.

```bash
grep -rn swappiness /etc/sysctl.conf /etc/sysctl.d/ /usr/lib/sysctl.d/
# (일치하는 결과 없음)
grep -n swappiness /usr/lib/tuned/profiles/virtual-guest/tuned.conf
# 23:vm.swappiness = 30
```

원인은 활성 프로파일입니다. 첫 번째로 익혀야 할 습관은 **존재하지 않는 `sysctl` 파일을 찾아 헤매기 전에 먼저 tuned 프로파일을 확인하는 것**입니다.

그렇다면 양쪽 모두가 같은 매개변수를 선언했을 때는 누가 이길까요? 서비스 자체는 `systemd-sysctl`보다 **나중에** 시작됩니다.

```bash
systemctl show tuned.service -p After --value | tr ' ' '\n' | grep sysctl
# systemd-sysctl.service
```

이것만 보면 tuned가 관리자 설정을 덮어쓸 것 같지만, 실제 머신에서는 정반대로 동작합니다. 경쟁하는 설정 파일을 하나 넣어 확인해 보겠습니다.

```bash
echo 'vm.swappiness = 60' | sudo tee /etc/sysctl.d/99-atelier.conf
sudo systemctl restart tuned
sysctl -n vm.swappiness       # 60
```

시스템을 완전히 **재부팅**한 뒤에도 값은 여전히 60입니다. tuned 로그를 보면 그 이유가 나옵니다.

```text
INFO  tuned.plugins.plugin_sysctl: reapplying system sysctl
INFO  tuned.plugins.plugin_sysctl: Overriding sysctl parameter 'vm.swappiness' from '30' to '60'
```

이는 `/etc/tuned/tuned-main.conf`에서 기본으로 켜져 있는 `reapply_sysctl = 1` 옵션 때문입니다. tuned는 자신의 프로파일을 적용한 뒤 `/etc/sysctl.d/`를 **다시 읽어** 관리자 설정에 최종 우선권을 넘겨줍니다. 실제 우선순위는 다음과 같습니다.

1. tuned 프로파일이 커널 기본값을 이깁니다.
2. `/etc/sysctl.d/`의 파일이 tuned 프로파일을 이깁니다.

실무상 결과도 기억해 두세요. 이렇게 충돌이 발생하면 `tuned-adm verify`가 실패하며, 이는 지극히 정상적인 결과입니다. 로그에 `'vm.swappiness' = '60', expected '30'`이 기록되는데, 즉 "시스템이 현재 프로파일과 일치하지 않는다"는 뜻입니다. 버그가 아니라 의도된 우선순위 조정 결과입니다.

### 원복되는 설정과 남는 설정

두 가지 메커니즘이 함께 공존하지만, 설정을 되돌리는 방식은 서로 다릅니다.

`tuned`는 자신이 바꾼 값을 **복원**합니다. 다른 프로파일로 전환할 때, 이전 프로파일을 적용하기 전에 기록해 두었던 원래 값으로 되돌려 놓습니다.

```bash
sudo tuned-adm profile atelier-demo     # swappiness 45, somaxconn 2048
sudo tuned-adm profile balanced         # swappiness 60, somaxconn 4096
```

`tuned-adm off`도 같은 방식으로 동작하되 한층 더 전면적으로 원복합니다.

```bash
sudo tuned-adm off
tuned-adm active
```

```text
No current active profile.
```

`virtual-guest` 프로파일에서 전후를 측정해 보면 `vm.swappiness`가 30에서 60으로, `vm.dirty_ratio`가 30에서 20으로 커널 기본값까지 되돌아갑니다. 로그에서도 `terminating TuneD, rolling back all changes`를 확인할 수 있습니다. 다만 두 가지 부수 효과를 기억해야 합니다. `/etc/tuned/active_profile`이 **비어 있게** 되고, `/etc/tuned/profile_mode`는 `manual`로 바뀝니다. 즉 `off` 상태 역시 영구적으로 유지됩니다. 자동 권장 프로파일로 되돌리려면 다음 명령을 실행하세요.

```bash
sudo tuned-adm auto_profile
```

반면 `/etc/sysctl.d/`는 **아무것도** 복원하지 않습니다. 앞서 넣었던 파일을 삭제해도 변경된 값은 그대로 남아 있으며, `sysctl --system`을 다시 실행해도 원래대로 돌아오지 않습니다.

```bash
sudo rm -f /etc/sysctl.d/99-atelier.conf
sysctl -n vm.swappiness           # 여전히 60
sudo sysctl --system >/dev/null
sysctl -n vm.swappiness           # 여전히 60
sudo systemctl restart tuned
sysctl -n vm.swappiness           # 30: 프로파일이 다시 주도권을 잡음
```

`sysctl` 값은 재부팅 전까지 메모리에 그대로 유지됩니다. 파일을 지우면 지시문만 사라질 뿐 이미 적용된 효과까지 취소되지는 않습니다. 여기서는 tuned 프로파일이 해당 매개변수를 명시적으로 선언하고 있었기 때문에 tuned를 재시작해 값을 복구할 수 있었습니다. tuned가 없었다면 `sysctl -w`로 직접 되돌려야 했을 것입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `Cannot talk to TuneD daemon via DBus. Is TuneD daemon running?` | 서비스가 중지됨: `sudo systemctl enable --now tuned` 실행 |
| `It seems that tuned daemon is not running, preset profile is not activated` | 동일 원인. 이어서 나오는 `Preset profile:` 줄이 부팅 시 적용될 프로파일을 표시 |
| `Unable to switch profile: Requested profile 'x' doesn't exist.` | 프로파일 이름 오타. 기존 프로파일이 그대로 유지되며 망가지는 것은 없음 |
| `Verification failed, current system settings differ...` | `/var/log/tuned/tuned.log` 확인: `verify: failed:` 줄에 문제 매개변수가 표시됨 |
| `alpm`, `boost` 또는 커널 모듈에서 `verify` 실패 | VM 환경의 정상 동작: 하드웨어 제어 불가, `systemctl restart tuned`로 가능한 항목만 재적용 |
| 매개변수에 프로파일 값이 적용되지 않음 | `/etc/sysctl.d/`의 파일이 같은 항목을 선언해 우선 적용됨(`reapply_sysctl`) |
| 선언한 파일이 없는데 매개변수 값이 변경되어 있음 | tuned 프로파일 설정임: `grep -n <param> /usr/lib/tuned/profiles/<profile>/tuned.conf`로 확인 |
| 재부팅 후 프로파일이 의도한 것과 달라짐 | `/etc/tuned/active_profile`과 `/etc/tuned/profile_mode` 확인: `auto` 모드에서는 `tuned-adm recommend`가 결정 |
| `journalctl -u tuned`에 유용한 정보가 없음 | 정상 동작: 상세 로그는 `/var/log/tuned/tuned.log`에 기록됨 |

모든 실습 변경 사항을 원복하고 초기 상태로 돌아가려면 다음 명령을 실행하세요.

```bash
sudo rm -rf /etc/tuned/profiles/atelier-demo
sudo rm -f /etc/sysctl.d/99-atelier.conf
sudo tuned-adm auto_profile
```
