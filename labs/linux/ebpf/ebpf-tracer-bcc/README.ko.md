# 실습 — eBPF 추적 도구로 커널 추적하기

## 핵심 복습

[**연계 가이드에서 bpftrace 살펴보기**](https://www.stephane-robert.info/en/docs/linux/going-deeper/ebpf/trace/bpftrace/) (영문)

eBPF를 사용하면 커널 내부에 작은 프로그램을 적재하여 커널의 동작을 **관찰**할 수
있습니다. 열리는 모든 파일, 실행되는 모든 프로그램, 수립되는 모든 연결을 그대로 볼 수
있습니다. 머신 설정을 변경하거나 애플리케이션 쪽에 무언가를 설치할 필요가 전혀 없으며,
지나가는 시스템 콜을 실시간으로 지켜보기만 하면 됩니다. 이 실습에서는 두 가지 계열의
도구로 이러한 추적 결과를 읽는 법을 익힙니다. 바로 바로 실행할 수 있는 명령어 모음인
**BCC**와 한 줄짜리 추적 언어를 제공하는 **bpftrace**입니다.

## 개념 및 실습 강의

아래 예제에서는 직접 수동으로 실행하는 일회성 명령어(`cat`, `ls`, `date`)를 관찰합니다.
실제 과제에서는 다른 문제가 주어지며, 무엇을 관찰해야 하는지 스스로 찾아내야 합니다.
본문에 수록된 모든 출력 결과는 AlmaLinux 10.2(커널 6.12, `bcc-tools 0.35.0`,
`bpftrace 0.24.2`)와 Ubuntu 24.04(커널 6.8, `bpfcc-tools 0.29.1`, `bpftrace 0.20.2`)에서
직접 실행해 얻은 것입니다.

### 항상 root 권한이 필요합니다

eBPF 프로그램은 커널에 적재되므로 오직 `root`만 이를 수행할 수 있습니다. `sudo` 없이
실행하면 두 도구 계열 모두 각자의 방식으로 실행을 거부합니다.

```bash
bpftrace -e 'BEGIN { exit(); }'
```

```text
ERROR: bpftrace currently only supports running as the root user.
```

BCC 도구는 훨씬 더 요란하게 실패합니다. `could not open bpf map: infotmp, error:
Operation not permitted` 메시지와 함께 Python 트레이스백(traceback)이 출력됩니다.
`Operation not permitted`로 끝나는 Python 트레이스백이 보이면 다른 원인을 찾을 필요 없이
`sudo`를 붙여 다시 실행하세요. 이러한 동작은 `kernel.unprivileged_bpf_disabled` 커널
매개변수 때문입니다. 두 배포판 모두 이 값이 `2`로 설정되어 있어 일반 사용자의 eBPF 사용을
금지합니다.

### BCC 설치 및 도구 위치 확인

패키지 이름과 명령어 이름은 배포판 계열에 따라 다릅니다. AlmaLinux 10에서는 다음과
같습니다.

```bash
sudo dnf install bcc-tools
rpm -ql bcc-tools | grep -E '/(open|exec)snoop$'
```

```text
/usr/share/bcc/tools/execsnoop
/usr/share/bcc/tools/opensnoop
```

이 도구들은 `/usr/share/bcc/tools/` 디렉터리에 설치되는데, 이 경로는 `PATH`에 **포함되어
있지 않습니다**. 따라서 그냥 `opensnoop`만 입력하면 `command not found` 오류가 납니다.
전체 경로로 호출하거나 현재 세션의 `PATH`에 이 디렉터리를 추가해 사용하세요.

Ubuntu 24.04에서는 패키지 이름이 `bpfcc-tools`이며, 이미 `PATH`에 포함된 디렉터리에
모든 명령어가 `-bpfcc` 접미사가 붙은 형태로 설치됩니다(`opensnoop-bpfcc`,
`execsnoop-bpfcc`). 옵션은 동일하며 이름만 다릅니다. 매뉴얼 페이지 이름은 AlmaLinux에서
`bcc-opensnoop`, Ubuntu에서 `opensnoop-bpfcc`입니다.

설치와 관련해 알아 두면 좋은 세부 사항이 하나 있습니다. `bcc-tools` 패키지는 종속성으로
`kernel-devel`을 함께 가져오는데, 이때 dnf는 현재 실행 중인 커널과 일치하는 버전이
아니라 **가장 최신** 버전을 설치합니다. 이 실습을 준비할 당시에도 실행 중인 커널은
`6.12.0-211.64.1`이었지만 `kernel-devel`은 `211.65.1`로 설치되었습니다.

```bash
uname -r
rpm -q kernel-devel
ls -L /lib/modules/$(uname -r)/build
```

이런 경우 `/lib/modules/<active kernel>/build` 링크는 존재하지 않는 대상을 가리키게
됩니다. 그럼에도 도구는 정상 동작했습니다. BCC가 `kheaders` 커널 모듈을 이용해
`/tmp/kheaders-<active kernel>` 경로에 커널 헤더를 스스로 재구성했기 때문입니다. 만약
도구가 커널 헤더를 찾을 수 없다는 오류를 낸다면 먼저 `uname -r`과 `rpm -q kernel-devel`
결과를 비교해 보세요. 최신 커널로 재부팅하면 이 불일치가 해소됩니다.

### 열린 파일 추적: `opensnoop`

`opensnoop`은 파일이 열리는 순간마다 이를 요청한 프로그램 이름과 함께 화면에 출력합니다.
출력이 너무 많이 쏟아지지 않도록 `cat` 명령어만 골라 관찰해 보겠습니다. 첫 번째
터미널에서 다음 명령을 실행하세요.

```bash
sudo /usr/share/bcc/tools/opensnoop -n cat
```

두 번째 터미널에서 `cat /etc/hostname`을 실행하면 첫 번째 터미널에 다음과 같이
출력됩니다.

```text
PID    COMM               FD ERR PATH
25205  cat                 3   0 /etc/ld.so.cache
25205  cat                 3   0 /lib64/libc.so.6
25205  cat                 3   0 /etc/hostname
```

각 열은 명확한 의미를 가집니다.

- **PID**: 파일을 여는 프로세스 번호로, 이후 `ps`로 해당 프로세스를 다시 조회할 때
  유용합니다.
- **COMM**: 프로그램 이름입니다(커널에 의해 15자로 제한됩니다).
- **FD**: 할당받은 파일 디스크립터 번호이며, 열기에 실패한 경우 `-1`이 표시됩니다.
- **ERR**: 연관된 오류 코드입니다(예를 들어 파일을 찾지 못한 경우 `2`).
- **PATH**: 프로그램이 요청한 파일 경로 그대로입니다.

`cat`이 요청한 파일을 열기 전에 먼저 시작에 필요한 라이브러리 두 개를 여는 것을 볼 수
있습니다. 이처럼 유용한 정보 주변에는 항상 프로그램 시작 시 발생하는 잡음이 섞여
있습니다. 이를 줄이는 데 도움이 되는 세 가지 옵션이 있습니다. `-n cat`은 이름에 `cat`이
**포함된** 프로그램만 남깁니다. `-p 25205`는 특정 프로세스 하나만 추적합니다. `-d 10`은
10초 뒤에 추적을 자동 종료하므로 수동으로 중단할 필요가 없습니다.

리다이렉션과 관련된 함정도 하나 있습니다. 출력을 파일로 보낼 때 Python이 출력을
버퍼링하므로, `timeout`으로 강제 종료하면 아직 기록되지 않은 내용이 모두 유실됩니다.
명령 앞에 `PYTHONUNBUFFERED=1`을 지정하거나, 가급적 `-d` 옵션을 사용하세요.

### 실행된 프로그램 추적: `execsnoop`

`execsnoop`은 프로그램 실행에 대해 같은 역할을 합니다. `execve` 호출 한 번당 한 줄씩
부모 프로세스 정보와 함께 출력합니다. 한 터미널에서 `execsnoop`을 실행한 뒤, 다른
터미널에서 `bash -c 'ls /etc > /dev/null; date > /dev/null'`을 실행해 보세요.

```bash
sudo /usr/share/bcc/tools/execsnoop
```

```text
COMM             PID     PPID    RET ARGS
bash             25219   25190      0 /bin/bash -c ls /etc > /dev/null; date > /dev/null
ls               25220   25219      0 /bin/ls /etc
date             25221   25219      0 /bin/date
```

여기서 눈여겨보아야 할 열은 부모 프로세스 번호인 **PPID**입니다. PID 25219인 `bash`가
두 자식 프로세스 `ls`와 `date`를 실행했고, 둘 다 `PPID 25219`를 가지고 있습니다. `bash`
줄 자체에는 또 다른 부모 프로세스(25190, 현재 세션의 셸)가 표시됩니다. 어떤 프로그램이
주기적으로 명령어를 실행한다면 그 자식 프로세스들이 일정한 PPID를 달고 계속 흘러가므로,
바로 그 숫자가 추적의 실마리가 됩니다. `RET`은 실행이 성공했을 때 `0`이 됩니다.

PID로 프로그램 이름과 명령줄을 확인하려면 `ps`면 충분합니다.

```bash
ps -o pid,ppid,comm,args -p 25219
```

```text
    PID    PPID COMMAND         COMMAND
  25219   25190 bash            bash -c ls /etc > /dev/null; date > /dev/null
```

실제 머신에서는 시스템 작업들도 끊임없이 프로그램을 실행하므로 `execsnoop` 출력에
본인이 실행한 명령 외의 항목이 훨씬 많이 나타납니다. `-n`(실행되는 명령에서 검색할
패턴)이나 `-P`(부모 프로세스의 PID)로 필터링하지 않으면 원하는 정보가 금방 묻혀
버립니다.

### bpftrace: 같은 추적을 한 줄로 작성하기

`bpftrace`는 미리 만들어진 도구 모음을 제공하지 않고, 관찰할 이벤트를 간결한 미니 언어로
직접 기술합니다. 앞서 본 `cat` 대상 `opensnoop`을 한 줄로 재현하면 다음과 같습니다.

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/ { printf("%s %s\n", comm, str(args->filename)); }'
```

```text
Attached 1 probe
cat /etc/ld.so.cache
cat /lib64/libc.so.6
cat /etc/hostname
```

이 한 줄을 왼쪽에서 오른쪽으로 읽어 보겠습니다. `tracepoint:syscalls:sys_enter_openat`은
**프로브**로, `openat` 시스템 콜이 발생할 때마다 동작합니다. 슬래시 사이의 필터
(`/comm == "cat"/`)는 `cat`이 호출한 경우만 남깁니다. 중괄호 안의 블록은 출력할 내용을
지정합니다. `comm`(프로그램 이름)과 `str(args->filename)`(요청된 경로를 문자열로 변환한
값)을 출력합니다. Ubuntu 24.04의 bpftrace 0.20은 `Attached 1 probe` 대신 `Attaching 1
probe...`를 출력하지만 문구만 다를 뿐 동작은 같습니다.

두 도구 계열은 서로 보완 관계에 있습니다. BCC는 자주 묻는 질문에 곧바로 답을 줍니다.
bpftrace는 약간의 문법을 익히는 대신 기존 도구가 다루지 않는 질문까지 자유롭게 던질 수
있게 해 줍니다.

### 도구가 실제로 정상 동작하는지 확인하기

도구가 설치되어 있다고 해서 반드시 정상 동작하는 것은 아닙니다. 권한 문제나 커널 헤더
문제로 eBPF 프로그램 적재가 실패할 수 있는데, `--help`는 아무것도 적재하기 전에 출력되고
끝나므로 이런 문제를 드러내지 못합니다. 가장 간단한 확인 방법은 도구를 1초 동안 실제로
실행해 보는 것입니다.

```bash
sudo /usr/share/bcc/tools/opensnoop -d 1 > /dev/null; echo $?
```

```text
0
```

종료 코드가 `0`이면 도구가 프로그램을 컴파일해 커널에 적재하고 깔끔하게 종료되었음을
입증합니다. 실제 과제 검증에서도 바로 이 검사를 적용합니다.
