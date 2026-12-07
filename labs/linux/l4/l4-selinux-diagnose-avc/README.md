# 실습 — SELinux 거부(AVC) 진단 및 컨텍스트 복구

## 핵심 복습

[**SELinux 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) (영문)

제한된(confined) 서비스가 접근을 거부당하면 SELinux는 감사 로그(audit log)에 **AVC** 기록을 남깁니다. `ausearch -m avc`로 해당 기록을 추출하고, `audit2why`로 원인을 해석하며, `sealert`가 설치된 환경에서는 이를 알기 쉬운 설명으로 번역해 볼 수 있습니다. AVC에는 작업을 시도한 도메인(`scontext`), 접근 대상 객체(`tcontext`), 해당 객체의 클래스(`tclass`), 그리고 거부된 작업이 명시되어 있으며, 이 네 가지 필드만으로 수정 방향을 파악할 수 있습니다. `ls -Z`는 파일의 레이블을, `getenforce`는 현재 모드를 보여 줍니다. 절대 `setenforce 0`으로 우회하지 마세요.

## 개념 및 실습 강의

아래 예제에서는 실제 챌린지와 의도적으로 다른 대상을 다룹니다. 먼저 시작을 거부하는 `chronyd`를 진단한 뒤, 거부 로그가 기록되었는데도 **성공하는** SSH 연결 사례를 살펴봅니다. 목표는 명령어 한 줄을 그대로 베끼는 것이 아니라 AVC 로그를 정확히 읽는 법을 익히는 것입니다.

이 강의에서는 레이블 수정이나 SELinux 불리언(boolean) 설정 자체는 깊이 다루지 않습니다. 그 내용은 각각 `l4-selinux-context-fix`와 `l4-selinux-boolean-port` 실습의 주제입니다. 여기서는 AVC 로그를 보고 무엇을 고쳐야 하는지 판단하는 시점까지만 다룹니다. 모든 문제 해결의 성패가 바로 그 단계에서 결정되기 때문입니다. 여기에 실린 모든 출력은 강제(`enforcing`) 모드의 AlmaLinux 10.2에서 직접 기록한 것입니다.

### 거부 기록이 남는 곳과 남지 않는 곳

첫 번째 질문은 언제나 같습니다. SELinux가 실제로 정책을 강제 적용하고 있는가?

```bash
getenforce
```

```text
Enforcing
```

`Permissive` 상태에서는 앞으로 살펴볼 모든 내용이 여전히 로그에 기록되지만 실제로는 아무것도 차단되지 않습니다. 따라서 그 상태에서 발생하는 장애는 다른 곳에 원인이 있습니다. 원인을 가려내기 위해 모드를 일시 전환할 때는 `setenforce 0` / `setenforce 1`을 사용하며, 다음 부팅 시에만 반영되는 `/etc/selinux/config`는 **절대** 건드리지 마세요.

접근 거부 이벤트는 커널에서 `auditd`로 전달되어 **`/var/log/audit/audit.log`에** 기록됩니다. 연계 가이드에서는 `dmesg | grep -i denied`라는 간편한 확인 방법도 소개합니다. 실제로 어떻게 나오는지 확인해 보겠습니다.

```bash
sudo dmesg | grep -ic denied
sudo grep -c "avc:  denied" /var/log/audit/audit.log
```

```text
0
71
```

**`dmesg`에는 0건이지만 감사 로그에는 71건이 기록되어 있습니다.** `auditd`가 실행 중이면 감사 메시지를 직접 수집하므로 해당 메시지가 커널 버퍼에 남지 않습니다. 따라서 `dmesg`에 아무것도 나오지 않는다고 해서 "거부 기록이 없다"고 단정 짓지 마세요.

### 증상: 권한에는 아무 이상이 없는 평범한 장애

장애 상황을 직접 만들어 보겠습니다. 관리자가 `chronyd` 설정 파일을 홈 디렉터리로 복사해 수정한 뒤, `mv`로 원래 위치에 되돌려 놓습니다.

```bash
cp /etc/chrony.conf ~/chrony.conf
printf '# ajustement atelier\n' >> ~/chrony.conf
sudo mv ~/chrony.conf /etc/chrony.conf
sudo systemctl restart chronyd
```

```text
Job for chronyd.service failed because the control process exited with error code.
```

서비스 로그에는 자신이 아는 선에서 오류를 남깁니다.

```bash
sudo journalctl -u chronyd --since -3min | tail -3
```

```text
chronyd[26618]: Fatal error : Could not open /etc/chrony.conf : Permission denied
systemd[1]: chronyd.service: Main process exited, code=exited, status=1/FAILURE
[...]
```

