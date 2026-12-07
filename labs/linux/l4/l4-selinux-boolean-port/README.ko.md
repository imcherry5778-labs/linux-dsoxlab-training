# 실습 — SELinux 서비스 허용: 영구 불리언과 포트 레이블 지정

## 핵심 복습

[**SELinux 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) (영문)

강제(`enforcing`) 모드의 SELinux 환경에서는 SELinux를 끄지 않고 필요한 접근 권한만 정확히 허용합니다. **불리언**(boolean)은 미리 정의된 정책 스위치를 켜거나 끄며, `setsebool -P <bool> on` 명령으로 재부팅 후에도 영구적으로 유지합니다. **포트 레이블 지정**은 제한된(confined) 서비스가 비표준 포트에 바인딩할 수 있게 해 주며, `semanage port -a -t <type> -p tcp <port>` 명령을 사용합니다. 설정 조회는 `getsebool`과 `semanage port -l`로 수행합니다.

## 개념 및 실습 강의

아래 예제에서는 `deny_ptrace` 불리언과 `2222`번 포트에서 수신 대기하도록 구성하는 두 번째 SSH 서버를 다룹니다. 실제 챌린지에서는 다른 불리언과 다른 포트를 요구합니다. 절차와 원리를 익히면 그대로 응용할 수 있습니다. 여기에 수록된 모든 출력 결과는 `policycoreutils-python-utils` 3.10과 `audit` 4.0.3이 설치된 **AlmaLinux 10** VM에서 직접 기록한 것입니다.

### SELinux가 실제로 강제(`enforcing`) 모드인지 확인하기

SELinux가 동작하지 않고 있다면 이후의 모든 내용은 의미가 없습니다. 두 가지 명령어로 먼저 확인하세요.

```bash
getenforce
# Enforcing
sudo sestatus
```

```text
SELinux status:                 enabled
Loaded policy name:             targeted
Current mode:                   enforcing
Mode from config file:          enforcing
[...]
```

마지막 두 줄은 서로 다른 의미를 갖습니다. `Current mode`는 **지금 당장 적용 중인 모드**이고, `Mode from config file`은 **다음 부팅 시 적용될 모드**입니다. 두 값이 다르다면 누군가 수동으로 `setenforce`를 실행한 뒤 영구 반영하지 않았다는 뜻입니다. `setenforce`는 현재 모드만 바꾸기 때문입니다.

```bash
sudo setenforce 0 && getenforce   # Permissive
sudo setenforce 1 && getenforce   # Enforcing
```

> **이 실습에서는 `/etc/selinux/config` 파일을 수정하지 마세요.** 이 파일에 오타가 생기면 머신이 부팅되지 않을 수 있으며, 비활성화(`disabled`) 상태를 거치면 SELinux 없이 생성된 파일들에 레이블이 없으므로 다음 부팅 시 전체 파일 시스템 재레이블링(relabel)이 강제됩니다. 허용(`permissive`) 모드가 필요할 때는 `setenforce 0`으로 잠시 전환했다가 즉시 `setenforce 1`로 되돌리세요.

### 알맞은 불리언 찾기와 상태 확인

AlmaLinux 10의 `targeted` 정책은 **314개의 불리언**(`getsebool -a | wc -l`)을 제공합니다. 키워드로 원하는 불리언을 찾습니다.

```bash
getsebool -a | grep ptrace
# deny_ptrace --> off
```

`getsebool`은 현재 값만 보여 주지만, `semanage boolean -l`은 전체 맥락까지 함께 보여 줍니다.

```bash
sudo semanage boolean -l | grep deny_ptrace
```

```text
SELinux boolean                State  Default Description

deny_ptrace                    (off  ,  off)  Allow deny to ptrace
```

**괄호 안의 두 열을 반드시 기억하세요. 이 주제의 핵심이 여기에 있습니다.** 첫 번째 값은 **현재 상태**(`getsebool`이 반환하는 값)이고, 두 번째 값은 다음 부팅 시 다시 불러올 **정책에 기록된 상태**입니다. 두 값이 일치하는 한 문제는 없습니다.

