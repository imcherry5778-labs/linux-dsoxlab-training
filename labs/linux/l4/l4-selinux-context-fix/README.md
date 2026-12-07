# 실습 — 파일 SELinux 컨텍스트 영구 수정

## 핵심 복습

[**SELinux 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) (영문)

모든 파일은 SELinux **타입**을 가집니다. 제한된(confined) 서비스는 자신의 정책에서 허용한 타입을 가진 파일에만 접근할 수 있습니다. 예를 들어 로깅 데몬은 `var_log_t`에 쓰고, 데이터베이스는 자체 전용 타입에 기록합니다. `chcon`으로 레이블을 직접 설정할 수는 있지만 재레이블링(relabel)이 실행되면 사라집니다. 영구적으로 유지하려면 `semanage fcontext -a -t <type> "<path-regex>"`로 규칙을 등록하고 `restorecon -Rv <path>`로 적용해야 합니다. 현재 적용된 타입은 `ls -Z`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 실제 챌린지와 의도적으로 다른 대상을 다룹니다. `rsyslog`가 직접 만든 디렉터리 `/opt/journaux-appli`에 애플리케이션 로그를 기록하도록 구성합니다. 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익혀 챌린지에 응용하는 것이 목표입니다.

여기에 실린 모든 출력 결과는 강제(`enforcing`) 모드로 동작하는 AlmaLinux 10에서 직접 실행해 얻은 것입니다.

### 첫 번째 확인: SELinux가 실제로 활성화되어 있는가?

SELinux가 정책을 실제로 강제 적용하고 있지 않다면 앞으로 다룰 어떤 현상도 재현되지 않습니다. 따라서 모든 진단에 앞서 가장 먼저 실행해야 할 명령어는 다음과 같습니다.

```bash
getenforce
```

```text
Enforcing
```

`sestatus`는 전체 상태를 한눈에 보여 주며, 무엇보다 구분할 줄 알아야 하는 핵심 두 줄을 함께 출력합니다.

```text
SELinux status:                 enabled
Loaded policy name:             targeted
Current mode:                   enforcing
Mode from config file:          enforcing
Policy MLS status:              enabled
```

`Current mode`는 **현재** 동작 중인 모드(`setenforce`로 변경하는 값)이고, `Mode from config file`은 `/etc/selinux/config`에서 읽어 들여 **다음 부팅 시** 적용될 모드입니다. 이 두 값은 서로 다를 수 있으며, 바로 이 차이 때문에 멀쩡히 "잘 작동하던" 서버가 재부팅 후 갑자기 멈추는 문제가 발생합니다.

> `setenforce 0`을 실행하면 허용(`permissive`) 모드로 전환됩니다. 이때 SELinux는 로그 기록을 계속하지만 더 이상 작업을 차단하지 않습니다. 이는 진단용 도구이므로 확인을 마치면 즉시 `1`로 되돌려야 합니다. 반면 접근 거부를 우회하려고 `/etc/selinux/config`의 `SELINUX=` 설정은 **절대** 건드리지 마세요. 문제를 해결하는 것이 아니라 시스템의 보안을 무력화하는 셈이며, RHEL 9 이후 버전에서는 `disabled`에서 `enforcing`으로 되돌릴 때 디스크 전체의 재레이블링이 필요합니다.

여기에 로드된 정책은 `targeted`입니다. 정책에 명시된 서비스만 제한(confined)되며, 나머지 프로세스는 `unconfined_t`로 실행됩니다.

### 레이블 읽기: 네 개의 필드, 결정을 내리는 것은 단 하나

SELinux 컨텍스트는 `user:role:type:level` 형식으로 표기합니다. 세 가지 서로 다른 대상에서 각각의 명령어로 확인할 수 있습니다.

```bash
ls -Zd /opt/journaux-appli      # 파일 또는 디렉터리
ps -eZ | grep rsyslogd          # 프로세스
id -Z                           # 현재 사용자의 셸
```

```text
unconfined_u:object_r:usr_t:s0 /opt/journaux-appli
system_u:system_r:syslogd_t:s0    25554 ?        00:00:00 rsyslogd
unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023
```

첫 번째 결과를 자세히 살펴보겠습니다. `unconfined_u`는 SELinux 사용자(파일을 소유한 Unix 사용자와는 무관합니다), `object_r`은 역할(파일에서는 항상 `object_r`), `usr_t`는 **타입**, `s0`은 MLS 레벨입니다.