"Permission denied"가 발생했지만 Unix 권한 측면에서는 흠잡을 데가 없습니다. 모든 사용자가 읽을 수 있는 파일이며, `chronyd` 역시 root 권한으로 시작됩니다.

```bash
ls -lZ /etc/chrony.conf
```

```text
-rw-r--r--. 1 root root unconfined_u:object_r:user_home_t:s0 1406 Jul 22 16:09 /etc/chrony.conf
```

권한 문자열 끝의 `.`은 SELinux 컨텍스트가 부여되어 있음을 뜻하며, `ls -Z`가 그 컨텍스트인 `user_home_t`를 보여 줍니다. 대상 디렉터리의 레이블을 새로 상속받는 복사와 달리, `mv`는 **원본 파일의 레이블을 그대로 유지**했습니다. 이것이 운영 환경에서 SELinux 거부가 발생하는 가장 흔한 원인입니다. 다만 이 단계에서는 아직 추정일 뿐이며, 확실한 증거는 AVC 로그에 있습니다.

### 로그에서 AVC 추출하기와 터미널 함정

기본적으로 사용하는 명령어는 다음과 같습니다.

```bash
sudo ausearch -m avc -ts recent
```

```text
<no matches>
```

잘못된 결과입니다. 로그에는 분명 71건의 거부가 들어 있습니다. `ausearch`는 **터미널이 연결되어 있지 않을 때** 이렇게 동작합니다. `ssh machine 'command'` 형태로 원격 실행하거나 스크립트, 자동화 도구에서 실행할 때가 정확히 이 경우에 해당합니다. 해결 방법은 두 가지입니다.

```bash
sudo ausearch -m avc -ts recent --input-logs   # 로그 파일을 직접 읽음
ssh -tt machine 'sudo ausearch -m avc -ts recent'   # 터미널 할당을 강제함
```

반드시 기억하세요. 스크립트 안에서 `<no matches>`가 출력되었다고 해서 거부 로그가 없다는 뜻은 전혀 아닙니다. 이후에는 세 가지 필터 옵션을 항상 활용하게 됩니다. `-ts`는 조회 시간 범위를 지정합니다(`recent`는 최근 10분, 그 밖에 `today`나 `16:00` 같은 시각 지정 가능). `-c <name>`은 프로그램의 짧은 이름인 `comm=` 기준으로 필터링하고, `-i`는 날짜와 숫자 값을 읽기 쉽게 해석해 출력합니다. 서비스 이름으로 필터링하면 해당 거부 기록이 모습을 드러냅니다.

```bash
sudo ausearch -m avc -ts recent -c chronyd --input-logs
```

```text
type=AVC msg=audit(1784736582.173:16519): avc:  denied  { read } for  pid=26708
  comm="chronyd" name="chrony.conf" dev="vda4" ino=17207620
  scontext=system_u:system_r:chronyd_t:s0
  tcontext=unconfined_u:object_r:user_home_t:s0 tclass=file permissive=0
```

### AVC 필드별 해부

이것이 이번 실습의 핵심 역량입니다. 방금 확인한 로그 한 줄을 다시 뜯어보겠습니다.

| 필드 | 현재 값 | 의미 |
| --- | --- | --- |
| `denied { read }` | `read` | 거부된 **작업** |
| `scontext` | `system_u:system_r:chronyd_t:s0` | **행위 주체**: 프로세스의 도메인 |
| `tcontext` | `unconfined_u:object_r:user_home_t:s0` | **접근 대상**: 대상 객체의 레이블 |
| `tclass` | `file` | **객체의 종류**: 파일, 디렉터리, 소켓 등 |
| `permissive` | `0` | 거부가 실제로 **강제 차단**됨 |
| `comm=` | `chronyd` | 요청한 프로그램의 짧은 이름 |
| `name=` | `chrony.conf` | 경로를 제외한 대상 이름 |

`scontext`와 `tcontext`에서는 **세 번째 필드만 중요합니다.** 한쪽은 `chronyd_t`, 다른 한쪽은 `user_home_t`입니다. 이를 한 문장으로 이어 읽으면 의미가 그대로 드러납니다. *`chronyd_t` 프로세스가 `user_home_t` 레이블이 붙은 `file`을 `read`하려 했으나, 정책이 이를 허용하지 않았습니다.*

두 가지 필드에는 추가 설명이 필요합니다. `name=`은 말단 파일 이름만 알려 주며, **전체 경로**는 특정 시스템 콜에 대해서만 `path=` 필드로 나타납니다. 같은 머신에서 기록된 다른 거부 로그가 이를 보여 줍니다.

```text
avc:  denied  { open } for  pid=27058 comm="sshd-session"
  path="/home/sonde/.ssh/authorized_keys" [...] tclass=file permissive=1
```