### 주의할 함정: `-P` 없는 `setsebool`은 재부팅 후 사라집니다

`-P` 옵션 없이 불리언을 활성화해 보겠습니다. 효과는 즉시 나타나며 실제로 적용되어 `strace`가 더 이상 프로세스를 추적하지 못합니다.

```bash
time sudo setsebool deny_ptrace on
# real  0m0.019s
getsebool deny_ptrace
# deny_ptrace --> on
strace -c -f /bin/true
# strace: ptrace(PTRACE_TRACEME, ...): Permission denied
```

하지만 두 열의 값이 어긋나기 시작했고, **정책에 기록된 로컬 수정 사항**만 출력하는 `-C` 옵션은 **아무것도** 반환하지 않습니다.

```bash
sudo semanage boolean -l | grep deny_ptrace
# deny_ptrace                    (on   ,  off)  Allow deny to ptrace
sudo semanage boolean -l -C
# (출력 없음)
```

현재 상태는 `on`, 정책 상태는 `off`입니다. `-C` 목록에 보이지 않는 변경은 커널 메모리에만 임시로 존재합니다. 이제 재부팅해 보겠습니다.

```bash
sudo systemctl reboot
# 재접속한 뒤 확인:
getsebool deny_ptrace
# deny_ptrace --> off
```

설정이 사라졌습니다. 이 불리언에 의존하던 서비스는 몇 주 뒤에 갑자기 장애를 일으키게 되고, 아무도 그 원인을 떠올리지 못하게 됩니다.

반면 `-P` 옵션을 붙이면 변경 사항이 정책 저장소에 기록됩니다.

```bash
time sudo setsebool -P deny_ptrace on
# real  0m0.326s
sudo semanage boolean -l -C
# deny_ptrace                    (on   ,   on)  Allow deny to ptrace
```

두 열이 일치하고, 수정 내역이 `-C` 출력에도 명확히 나타납니다. 두 번째로 재부팅한 뒤에도 `getsebool deny_ptrace`는 여전히 `on`을 반환합니다.

이 VM에서 `-P`를 붙이면 **약 0.33초**, 빼면 **0.02초**가 걸려 약 15배 차이가 납니다. 임시 변경은 `/sys/fs/selinux`에 1바이트만 기록하지만, `-P`는 정책 전체를 다시 컴파일해 저장하기 때문입니다. 느리거나 부하가 큰 머신에서는 몇 초씩 걸리기도 하며, 바로 이 대기 시간 때문에 `-P` 옵션을 빼먹는 실수가 자주 벌어집니다.

마지막으로 `setsebool -P <bool> off`를 실행하면 값은 원래대로 돌아오지만 **`-C` 목록에는 흔적이 남습니다**. `semanage boolean`에는 개별 삭제용 `-d` 옵션이 없으며, 로컬 불리언 사용자 정의 항목 전체를 지우는 `-D` 옵션을 사용해야 목록에서 사라집니다.

```bash
sudo setsebool -P deny_ptrace off
sudo semanage boolean -l -C     # deny_ptrace가 여전히 (off , off) 상태로 남아 있음
sudo semanage boolean -D
sudo semanage boolean -l -C     # 비어 있음
```

### `semanage port`로 포트에 레이블 지정하기

제한된(confined) 도메인은 자신에게 허용된 **유형**(type)이 붙은 포트에만 바인딩할 수 있습니다. 먼저 현재 정책이 알고 있는 포트 정의를 확인합니다.

```bash
sudo semanage port -l | grep ssh_port_t
# ssh_port_t                     tcp      22
sudo semanage port -l | grep 2222
# (출력 없음: 2222는 어떤 유형에도 연결되어 있지 않음)
```

이제 원하는 유형에 포트를 추가합니다.

```bash
sudo semanage port -a -t ssh_port_t -p tcp 2222
sudo semanage port -l | grep ssh_port_t
# ssh_port_t                     tcp      2222, 22
```