**일상적인 관리 업무 대부분에서는 오직 타입만 중요합니다.** 정책이 대조하는 대상이 바로 이 타입이기 때문입니다. 여기서는 `syslogd_t` 프로세스가 `usr_t` 디렉터리에 접근하려는 상황입니다. 나머지 세 필드는 참고용으로 읽기만 하고 직접 수정하지 않습니다.

세 번째 출력도 주목할 만합니다. 현재 사용 중인 셸은 `unconfined_t`, 즉 제한되지 않은(unconfined) 상태입니다. 따라서 관리자가 직접 명령어를 입력할 때는 SELinux 거부를 만나지 않으며, 문제가 늘 내가 아니라 "서비스 쪽에서만" 생기는 것처럼 보이는 이유가 바로 여기에 있습니다.

### 거부 상황: 완벽한 Unix 권한에도 발생하는 "Permission denied"

시연 상황을 만들어 보겠습니다. 디렉터리를 하나 생성하고 `rsyslog`가 `local5` 퍼실리티의 메시지를 해당 디렉터리에 기록하도록 설정합니다.

```bash
sudo mkdir -p /opt/journaux-appli
printf 'local5.*  /opt/journaux-appli/atelier.log\n' | sudo tee /etc/rsyslog.d/99-atelier.conf
sudo systemctl restart rsyslog
logger -p local5.info "message de test"
```

디렉터리에는 아무 파일도 생성되지 않습니다. 그런데 Unix 권한은 완벽하고 `rsyslogd` 역시 root 권한으로 실행 중입니다.

```bash
ls -ld /opt/journaux-appli
```

```text
drwxr-xr-x. 2 root root 6 Jul 22 15:58 /opt/journaux-appli
```

한편 서비스 로그에는 권한 거부(permission denied) 오류가 기록됩니다.

```bash
sudo journalctl -u rsyslog --since -1min | grep -i "open error"
```

```text
rsyslogd[25441]: file '/opt/journaux-appli/atelier.log': open error: Permission denied
```

root 계정이고 `drwxr-xr-x` 권한을 가졌는데도 거부당하는, 대표적인 당혹스러운 메시지입니다. Unix 권한 문제가 아님을 확인했으니 이제 답은 감사(audit) 로그에서 찾습니다.

```bash
sudo ausearch -m avc --success no -ts recent
```

```text
type=AVC msg=audit(1784736057.748:15868): avc:  denied  { write } for  pid=26086
  comm=72733A6D61696E20513A526567 name="journaux-appli" dev="vda4" ino=8590658
  scontext=system_u:system_r:syslogd_t:s0
  tcontext=unconfined_u:object_r:usr_t:s0 tclass=dir permissive=0
```

네 가지 정보만 읽으면 결론을 내릴 수 있습니다. `denied { write }`는 차단된 작업, `scontext=...:syslogd_t`는 접근을 요청한 **프로세스**의 타입, `tcontext=...:usr_t`는 접근이 거부된 **대상**의 타입, `tclass=dir`은 그 대상의 종류입니다. `permissive=0`은 이 거부가 단순히 로그만 남긴 것이 아니라 실제로 **강제 차단**되었음을 뜻합니다. `comm=` 값이 16진수로 표시된 것은 버그가 아닙니다. `ausearch`는 특수 문자가 포함된 이름을 이렇게 인코딩하며, 여기서는 스레드 이름 `rs:main Q:Reg`를 나타냅니다.

`audit2why`를 사용하면 같은 로그를 해석해 보여 줍니다.

```bash
sudo ausearch -m avc --success no -ts recent | audit2why
```

```text
	Was caused by:
		Missing type enforcement (TE) allow rule.

		You can use audit2allow to generate a loadable module to allow this access.
```

이 제안은 세 가지 선택지 중 **가장 마지막** 수단으로 받아들이세요. 먼저 레이블을 수정하고, 그다음 SELinux 불리언(boolean)이 있는지 확인하며, 정말 최후의 수단일 때만 정책 모듈을 생성합니다.

> 이 머신에는 `sealert`가 설치되어 있지 않습니다. `rpm -q setroubleshoot-server`를 실행하면 `package setroubleshoot-server is not installed`라고 응답합니다. 이는 모든 최소 설치 환경에서 공통적이며 실제 시험 환경에서도 마찬가지입니다. 따라서 원본 AVC 로그를 직접 읽을 줄 아는 능력은 임시방편이 아니라 반드시 갖춰야 할 핵심 역량입니다. 참고로 해당 패키지가 설치된 환경에서는 `journalctl -t setroubleshoot`로 동일한 거부 내역을 풀어쓴 설명 형태로 볼 수 있습니다.