`path=`가 없을 때도 `ino=` 필드만으로 해당 파일을 역추적할 수 있습니다. 여기서 `sudo find / -xdev -inum <inode>`를 실행하면 0.1초도 걸리지 않아 파일을 찾아냅니다. 또한 `comm=` 값이 가끔 16진수로 출력되기도 하는데, 이는 버그가 아니라 공백이나 특수 문자가 포함된 이름에 `ausearch`가 적용하는 인코딩이며 `ausearch -i` 옵션을 쓰면 읽기 쉽게 변환됩니다.

### 작업과 `tclass`로 해결 방법 찾기

반드시 기억해야 할 핵심은 다음과 같습니다. 어떤 타입을 설정해야 하는지 아직 알지 못하더라도, **작업 + `tclass` 조합만으로 어떤 유형의 해결책을 찾아야 하는지 알 수 있습니다.**

| 작업 및 클래스 | 원인 영역 | 수정 방법 |
| --- | --- | --- |
| `file` 또는 `dir`에 대한 `{ read }`, `{ write }`, `{ open }`, `{ getattr }` | 파일이나 디렉터리의 **레이블** | `restorecon`, 정책이 경로를 알지 못하면 `semanage fcontext` |
| `tcp_socket` 또는 `udp_socket`에 대한 `{ name_bind }` | 서비스가 자신의 타입에 허용되지 않은 **포트**를 사용하려 함 | `semanage port` |
| `{ name_connect }`, `{ connectto }` | **외부 연결** 또는 소켓 대상 연결 | 대부분 **불리언(boolean)** |

이번 AVC는 첫 번째 행에 해당합니다. `tclass=file`에 대한 `{ read }`이므로 포트나 불리언이 아니라 레이블 문제입니다. 각각의 구체적인 수정 절차는 `l4-selinux-context-fix`와 `l4-selinux-boolean-port` 실습에서 자세히 다룹니다. 여기서 중요한 것은 AVC의 단어 두 개만 보고 올바른 행을 **선택**할 줄 아는 능력입니다. 진단에 따라 레이블을 복구하면 서비스가 다시 정상 실행됩니다.

```bash
sudo restorecon -v /etc/chrony.conf
sudo systemctl restart chronyd && systemctl is-active chronyd
```

```text
Relabeled /etc/chrony.conf from unconfined_u:object_r:user_home_t:s0 to unconfined_u:object_r:etc_t:s0
active
```

### 오탐 주의: AVC가 항상 차단을 뜻하지는 않음

가장 많은 시간을 허비하게 만드는 추론 오류를 같은 머신에서 직접 확인해 보겠습니다. 한 사용자 계정의 키 파일에 의도적으로 잘못된 레이블을 지정한 뒤, 그 키로 접속해 봅니다.

```bash
sudo chcon -t var_log_t /home/sonde/.ssh/authorized_keys
ssh -i /tmp/cle-sonde sonde@localhost 'echo CONNEXION-OK'
```

```text
CONNEXION-OK
```

거부 로그가 분명히 기록되었는데도 **접속은 성공합니다**.

```text
avc:  denied  { read } for  pid=27058 comm="sshd-session" name="authorized_keys"
  scontext=system_u:system_r:sshd_session_t:s0-s0:c0.c1023
  tcontext=unconfined_u:object_r:var_log_t:s0 tclass=file permissive=1
```

모든 것을 가르는 필드는 **`permissive=1`** 항목입니다. `sshd_session_t` 도메인은 정책 자체에서 허용(`permissive`) 도메인으로 선언된 유형 중 하나입니다.

```bash
sudo semanage permissive -l
```

```text
Builtin Permissive Types

dhcpc_hook_t
systemd_hibernate_resume_t
sshd_session_t
sshd_auth_t
[...]
```

이러한 도메인에 대해 SELinux는 **차단하지 않고 로그만 기록합니다**. 해당 시스템 콜 기록을 확인해 봐도 `chronyd`의 경우 `success=no exit=-13`이었던 반면 여기서는 `success=yes exit=0`으로 나타납니다. `ausearch`의 한 옵션이 바로 이 차이를 활용합니다.

```bash
sudo ausearch -m avc -ts today --input-logs | grep -c "type=AVC"
sudo ausearch -m avc -ts today --input-logs | grep "type=AVC" | grep -c "permissive=1"
sudo ausearch -m avc -ts today --success no --input-logs | grep -c "type=AVC"
```

```text
71
24
47
```

