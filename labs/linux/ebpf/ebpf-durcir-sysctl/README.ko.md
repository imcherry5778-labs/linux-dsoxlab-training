# 실습 — 커널 설정 보안 강화 및 영구 적용

## 핵심 복습

[**연계 가이드에서 eBPF 보안 강화 살펴보기**](https://www.stephane-robert.info/en/docs/linux/going-deeper/ebpf/hardening/harden-ebpf/) (영문)

Linux 커널은 `sysctl` 명령어로 읽고 변경할 수 있는 수백 개의 커널 매개변수(설정)를
제공합니다. 이 가운데 일부는 누가 어떤 작업을 수행할 수 있는지, 예를 들어 커널에 eBPF
프로그램을 적재할 수 있는지를 결정합니다. 이 실습에서는 신뢰할 수 있는 보안 강화(하드닝)의
세 가지 핵심 동작을 익힙니다. 설정 값을 **읽고**, **변경하고**, 무엇보다 다음 부팅
이후에도 그대로 유지되도록 **영구 적용**하는 것입니다. 가장 흔한 함정은 값을 설정하는 것
자체가 아니라, 그 값이 계속 유지될 것이라고 착각하는 데 있습니다.

## 개념 및 실습 강의

아래 예제에서는 eBPF와 무관한 설정(`vm.swappiness`, 커널이 메모리를 스왑으로 얼마나
적극적으로 내보낼지 결정하는 매개변수)을 사용합니다. 실제 과제에서는 다른 문제가
주어지므로, 여기서 익힌 원리를 그대로 응용해 해결하세요. 본문에 수록된 모든 출력 결과는
초기 상태의 AlmaLinux 10.2(커널 6.12)와 Ubuntu 24.04(커널 6.8)에서 직접 실행해 얻은
것입니다.

### 커널 설정 읽고 변경하기: `sysctl`

커널 설정은 `/proc/sys` 가상 파일 시스템(pseudo-filesystem) 아래의 파일이며, `sysctl`은
이를 `key = value` 형식으로 읽어 들입니다. 키에 들어 있는 점(`.`)은 파일 경로의
슬래시(`/`)를 대신합니다.

```bash
sysctl vm.swappiness
```

```text
vm.swappiness = 30
```

Ubuntu 24.04에서는 초기 값이 `60`입니다. **기본값은 배포판마다 다르므로**, 값을
설정하기 전에 먼저 현재 값을 읽어 두어야 합니다. 값을 즉시 변경하려면 root 권한으로
`-w` 옵션을 붙여 실행하세요.

```bash
sudo sysctl -w vm.swappiness=10
```

```text
vm.swappiness = 10
```

커널은 새 값을 즉시 적용합니다. 일부 설정은 일반 계정으로 읽는 것조차 허용되지 않으며,
이 경우 `sysctl`이 `permission denied on key '<key>'` 오류를 반환합니다. 이때 `sudo`를
사용하면 해결됩니다. eBPF 프로그램의 JIT(just-in-time) 컴파일러와 관련된
`net.core.bpf_jit_harden` 설정이 대표적입니다.

```bash
sysctl net.core.bpf_jit_harden
sudo sysctl net.core.bpf_jit_harden
```

```text
sysctl: permission denied on key 'net.core.bpf_jit_harden'
net.core.bpf_jit_harden = 1
```

두 번째 줄의 출력은 AlmaLinux에서 얻은 결과이며, Ubuntu 24.04에서는 같은 `sudo` 명령을
실행했을 때 `0`이 반환됩니다. 여기서도 **두 배포판의 초기 상태가 서로 다르다는 점**을
확인할 수 있습니다.

### 두 가지 eBPF 설정과 각 값의 의미

eBPF는 `bpf()`라는 시스템 콜을 통해 커널에 작은 프로그램을 적재할 수 있게 해 줍니다.
이 호출을 제어하는 설정은 두 가지입니다. 첫 번째인 `kernel.unprivileged_bpf_disabled`는
**비특권** 사용자(`root` 권한이나 별도의 capability가 없는 일반 계정)가 `bpf()`를 호출할
수 있는지 결정합니다. 커널 문서는 다음 세 가지 값을 정의합니다.

| 값 | 비특권 호출자에 대한 영향 | 되돌리기 가능 여부 |
| --- | --- | --- |
| `0` | `bpf()` 허용 | 가능 |
| `1` | `bpf()` 거부 | **불가** (다음 재부팅 전까지) |
| `2` | `bpf()` 거부 | 가능 |

두 번째 설정인 `net.core.bpf_jit_harden`은 eBPF 프로그램을 실시간으로 프로세서 명령어로
변환하는 **JIT**(just-in-time) 컴파일러에 작용합니다. "JIT 스프레이(JIT spraying)"
공격은 생성되는 기계어 코드에 공격자가 영향을 미치는 기법이며, 보안 강화(하드닝) 기능은
상수를 난독화(blinding)해 이를 차단합니다.

| 값 | 동작 |
| --- | --- |
| `0` | 보안 강화(하드닝) 비활성화 |
| `1` | 비특권 호출자가 적재한 프로그램에만 활성화 |
| `2` | `root`가 적재한 프로그램을 포함해 **모든** 프로그램에 활성화 |

첫 번째 표의 '되돌리기 가능 여부' 열을 꼭 기억해 두세요. 뒤에서 매우 중요하게 다룹니다.

### 실행 중 변경한 설정은 유지되지 않습니다

`sysctl -w`로 설정한 값은 커널 메모리에만 존재하며 다른 어느 곳에도 저장되지 않습니다.
다음 부팅 시 커널은 기본값으로 시작한 뒤 `systemd-sysctl` 서비스가 설정 파일을 차례로
적용합니다. 따라서 어떤 파일에도 기록하지 않은 변경 사항은 모두 사라집니다. 설정 파일을
수동으로 다시 불러오려면 다음 명령을 실행하세요.

```bash
sudo sysctl --system > /dev/null
sysctl vm.swappiness
```

```text
vm.swappiness = 10
```

값이 여전히 `10`으로 유지되지만, 여기에는 오해하기 쉬운 이유가 있습니다. `sysctl --system`은
**파일에 적힌 내용만** 적용할 뿐, 파일에 언급되지 않은 키는 건드리지 않습니다. 원래의
기본값을 복원하거나 임의로 정리해 주지 않는 것입니다. 설정이 메모리에만 존재한다는 사실은
실제로 재부팅해 봐야 드러납니다. 반대로 이 재로드 명령은 재부팅하지 않고도 부팅 시 동작을
그대로 재현하는 방법이기도 합니다. 파일에 지정된 모든 설정이 다시 적용되기 때문입니다.

### 영구적으로 적용하기: `/etc/sysctl.d/` 설정 파일

영구 설정은 두 디렉터리에서 읽어 들이는 `.conf` 파일에 저장됩니다. 패키지가 제공하는
파일은 `/usr/lib/sysctl.d/`에, 관리자가 직접 작성하는 파일은 `/etc/sysctl.d/`에 둡니다.
초기 상태에서 `/etc/sysctl.d/`에는 AlmaLinux 10의 경우 `99-sysctl.conf` 파일 하나만
있고, Ubuntu 24.04에는 약 열 개의 파일(`10-kernel-hardening.conf`, `10-ptrace.conf`
등)이 들어 있습니다. 파일의 각 줄은 `key = value` 형식으로 작성합니다.

같은 키에 서로 다른 값을 지정하는 시연용 파일 두 개를 만들어 보겠습니다.

```bash
echo 'vm.swappiness = 20' | sudo tee /etc/sysctl.d/50-demo-reglage.conf
echo 'vm.swappiness = 40' | sudo tee /etc/sysctl.d/90-demo-reglage.conf
sudo sysctl --system | grep -E "demo|swappiness"
sysctl vm.swappiness
```

```text
* Applying /etc/sysctl.d/50-demo-reglage.conf ...
* Applying /etc/sysctl.d/90-demo-reglage.conf ...
vm.swappiness = 20
vm.swappiness = 40
vm.swappiness = 40
```

이 출력은 이 강의에서 가장 유용한 정보입니다. `sysctl --system`은 모든 디렉터리를 아울러
**파일 이름의 알파벳(사전) 순서대로** 각 파일을 읽으며(`Applying ...`) 순서대로 값을
적용합니다. 두 파일이 같은 키를 설정하면 **가장 마지막에 읽힌 파일이 우선합니다**.
여기서는 `90-demo-reglage.conf`가 `50-demo-reglage.conf`를 덮어써 커널이 최종적으로
`40`을 유지합니다. 파일 이름 앞에 숫자를 붙이는 이유도 여기에 있으며, `99-...`로
시작하는 파일은 거의 모든 다른 파일보다 마지막에 적용되어 최종 우선권을 갖습니다.

추측에 의존하지 않고 **어떤 파일이 특정 키를 설정하는지** 확인하려면, `sysctl`이 읽는
모든 경로에서 해당 키 이름을 검색하세요.

```bash
sudo grep -rn swappiness /etc/sysctl.d /usr/lib/sysctl.d /etc/sysctl.conf
```

```text
/etc/sysctl.d/50-demo-reglage.conf:1:vm.swappiness = 20
/etc/sysctl.d/90-demo-reglage.conf:1:vm.swappiness = 40
```

검색 결과에는 각 파일 경로와 줄 번호가 함께 표시됩니다. 존재할 이유가 없는 파일이라면
삭제하거나 수정한 뒤 설정을 다시 불러오세요. 예를 들어 `90-demo-reglage.conf`를 삭제하고
`sudo sysctl --system`을 실행하면 값이 다시 `20`으로 적용됩니다. 마지막으로 시연용 설정을
정리하세요.

```bash
sudo rm /etc/sysctl.d/50-demo-reglage.conf /etc/sysctl.d/90-demo-reglage.conf
sudo sysctl -w vm.swappiness=30
```

(`30`은 AlmaLinux의 초기 값이며, Ubuntu에서는 `60`을 사용하세요.)

### 값이 아닌 실제 동작 검증하기

설정 값을 읽어 보는 것은 관리자가 무엇을 기록했는지 보여 줄 뿐입니다. 커널이 실제로 어떻게
동작하는지 입증하려면 커널에 직접 요청해 봐야 합니다. 아래 Python 프로그램은 모든 배포판에
존재하는 비특권 계정인 `nobody` 사용자로 실행되어, 작은 eBPF 맵을 생성하는 `bpf()`
시스템 콜(`BPF_MAP_CREATE` 작업)을 호출합니다. 시스템 콜 번호는 아키텍처에 따라 다르며,
x86_64에서는 321, aarch64에서는 280입니다.

```bash
sudo -u nobody python3 - <<'PY'
import ctypes, errno, os, platform, struct

numeros = {"x86_64": 321, "aarch64": 280}
libc = ctypes.CDLL(None, use_errno=True)
attr = ctypes.create_string_buffer(128)
struct.pack_into("IIIII", attr, 0, 2, 4, 4, 1, 0)
retour = libc.syscall(numeros[platform.machine()], 0, attr, 128)
if retour >= 0:
    print("accepted: the kernel created the map (uid %d)" % os.getuid())
else:
    code = ctypes.get_errno()
    print("refused: %s (%s), uid %d" % (errno.errorcode[code], os.strerror(code), os.getuid()))
PY
```

```text
refused: EPERM (Operation not permitted), uid 65534
```

`EPERM`은 "작업이 허용되지 않음(Operation not permitted)"을 뜻하는 오류 코드입니다.
커널이 호출을 거부했으므로 해당 사용자에게 접근 통로가 닫혀 있음이 입증됩니다. 머신의
초기 상태에 따라 반대로 `accepted`로 시작하는 줄이 출력될 수도 있는데, 이는 통로가 아직
열려 있다는 뜻입니다. 같은 프로그램을 `sudo python3 -`(즉 `root` 권한)으로 실행하면 항상
허용됩니다. 이 결과는 호출 순간 실행 중인 커널 내부에서 결정되므로, 올바른 설정 파일을
작성했더라도 그 값이 커널에 적용되지 않았다면 동작은 달라지지 않습니다.

### 실습 머신에서 값 `1`이 함정인 이유

`kernel.unprivileged_bpf_disabled`의 값 `1`은 **되돌릴 수 없도록** 통로를 닫아 버립니다.
아래는 일회용 VM에서 값을 `1`로 설정한 뒤 다시 변경하려 했을 때 커널이 반환하는
응답입니다(실습 머신에서는 따라 하지 마세요).

```text
sudo sysctl -w kernel.unprivileged_bpf_disabled=1
kernel.unprivileged_bpf_disabled = 1
sudo sysctl -w kernel.unprivileged_bpf_disabled=0
sysctl: setting key "kernel.unprivileged_bpf_disabled": Operation not permitted
sudo sysctl -w kernel.unprivileged_bpf_disabled=2
sysctl: setting key "kernel.unprivileged_bpf_disabled": Operation not permitted
```

`2`로 바꾸려는 시도조차 커널이 거부합니다. 값 `1`은 머신을 재부팅할 때까지 잠긴 상태로
유지되기 때문입니다. 공격자가 설정을 다시 풀지 못하게 막아야 하는 운영 서버에서는 의도된
보호 기능이지만, 여러 번 시도하며 환경을 초기화해야 하는 실습 머신에서는 걸림돌이 됩니다.
과제에서 `2`를 기대하는 이유가 바로 여기에 있습니다.