### 이 경로에는 어떤 타입을 부여해야 하는가?

접근 거부를 마주했을 때 진짜 질문은 "무슨 타입을 붙일까"가 아니라 "정책이 이 경로에 어떤 타입을 기대하는가"입니다. `matchpathcon`은 시스템을 전혀 변경하지 않고 이에 답해 줍니다.

```bash
matchpathcon /opt/journaux-appli /var/log/messages
```

```text
/opt/journaux-appli	system_u:object_r:usr_t:s0
/var/log/messages	system_u:object_r:var_log_t:s0
```

결론은 명확합니다. 방금 만든 디렉터리는 `/opt` 하위의 기본 타입인 `usr_t`를 상속받은 반면, 로그 파일은 `var_log_t`로 분류됩니다. 바로 이 불일치가 AVC 로그에 보고된 원인입니다.

두 번째 방법은 기존 선례를 참고해야 할 때 유용합니다. 컨텍스트 데이터베이스를 조회하는 것인데, 여기에는 6천 개 가까운 규칙이 들어 있으므로 `grep`으로 걸러내는 과정이 필수적입니다.

```bash
sudo semanage fcontext -l | grep -w var_log_t | head -2
```

```text
/nsr/logs(/.*)?                                    all files          system_u:object_r:var_log_t:s0
/opt/zimbra/log(/.*)?                              all files          system_u:object_r:var_log_t:s0
```

이 출력은 규칙의 형태도 함께 보여 줍니다. 경로에 대한 **정규 표현식**, 파일 클래스, 그리고 컨텍스트로 구성됩니다.

### `chcon`: 즉시 적용되지만 첫 번째 `restorecon`에서 초기화됨

`chcon`은 레이블을 inode에 직접 기록합니다. 따라서 효과가 즉시 나타납니다.

```bash
sudo chcon -t var_log_t /opt/journaux-appli
sudo systemctl restart rsyslog
logger -p local5.info "premier essai"
sudo ls -lZ /opt/journaux-appli/
```

```text
-rw-------. 1 root root system_u:object_r:var_log_t:s0 68 Jul 22 16:00 atelier.log
```

로그가 정상적으로 기록되었고, 새로 생성된 파일도 디렉터리의 타입을 상속받았습니다. 모든 문제가 해결된 것처럼 보입니다. 이제 결정적인 검증을 해 보겠습니다.

```bash
sudo restorecon -Rv /opt/journaux-appli
```

```text
Relabeled /opt/journaux-appli from unconfined_u:object_r:var_log_t:s0 to unconfined_u:object_r:usr_t:s0
Relabeled /opt/journaux-appli/atelier.log from system_u:object_r:var_log_t:s0 to system_u:object_r:usr_t:s0
```

방금 적용한 설정이 모두 원래대로 돌아갔습니다. 그리고 서비스는 다시 장애 상태에 빠집니다.

```text
rsyslogd[25902]: file '/opt/journaux-appli/atelier.log': open error: Permission denied
```

**이유는 한 문장으로 요약됩니다. `chcon`은 정책을 수정하지 않습니다.** 대상 객체에 레이블만 덧씌울 뿐, 이 경로가 그 타입을 가져야 한다는 사실은 어디에도 기록하지 않습니다. 따라서 시스템의 어떤 작업이 기준 정책을 참조하는 순간, 해당 레이블은 잘못된 것으로 판정되어 되돌려집니다. 게다가 그런 작업은 저절로 일어납니다. 패키지나 스크립트가 실행하는 `restorecon`, 부팅 시의 `/.autorelabel`, 백업 복원 등이 대표적입니다. 서비스가 몇 주 동안 잘 버티다가 아무도 손을 대지 않았는데 재부팅 한 번에 무너지는 이유가 바로 이것입니다. 그러니 `chcon`은 방금 해 본 것처럼 가설을 빠르게 확인하는 진단 용도로만 사용하세요.

### `semanage fcontext` + `restorecon`: 영구적으로 유지되는 수정 방법

영구적인 수정은 두 단계로 이루어지며, 두 단계 모두 필수입니다. `semanage fcontext -a`가 **규칙을 기록하고**, `restorecon`이 이미 존재하는 파일에 **이를 적용합니다**.

```bash
sudo semanage fcontext -a -t var_log_t "/opt/journaux-appli(/.*)?"
```