기록된 71건의 거부 중 24건이 `permissive=1`이며, `--success no`를 붙이면 정확히 71에서 24를 뺀 47건만 추려집니다. **`ausearch -m avc --success no`를 습관으로 들이세요.** 이 옵션을 빠뜨리면 실제 장애 원인은 엉뚱한 곳에 있는데 아무것도 막지 않았던 AVC를 "고치느라" 한 시간을 허비하게 됩니다.

### `audit2why`, `audit2allow`, 그리고 `-M`이 마지막 수단인 이유

`audit2why`는 표준 입력으로 AVC를 받아 원인을 해석해 줍니다.

```bash
sudo ausearch -m avc --success no -ts recent -c chronyd --input-logs | audit2why
```

```text
	Was caused by:
		Missing type enforcement (TE) allow rule.

		You can use audit2allow to generate a loadable module to allow this access.
```

여기서는 활성화할 수 있는 기존 규칙이 없습니다. 정책에 이 접근을 허용하는 정의 자체가 없기 때문입니다. 만약 **불리언**(boolean)과 관련된 문제라면 `audit2why`가 해당 불리언 이름을 알려 주므로 그 단서를 따라가면 됩니다. 다만 앞서 확인한 한계도 기억해야 합니다. `audit2why`는 작업이 실제로 성공했는지 알려 주지 않고 **`permissive=1`인 AVC에 대해서도 똑같은 판정**을 내립니다.

`audit2allow`는 여기서 한 걸음 더 나아가 누락된 허용 규칙을 직접 작성해 보여 줍니다.

```bash
sudo ausearch -m avc --success no -ts recent -c chronyd --input-logs | audit2allow
```

```text
#============= chronyd_t ==============
allow chronyd_t user_home_t:file read;
```

무엇보다 이 규칙의 의미를 정확히 읽어야 합니다. 이 규칙은 `chronyd`에 *특정 파일 하나*를 읽도록 허용하는 것이 아니라, 머신 전체에서 **`user_home_t` 타입을 가진 모든 파일**, 즉 모든 사용자의 홈 디렉터리 전체를 읽을 수 있도록 허용합니다. SELinux 규칙은 경로가 아니라 타입을 대상으로 하기 때문입니다. 여기에 `-M` 옵션을 추가하면 `audit2allow`는 설치 가능한 정책 모듈까지 생성합니다.

```bash
cd /tmp && sudo ausearch -m avc --success no -ts recent -c chronyd \
  --input-logs | audit2allow -M atelier-chrony
```

```text
******************** IMPORTANT ***********************
To make this policy package active, execute:

semodule -i atelier-chrony.pp
```

> 이 안내는 함정입니다. `restorecon` 한 번이면 1초 만에 해결할 수 있는 레이블 오류를 우회하려고 `semodule -i`를 실행하면 정책에 영구적인 예외가 새겨지며, 장애가 잊힌 뒤에도 보안 구멍이 그대로 남게 됩니다. 연계 가이드에서는 `audit2allow -M`을 레이블 수정과 불리언 조정 다음의 **세 번째이자 마지막** 선택지로 분류하며, 설치하기 전에 반드시 `audit2allow -w`로 규칙 내용을 확인하도록 요구합니다.

자주 언급되는 `sealert`에 대해 마지막으로 짚고 넘어가겠습니다. 이 도구는 `setroubleshoot-server` 패키지에서 제공되며, 모든 최소 설치 환경과 시험 환경이 그렇듯 이 머신에도 설치되어 있지 않습니다.

```bash
rpm -q setroubleshoot-server
```

```text
package setroubleshoot-server is not installed
```

따라서 원본 AVC 로그를 직접 읽을 줄 아는 능력은 차선책이 아니라 반드시 갖추어야 할 기본 역량입니다.

**익혀 두어야 할 대응 습관:** Unix 권한으로 설명되지 않는 "Permission denied" 오류로 서비스가 실패할 때는 다음 순서로 진단하세요.

1. `getenforce`: SELinux가 실제로 정책을 강제 적용하고 있는지 확인합니다.
2. `sudo ausearch -m avc --success no -ts recent`(터미널이 없는 환경에서는 `--input-logs` 추가): 실제로 차단된 거부 기록만 추출합니다.
3. 결론을 내리기 전에 먼저 `permissive=` 값을 확인합니다. `1`은 차단되지 않고 로그만 기록되었다는 뜻입니다.
4. 차단된 작업과 `tclass`를 읽습니다. 이 두 항목이 어떤 유형의 해결책이 필요한지 알려 줍니다.
5. `scontext`와 `tcontext`에서 요청 주체의 타입과 접근 대상의 타입을 확인합니다.
6. 근본 원인을 먼저 수정하고, 정책 모듈 생성은 정말 최후의 수단으로만 고려하세요.