**기억해야 할 핵심 옵션은 `-C`입니다.** 본인이 직접 추가한 항목만 필터링해 보여 주므로, 466줄에 달하는 정책 목록 속에서 자신의 수정 사항만 한눈에 찾을 수 있습니다.

```bash
sudo semanage port -l -C
```

```text
SELinux Port Type              Proto    Port Number

ssh_port_t                     tcp      2222
```

이미 다른 유형에 속해 있는 포트에 `-a`를 실행해도 명령이 중단되지 않습니다. 대신 경고 메시지를 출력하고 스스로 수정 모드로 전환합니다.

```bash
sudo semanage port -a -t ssh_port_t -p tcp 3306
# Port tcp/3306 already defined, modifying instead
```

`-a` 대신 `-m`을 사용하면 경고 메시지 없이 동일한 작업을 수행합니다. 이미 정의된 포트임을 알고 있다면 `-m`을 사용하는 습관을 들이세요. 의도가 명확할 뿐만 아니라 구버전 `policycoreutils`에서는 `-m`만 통과하고 `-a`는 실패하기 때문입니다. 또한 이렇게 재할당한 뒤 `semanage port -l`을 읽을 때도 주의해야 합니다. 해당 포트가 기존 유형과 새로 지정한 유형 **양쪽 모두에** 표시되므로, 모호함을 없애려면 반드시 `-l -C`로 확인해야 합니다.

삭제는 `-d` 옵션으로 수행하며, 사용자가 직접 추가한 항목에만 적용됩니다.

```bash
sudo semanage port -d -t ssh_port_t -p tcp 3306   # 직접 추가한 로컬 수정 사항을 제거
sudo semanage port -d -t ssh_port_t -p tcp 22
# ValueError: Port tcp/22 is defined in policy, cannot be deleted
sudo semanage port -d -t ssh_port_t -p tcp 2223
# ValueError: Port tcp/2223 is not defined
sudo semanage port -m -t ssh_port_t -p tcp 2224
# ValueError: Port tcp/2224 is not defined
```

마지막으로 한 가지 기억하세요. `semanage`는 항상 정책 저장소에 직접 기록합니다. 포트 레이블에는 메모리 전용 임시 설정이 없으므로 불리언과 달리 별도 옵션 없이도 재부팅 후 그대로 유지됩니다.

### 아무 이유 없어 보이는 "Permission denied"

지금까지의 내용을 직접 검증해 보기 위해 기존 SSH 서비스는 건드리지 않고 `2222`번 포트에서 수신하는 두 번째 `sshd` 서비스를 띄워 보겠습니다.

```bash
sudo tee /etc/systemd/system/sshd-demo.service <<'EOF'
[Service]
ExecStart=/usr/sbin/sshd -D -e -p 2222 -o PidFile=/run/sshd-demo.pid
EOF
sudo systemctl daemon-reload && sudo systemctl start sshd-demo.service
```

포트에 레이블을 지정하기 전에는 서비스가 즉시 실패합니다.

```text
Active: failed (Result: exit-code)
sshd[1412]: Bind to port 2222 on 0.0.0.0 failed: Permission denied.
sshd[1412]: Cannot bind any address.
systemd[1]: sshd-demo.service: Main process exited, code=exited, status=255/EXCEPTION
```

**서비스가 root 권한으로 실행되는데도 `Permission denied`가 발생합니다.** 1024보다 큰 포트이고 실행 바이너리와 설정 파일도 모두 정상적으로 읽을 수 있는데도 거부됩니다. 일반 유닉스 권한으로는 설명할 수 없고 방화벽 때문도 아닙니다. 방화벽은 외부에서 들어오는 패킷을 필터링할 뿐 로컬 프로세스가 포트를 예약(bind)하는 것까지 막지는 않기 때문입니다.

여기서 지나치기 쉬운 방법론적 함정이 하나 있습니다. 같은 서버를 **수동으로** 직접 실행하면 아무 오류 없이 바로 뜹니다.