아무 메시지도 출력되지 않지만 기준 정책은 이미 바뀌었습니다. 파일 하나 건드리지 않은 상태에서도 `matchpathcon`으로 이를 확인할 수 있습니다.

```text
/opt/journaux-appli/atelier.log	system_u:object_r:var_log_t:s0
```

경로의 형태에 주목하세요. `"/opt/journaux-appli(/.*)?"`는 정규 표현식이며, 셸이 이를 해석하지 못하도록 따옴표로 감싸야 합니다. 끝부분의 `(/.*)?`는 "이 디렉터리와 그 아래에 있는 모든 하위 항목"을 의미합니다. 이 부분이 빠지면 규칙이 디렉터리 자체에만 적용됩니다.

이제 규칙을 적용합니다.

```bash
sudo restorecon -Rv /opt/journaux-appli
```

```text
Relabeled /opt/journaux-appli from unconfined_u:object_r:usr_t:s0 to unconfined_u:object_r:var_log_t:s0
```

서비스가 다시 로그를 기록합니다. 그리고 이번에는 앞서 `chcon` 설정을 무너뜨렸던 테스트를 실행해도 아무것도 바뀌지 않습니다.

```bash
sudo restorecon -Rv /opt/journaux-appli   # 출력 없음: 수정할 항목 없음
sudo ls -ldZ /opt/journaux-appli
```

```text
drwxr-xr-x. 2 root root unconfined_u:object_r:var_log_t:s0 25 Jul 22 16:00 /opt/journaux-appli
```

규칙이 단순히 디스크의 inode에만 남은 것이 아니라 실제 정책에 등록되었음을 증명하는 두 가지 확인 방법이 있습니다. `-C` 옵션은 사용자가 직접 추가한 **로컬** 규칙만 추려서 출력합니다.

```bash
sudo semanage fcontext -l -C
```

```text
SELinux fcontext                                   type               Context

/opt/journaux-appli(/.*)?                          all files          system_u:object_r:var_log_t:s0
```

이 규칙은 직접 수동 편집해서는 안 되는 전용 파일에 저장됩니다.

```text
# /etc/selinux/targeted/contexts/files/file_contexts.local
# This file is auto-generated by libsemanage
# Do not edit directly.

/opt/journaux-appli(/.*)?    system_u:object_r:var_log_t:s0
```

바로 이것이 결정적인 차이입니다. `chcon`은 inode에 기록하지만, `semanage fcontext`는 이 파일에 기록합니다. 전체 재레이블링이 실행되어도 이 파일을 다시 읽어 들이므로 수정 사항이 그대로 유지됩니다.

### 깔끔하게 원복하기

로컬 규칙은 `-d` 옵션으로 삭제하며, 이때 규칙을 추가할 때 사용했던 표현식을 **정확히** 똑같이 입력해야 합니다. 규칙을 삭제하는 것만으로는 레이블이 바뀌지 않으므로 `restorecon`을 다시 실행해 원래의 기본 타입으로 되돌려야 합니다.

```bash
sudo semanage fcontext -d "/opt/journaux-appli(/.*)?"
sudo restorecon -Rv /opt/journaux-appli
```

```text
Relabeled /opt/journaux-appli from unconfined_u:object_r:var_log_t:s0 to unconfined_u:object_r:usr_t:s0
```

마무리로 두 가지를 점검합니다. 로컬 규칙 목록이 비어 있어야 하고, SELinux는 여전히 강제(`enforcing`) 모드여야 합니다.

```bash
sudo semanage fcontext -l -C   # 출력 없음
getenforce                     # Enforcing
```

**익혀 두어야 할 대응 습관.** `ls -l` 권한이 올바른데도 서비스가 파일 접근을 거부할 때는 다음 순서로 대응하세요.

1. `getenforce`: SELinux가 원인인지 확인합니다.
2. `ausearch -m avc --success no -ts recent`: `scontext`, `tcontext`, 차단된 작업, `permissive=` 값을 읽습니다.
3. `matchpathcon <path>`: 정책이 기대하는 타입을 확인합니다.
4. 현재 파일 타입만 잘못되었고 정책 규칙은 올바른 경우: `restorecon -Rv`를 실행합니다.
5. 정책 자체가 해당 경로를 알지 못하는 경우:
   `semanage fcontext -a -t <type> "<path>(/.*)?"`를 등록한 뒤 `restorecon -Rv`를 실행합니다.
6. `chcon`은 가설을 검증할 때만 사용하고, 절대 영구 해결책으로 쓰지 마세요.