```bash
sudo /usr/sbin/sshd -p 2222 -e -o PidFile=/run/sshd-demo.pid   # 오류 없음
ps -eZ | grep sshd
# system_u:system_r:sshd_t:s0-s0:c0.c1023                1101 ? sshd
# unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023  1285 ? sshd
```

수동으로 실행하면 현재 셸의 `unconfined_t` SELinux 컨텍스트를 그대로 물려받아 제한되지 않으므로 차단이 일어나지 않습니다. 오직 **systemd**만이 프로세스를 `sshd_t` 도메인으로 전환합니다. 따라서 수동 실행 테스트는 서비스의 정상 동작을 전혀 증명하지 못합니다. 반드시 `systemctl`을 통해 검증하세요.

이제 포트에 레이블을 지정하면 서비스가 정상적으로 시작됩니다.

```bash
sudo semanage port -a -t ssh_port_t -p tcp 2222
sudo systemctl restart sshd-demo.service
sudo ss -tlnp | grep 2222
# LISTEN 0 128 0.0.0.0:2222 0.0.0.0:* users:(("sshd",pid=1718,fd=7))
```

이제 포트가 **로컬에서** 정상적으로 열렸습니다. 하지만 다른 머신에서 접속을 시도하면 여전히 `bash: connect: No route to host` 오류로 실패합니다. 이번에는 `firewalld`가 패킷을 거부하고 있기 때문이며, `sudo firewall-cmd --add-port=2222/tcp`로 방화벽을 열어 주어야 합니다. 두 보안 계층은 서로 독립적이므로 따로 나누어 진단해야 합니다. SELinux는 프로세스가 포트를 **예약**(바인딩)하도록 허용하고, 방화벽은 네트워크 트래픽이 그 포트에 **도달**하도록 허용합니다.

### 거부 기록 읽기: AVC 로그

SELinux의 접근 거부는 `auditd`가 기록하며, `sudo ausearch -m AVC -ts recent` 명령으로 다시 조회할 수 있습니다.

```text
type=AVC msg=audit(1784736098.894:318): avc:  denied  { name_bind } for  pid=1412
  comm="sshd" src=2222 scontext=system_u:system_r:sshd_t:s0-s0:c0.c1023
  tcontext=system_u:object_r:unreserved_port_t:s0 tclass=tcp_socket permissive=0
```

원인을 판단하는 데는 다섯 개의 필드면 충분합니다.

| 필드 | 여기서의 값 | 의미 |
|---|---|---|
| `denied { … }` | `name_bind` | 거부된 작업: 포트 예약(바인딩) |
| `comm` / `src` | `sshd` / `2222` | 누가, 어떤 대상에 대해 시도했는지 |
| `scontext` | `sshd_t` | **원본(source)** 유형(프로세스의 도메인) |
| `tcontext` | `unreserved_port_t` | **대상(target)** 유형(현재 포트에 부여된 레이블) |
| `permissive` | `0` | 거부가 실제로 **차단**됨(`1`이면 "기록만 하고 통과시킴"을 의미) |

해결책을 알려 주는 핵심 필드는 `tcontext`입니다. `sshd_t`는 `ssh_port_t`를 기대하는데 포트에 `unreserved_port_t`가 붙어 있으므로 `semanage port -a`만 추가하면 해결됩니다.

`permissive` 필드의 동작도 쉽게 확인할 수 있습니다. `setenforce 0`을 실행한 뒤 같은 작업을 시도하면 작업은 성공하고 AVC 로그에는 `permissive=1`로 기록됩니다. 바로 이것이 진단 과정에서 허용(`permissive`) 모드가 유용한 이유이며, 동시에 "허용 모드에서는 된다"는 말이 해결책이 아니라 단순한 확인 테스트일 뿐인 이유입니다.

현장에서 자주 부딪히는 두 가지 주의 사항을 기억하세요.

- **이 환경에는 `sealert`가 설치되어 있지 않습니다.** `rpm -q setroubleshoot-server`를 실행하면 `package setroubleshoot-server is not installed`가 반환됩니다. 최소 설치 이미지에서는 이 도구에 의존하지 말고 원시 AVC 로그를 직접 읽을 줄 알아야 합니다. `sudo grep AVC /var/log/audit/audit.log`로도 같은 로그를 볼 수 있습니다.
- **스크립트** 내부나 `ssh machine 'command'` 형태로 실행할 때는 표준 입력이 파이프(pipe)가 되므로, `ausearch`가 감사 로그 파일 대신 표준 입력을 읽고 실제 거부 기록이 있는데도 `<no matches>`를 반환합니다. 이럴 때는 `--input-logs` 옵션을 반드시 추가하세요.

마지막으로 자동 추천 도구의 제안을 맹신하지 마세요. 바로 이 거부 로그에 대해 `ausearch -m AVC -ts recent | audit2why`를 실행하면 다음과 같은 결론을 내놓습니다.

```text
	Was caused by:
	The boolean nis_enabled was set incorrectly.
	Allow access by executing:
	# setsebool -P nis_enabled 1
```

이 명령을 실행하면 거부가 사라지기는 하지만, 그 대가로 `sshd`가 예약되지 않은 **모든** 포트를 열 수 있게 허용해 버립니다. 필요한 포트 단 하나에만 레이블을 지정하는 편이 보안상 훨씬 정밀합니다. `audit2why`는 가능한 경로 하나를 가리켜 줄 뿐, 가장 올바른 해법을 대신 선택해 주지는 않습니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 지금은 불리언이 정상인데 재부팅 후 원래대로 돌아감 | `-P` 없이 `setsebool` 실행. `semanage boolean -l`의 두 열을 비교 확인 |
| 방금 불리언을 바꿨는데 `semanage boolean -l -C`가 비어 있음 | 메모리에만 임시 적용되어 정책 저장소에 기록되지 않음 |
| root 권한으로 빈 포트에 서비스를 띄우는데 `Permission denied` 발생 | 포트 레이블 누락. AVC 로그의 `tcontext` 확인 |
| 수동 실행은 되는데 `systemctl`로 시작하면 실패 | 수동 실행 시 `unconfined_t` 유지. 오직 systemd만 도메인 전환 수행 |
| `Port tcp/N already defined, modifying instead` | 해당 포트가 이미 다른 유형에 속함. 명시적으로 `-m` 사용 권장 |
| `ValueError: Port tcp/N is defined in policy, cannot be deleted` | `-d`는 기본 정책 항목이 아니라 사용자가 추가한 항목만 삭제 가능 |
| `ValueError: Port tcp/N is not defined` | `-m`과 `-d`는 이미 정의된 포트에만 사용 가능. 신규 등록에는 `-a` 사용 |
| 서비스가 수신 대기 중(`ss -tlnp`)인데 외부에서 접속 불가 | SELinux 문제가 아니라 방화벽 문제. `firewall-cmd --list-ports` 확인 |
| 스크립트에서 `ausearch` 실행 시 `<no matches>` 반환 | `--input-logs` 옵션 추가 필요 |
| `sealert: command not found` | `setroubleshoot-server` 미설치. 원시 AVC 로그 직접 판독 |

모든 실습 변경 사항을 원복하고 초기 상태로 돌아왔음을 검증하려면 아래 명령을 실행하세요. 마지막 세 명령은 빈 목록 두 개와 `Enforcing`을 출력해야 합니다.

```bash
sudo systemctl stop sshd-demo.service
sudo rm -f /etc/systemd/system/sshd-demo.service && sudo systemctl daemon-reload
sudo semanage port -d -t ssh_port_t -p tcp 2222
sudo setsebool -P deny_ptrace off && sudo semanage boolean -D
sudo firewall-cmd --reload

sudo semanage port -l -C
sudo semanage boolean -l -C
getenforce
```
