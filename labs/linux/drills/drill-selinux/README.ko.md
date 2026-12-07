# 드릴 — SELinux

**4개 과제, 100점, 20분. 힌트 없음.** RHCSA 전용입니다
(Debian → `drill-apparmor`). 컨텍스트는 **재레이블링 이후** 검증합니다.

## 핵심 복습

[**SELinux: 이해, 트러블슈팅 및 비활성화**](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) (영문)

기존의 임의 접근 제어(DAC, `rwx` 권한) 위에 SELinux는 **강제** 접근 제어(MAC)를 덧붙입니다.
모든 프로세스와 모든 리소스에 레이블이 부여되며, 정책이 이 레이블들을 대조하여 접근을 허용하거나
거부합니다. 실무에서 다루는 핵심 대상은 네 가지입니다. **모드**(`enforcing`, `permissive`,
`disabled`), **파일 컨텍스트**, **불리언(boolean)**, 그리고 **포트 유형**입니다. 이 네 가지
대상에는 각각 **런타임** 설정과 **정책 내** 설정이 존재하며, 이번 드릴은 바로 이 구분을 정확히
이해하고 있는지 평가합니다.

## 개념 및 실습 강의

아래 예제에서는 파일 공유용 시연 디렉터리인 `/opt/partage-demo`를 대상으로 유형
`samba_share_t`, 불리언 `samba_export_all_ro`, 포트 `2222/tcp`를 사용해 실습합니다.
실전 과제에서는 다른 경로, 다른 유형, 다른 불리언, 다른 포트를 요구합니다. 명령어 한 줄을
그대로 베끼는 것이 아니라 원리와 절차를 익히는 것이 목표입니다.

여기에 실린 모든 출력 결과는 강제(`enforcing`) 모드의 AlmaLinux 10 환경에서
`policycoreutils-python-utils` 패키지를 설치한 상태로 확인한 것입니다. 이 패키지는 최소
설치 환경에는 포함되어 있지 않은 `semanage` 명령어를 제공합니다.

### 꼭 기억해야 할 한 가지: 런타임과 정책의 차이

SELinux에는 두 개의 저장 영역이 있습니다. 첫 번째는 **실행 중인 커널** 영역입니다. 즉시
반영되지만 재부팅하면 사라집니다. 두 번째는 디스크에 있는 **로컬 정책 저장소**입니다. 명시적인
명령으로 기록해야 하며, 부팅 시 다시 적용됩니다.

| 대상 | 런타임 설정 (재부팅 시 초기화) | 정책 내 설정 (영구적) |
|---|---|---|
| 모드 | `setenforce 1` / `setenforce 0` | `/etc/selinux/config`의 `SELINUX=` 항목 |
| 파일 컨텍스트 | `chcon -t <type> <path>` | `semanage fcontext -a` 실행 후 `restorecon` |
| 불리언 | `setsebool <name> on` | `setsebool -P <name> on` |
| 포트 유형 | *(해당 없음: 런타임 설정 없음)* | `semanage port -a -t <type> -p tcp <port>` |

왼쪽 열의 방법을 쓰면 당장은 시스템이 정상 동작하는 것처럼 보이지만 나중에는 반드시 무너집니다.
시험에서 가장 흔히 빠지는 함정입니다.

### 모드 확인과 두 저장 영역을 한눈에 보기

`getenforce`는 현재 모드를 한 단어로 출력합니다.

```bash
getenforce
```

```text
Enforcing
```

`sestatus`는 **두 가지** 값을 모두 보여 주므로 훨씬 유용합니다.

```bash
sestatus
```

```text
SELinux status:                 enabled
SELinuxfs mount:                /sys/fs/selinux
SELinux root directory:         /etc/selinux
Loaded policy name:             targeted
Current mode:                   enforcing
Mode from config file:          enforcing
Policy MLS status:              enabled
Policy deny_unknown status:     allowed
Memory protection checking:     actual (secure)
Max kernel policy version:      33
```

`Current mode`는 커널의 현재 상태이고, `Mode from config file`은 디스크에 저장된 설정입니다.
런타임에서 모드를 전환해 보면 둘의 차이가 분명하게 드러납니다.

```bash
sudo setenforce 0
sestatus | grep -E "Current mode|Mode from config file"
```

```text
Current mode:                   permissive
Mode from config file:          enforcing
```

```bash
grep "^SELINUX=" /etc/selinux/config
```

```text
SELINUX=enforcing
```

`setenforce`는 설정 파일을 **전혀 건드리지 않았습니다**. 실행 전후에 파일의 `md5sum`을
비교해 보면 값이 완전히 같습니다. 이제 다시 강제(`enforcing`) 모드로 되돌립니다.

```bash
sudo setenforce 1
getenforce
```

```text
Enforcing
```

실제 머신에서 확인한 유용한 세부 사항 두 가지입니다.

- `setenforce`는 숫자 대신 단어도 허용합니다. `setenforce Permissive`와
  `setenforce Enforcing`은 각각 `0`과 `1`과 동일하게 동작합니다.
- 권한 없이 실행하면 `setenforce: security_setenforce() failed: Permission denied`라는
  오류가 명확하게 출력됩니다. 반면 `getenforce`는 `sudo` 없이도 조회할 수 있습니다.

설정을 영구적으로 유지하려면 `/etc/selinux/config`의 `SELINUX=` 줄을 편집해야 합니다.
연계 가이드에서도 강조하듯 **`=` 앞뒤에 공백이 없어야 합니다**. 공백이 들어가면 해당 줄은
무시됩니다.

> **RHEL 9 / AlmaLinux 9 이상에서는 절대로 `SELINUX=disabled`를 설정하지 마세요.**
> 이 버전부터는 해당 설정 파일에서 이 값을 더 이상 정식으로 지원하지 않습니다. 커널이
> SELinux를 켠 상태로 부팅한 뒤 뒤늦게 비활성화로 전환하게 됩니다. SELinux를 완전히 끄려면
> 커널 명령줄(`grubby --update-kernel ALL --args selinux=0`)을 통해야 하며,
> **`disabled`에서 `enforcing`으로 되돌아가려면 전체 재레이블링이 필요합니다**
> (`touch /.autorelabel` 후 재부팅). SELinux가 꺼진 동안 생성된 파일에는 레이블이 전혀 없기
> 때문입니다. 시간이 오래 걸리므로 "일단 테스트 삼아" SELinux를 비활성화하는 일은 피해야
> 합니다.

### 컨텍스트 확인하기

컨텍스트는 `user:role:type:level`(사용자:역할:유형:레벨) 형식의 4개 필드로 이루어진
레이블입니다. 실무에서 가장 중요한 필드는 세 번째인 **유형**(`type`)입니다.

```bash
sudo mkdir -p /opt/partage-demo
echo "notes de service" | sudo tee /opt/partage-demo/memo.txt
ls -Zd /opt/partage-demo
ls -Z /opt/partage-demo/memo.txt
```

```text
unconfined_u:object_r:usr_t:s0 /opt/partage-demo
unconfined_u:object_r:usr_t:s0 /opt/partage-demo/memo.txt
```

`-Z` 옵션은 어디서나 쓸 수 있습니다. 프로세스는 `ps -eZ`로, 현재 세션은 `id -Z`로
확인합니다.

```bash
ps -eZ | grep sshd
```

```text
system_u:system_r:sshd_t:s0-s0:c0.c1023 1082 ?   00:00:00 sshd
system_u:system_r:sshd_session_t:s0-s0:c0.c1023 11315 ? 00:00:00 sshd-session
```

> **새로 만든 디렉터리는 중립 유형이 아니라 상위 디렉터리의 유형을 상속받습니다.**
> 연계 가이드에서는 새로 만든 디렉터리에 `default_t`가 부여된다고 안내하지만, 이는 해당 경로를
> 다루는 정책 규칙이 **하나도 없을** 때만 해당합니다. 여기서는 `/opt`가 정책에 `usr_t`로
> 선언되어 있으므로, 그 아래에 생성되는 모든 항목도 `usr_t`로 시작합니다. 추측하지 않고
> 정확히 확인하려면 정책이 특정 경로에 대해 **기대하는** 유형을 알려 주는 `matchpathcon`을
> 사용하세요.
>
> ```bash
> matchpathcon /opt/partage-demo
> matchpathcon /data/html
> ```
>
> ```text
> /opt/partage-demo	system_u:object_r:usr_t:s0
> /data/html	system_u:object_r:default_t:s0
> ```
>
> `/data`는 이 머신에 존재하지 않고 어떤 정책 규칙에도 포함되어 있지 않으므로 `/opt`가 아니라
> `/data` 쪽이 `default_t`를 반환합니다.

### `chcon`: 당장은 동작하지만 유지되지 않는 명령

`chcon`은 레이블을 아이노드(inode)에 직접 기록합니다. 결과는 즉시 반영됩니다.

```bash
sudo chcon -t samba_share_t /opt/partage-demo/memo.txt
ls -Z /opt/partage-demo/memo.txt
```

```text
unconfined_u:object_r:samba_share_t:s0 /opt/partage-demo/memo.txt
```

서비스가 파일에 정상 접근하고 모든 것이 잘 돌아가는 것처럼 보입니다. 그런데 누군가
재레이블링을 실행하면 어떻게 될까요?

```bash
sudo restorecon -v /opt/partage-demo/memo.txt
ls -Z /opt/partage-demo/memo.txt
```

```text
Relabeled /opt/partage-demo/memo.txt from unconfined_u:object_r:samba_share_t:s0 to unconfined_u:object_r:usr_t:s0
unconfined_u:object_r:usr_t:s0 /opt/partage-demo/memo.txt
```

적용해 둔 설정이 그대로 지워졌습니다. `restorecon`은 사용자가 지정한 값을 "복원"하는 명령이
아니라 **정책이** 규정한 값으로 되돌리는 명령입니다. 정책은 앞서 실행한 `chcon`을 전혀 알지
못합니다. `chcon`은 몇 분짜리 임시 테스트 용도로만 사용하세요.

### `semanage fcontext` + `restorecon`: 영구적으로 유지되는 설정

두 명령을 사용하며 순서가 중요합니다. 먼저 규칙을 **선언**하고, 그다음 디스크에 **적용**합니다.

```bash
sudo semanage fcontext -a -t samba_share_t "/opt/partage-demo(/.*)?"
sudo semanage fcontext -l -C
```

```text
SELinux fcontext                                   type               Context

/opt/partage-demo(/.*)?                            all files          system_u:object_r:samba_share_t:s0
```

`-C` 옵션은 직접 추가한 **로컬** 규칙만 추려서 보여 줍니다. 이 옵션 없이 `semanage fcontext -l`을
실행하면 기본 정책의 모든 규칙이 출력되는데, 이 머신 기준으로는 5927줄이나 됩니다
(`semanage fcontext -l | wc -l`).

주의할 점이 있습니다. 규칙을 선언하는 것만으로는 디스크의 파일이 바뀌지 않습니다.
`semanage` 직후에 확인해 보면 파일은 여전히 예전 유형을 갖고 있습니다.

```bash
ls -Z /opt/partage-demo/memo.txt
```

```text
unconfined_u:object_r:usr_t:s0 /opt/partage-demo/memo.txt
```

실제로 규칙을 적용하는 명령이 바로 `restorecon`입니다. `-R`은 하위 경로까지 재귀적으로
적용하고, `-v`는 변경 내역을 출력합니다.

```bash
sudo restorecon -Rv /opt/partage-demo
```

```text
Relabeled /opt/partage-demo from unconfined_u:object_r:usr_t:s0 to unconfined_u:object_r:samba_share_t:s0
Relabeled /opt/partage-demo/memo.txt from unconfined_u:object_r:usr_t:s0 to unconfined_u:object_r:samba_share_t:s0
```

이제 `chcon`에서는 통과하지 못했던 검증을 해 봅니다. 재레이블링을 한 번 더 실행해도 **아무것도
변하지 않습니다**. 더 이상 수정할 항목이 없으므로 `restorecon -Rv`는 한 줄도 출력하지
않습니다.

```bash
sudo restorecon -Rv /opt/partage-demo
ls -Z /opt/partage-demo/memo.txt
```

```text
unconfined_u:object_r:samba_share_t:s0 /opt/partage-demo/memo.txt
```

경로 표현식도 살펴보겠습니다. `"/opt/partage-demo(/.*)?"`는 **정규 표현식**이므로 셸이
임의로 해석하지 않도록 따옴표로 감싸야 합니다. 이는 "이 디렉터리 자체와 그 안의 모든 하위
항목(존재할 경우)"을 뜻합니다. `(/.*)?`를 빠뜨리면 디렉터리 자체만 적용되고 그 안의 파일들은
예전 유형을 그대로 유지합니다.

등록한 규칙은 로컬 저장소에 기록되며, 내용을 직접 확인할 수 있습니다.

```bash
sudo cat /var/lib/selinux/targeted/active/file_contexts.local
```

```text
# This file is auto-generated by libsemanage
# Do not edit directly.

/opt/partage-demo(/.*)?    system_u:object_r:samba_share_t:s0
```

> **가이드에서는 이 파일의 위치를 `/etc/selinux/` 아래로 안내합니다.** AlmaLinux 10에서
> 확인해 보면 `semanage`는 활성 정책 저장소인 `/var/lib/selinux/targeted/active/`
> (`file_contexts.local`, `booleans.local` — 권한 `0600`)와
> `/etc/selinux/targeted/contexts/files/file_contexts.local`(권한 `0644`) 두 곳에 같은
> 내용과 타임스탬프로 기록합니다. 이 파일들은 직접 편집하지 않지만, 위치를 알아 두면 영구적으로
> 저장된 설정을 한눈에 확인할 수 있습니다.

참고로 규칙에는 `system_u`가 선언되어 있지만 `restorecon` 이후에도 파일에는 `unconfined_u`가
그대로 남아 있습니다. 기본적으로 `restorecon`은 **유형**만 수정하기 때문입니다. `-F` 옵션을
쓰면 사용자 필드를 포함한 전체 컨텍스트를 강제로 맞춥니다.

```bash
sudo restorecon -FRv /opt/partage-demo
```

```text
Relabeled /opt/partage-demo from unconfined_u:object_r:samba_share_t:s0 to system_u:object_r:samba_share_t:s0
Relabeled /opt/partage-demo/memo.txt from unconfined_u:object_r:samba_share_t:s0 to system_u:object_r:samba_share_t:s0
```

실제로 다루게 될 규칙에서는 유형만 중요하므로, `unconfined_u`가 표시되더라도 놀라지 마세요.

### 예고 없이 컨텍스트를 깨뜨리는 함정: `mv`

규칙을 등록해 두면 해당 디렉터리 안에서 새로 **생성**하거나 그 안으로 **복사**한 파일은
알아서 올바른 유형을 부여받습니다. 반면 **이동**한 파일은 원래 유형을 그대로 들고 옵니다.

```bash
echo "source"  > /tmp/source.txt
echo "source2" > /tmp/source2.txt
echo "nouveau" | sudo tee /opt/partage-demo/nouveau.txt
sudo cp /tmp/source.txt  /opt/partage-demo/copie.txt
sudo mv /tmp/source2.txt /opt/partage-demo/deplace.txt
ls -Z /opt/partage-demo/
```

```text
unconfined_u:object_r:samba_share_t:s0 copie.txt
   unconfined_u:object_r:user_tmp_t:s0 deplace.txt
    system_u:object_r:samba_share_t:s0 memo.txt
unconfined_u:object_r:samba_share_t:s0 nouveau.txt
```

`copie.txt`와 `nouveau.txt`는 정상적이지만, `deplace.txt`는 `/tmp`의 `user_tmp_t`를
그대로 가져왔습니다. `mv`는 파일을 새로 만들지 않고 경로 이름만 바꾸므로 컨텍스트도 따라오기
때문입니다. 따라서 파일을 이동한 뒤에는 항상 다음 습관을 들이세요.

```bash
sudo restorecon -Rv /opt/partage-demo
```

```text
Relabeled /opt/partage-demo/deplace.txt from unconfined_u:object_r:user_tmp_t:s0 to unconfined_u:object_r:samba_share_t:s0
```

### SELinux 불리언(boolean)

불리언은 정책에서 미리 제공하는 스위치입니다. 별도의 정책 모듈을 작성하지 않고도 규칙 묶음을
켜거나 끌 수 있습니다. 이 AlmaLinux 10 시스템에는 314개의 불리언이 있습니다
(`getsebool -a | wc -l`).

```bash
getsebool samba_export_all_ro
```

```text
samba_export_all_ro --> off
```

옵션 없이 `setsebool`을 실행하면 **실행 중인 커널에만** 적용됩니다.

```bash
sudo setsebool samba_export_all_rw on
sudo semanage boolean -l | grep "^samba_export_all_rw"
```

```text
samba_export_all_rw            (on   ,  off)  Allow samba to export all rw
```

이 `(current, default)`(현재 상태, 기본값) 쌍은 이번 랩 전체에서 가장 유용한 진단 도구입니다.
**첫 번째 값은 커널의 현재 상태이고, 두 번째 값은 정책의 기본 상태입니다.** `(on, off)`는
"지금은 켜져 있지만 다음 재부팅 시 꺼진다"는 뜻입니다. 첫 번째 값만 보여 주는 `getsebool`로는
이 함정을 발견할 수 없습니다.

`-P` 옵션을 주면 값이 정책에 영구적으로 기록됩니다.

```bash
sudo setsebool -P samba_export_all_ro on
sudo semanage boolean -l | grep "^samba_export_all_ro"
```

```text
samba_export_all_ro            (on   ,   on)  Allow samba to export all ro
```

`(on, on)`이 되었습니다. 두 저장 영역의 값이 일치하므로 재부팅 후에도 설정이 유지됩니다.
영구적으로 변경된 항목만 빠르게 확인하는 방법은 다음과 같습니다.

```bash
sudo semanage boolean -l -C
```

```text
SELinux boolean                State  Default Description

samba_export_all_ro            (on   ,   on)  Allow samba to export all ro
```

`-P` 없이 전환한 불리언은 여기에 나타나지 않습니다. 즉, 이 목록은 영구 설정된 항목만 정확히
보여 줍니다. 이 값은 `/var/lib/selinux/targeted/active/booleans.local`에 저장됩니다.

```text
# This file is auto-generated by libsemanage
# Do not edit directly.

samba_export_all_ro=1
```

`setsebool -P`는 정책 저장소를 다시 컴파일하기 때문에 일반 `setsebool`보다 느립니다.
자연스러운 현상이므로 완료될 때까지 기다리세요.

### 포트

서비스는 자신의 도메인에 허용된 유형의 포트에만 바인딩할 수 있습니다. SELinux에 알리지 않고
서비스 포트를 바꾸면 시작 단계에서 실패합니다. 먼저 정책에 등록된 포트부터 확인합니다.

```bash
sudo semanage port -l | grep -E "^ssh_port_t"
```

```text
ssh_port_t                     tcp      22
```

원하는 포트를 해당 유형에 추가합니다.

```bash
sudo semanage port -a -t ssh_port_t -p tcp 2222
sudo semanage port -l | grep -E "^ssh_port_t"
```

```text
ssh_port_t                     tcp      2222, 22
```

로컬에서 추가한 목록을 조회하면 정책에 제대로 반영되었는지 확인할 수 있습니다.

```bash
sudo semanage port -l -C
```

```text
SELinux Port Type              Proto    Port Number

ssh_port_t                     tcp      2222
```

포트에는 "런타임 전용" 설정이 **없습니다**. `semanage port`가 유일한 수단이며 구조적으로
항상 영구적입니다. 앞선 표의 네 가지 대상 중 저장 영역을 헷갈릴 여지가 없는 유일한 항목입니다.

특정 포트를 이미 어떤 유형이 사용 중인지 찾으려면 포트 번호 전체가 일치하는 줄을 검색합니다.

```bash
sudo semanage port -l | grep -w 3306
```

```text
mysqld_port_t                  tcp      1186, 3306, 63132-63164
```

> **AlmaLinux 10에서는 이미 할당된 포트에 `semanage port -a`를 실행해도 실패하지 않습니다.**
> 연계 가이드에서는 `ValueError ... already defined` 오류가 발생하므로 `-m` 옵션으로 다시
> 실행해야 한다고 설명하지만, 실제 머신에서는 다음과 같이 응답합니다.
>
> ```bash
> sudo semanage port -a -t ssh_port_t -p tcp 3306
> ```
>
> ```text
> Port tcp/3306 already defined, modifying instead
> ```
>
> 종료 코드도 `0`입니다. `semanage`가 스스로 수정 모드로 전환하기 때문입니다
> (`policycoreutils-python-utils-3.10-1.el10`, `libsemanage-3.10-1.el10`). 그 결과
> 해당 포트는 기본 정책 항목과 직접 추가한 항목, 이렇게 **두 가지** 유형 아래에 모두 표시됩니다.
>
> ```text
> mysqld_port_t                  tcp      1186, 3306, 63132-63164
> ssh_port_t                     tcp      3306, 2222, 22
> ```
>
> 그래도 `-m`을 사용하세요. 의도가 명확하고 `-a`를 거부하는 구버전에서도 문제없이 동작하며,
> 시험 채점 기준에서도 이 방식을 기대합니다.

로컬에 추가한 포트를 제거할 때는 유형을 지정하지 않고 `-d` 옵션을 사용합니다.

```bash
sudo semanage port -d -p tcp 3306
sudo semanage port -l -C
```

```text
SELinux Port Type              Proto    Port Number

ssh_port_t                     tcp      2222
```

로컬에 추가한 항목만 제거되었습니다. `mysqld_port_t`의 기본 포트들은 기본 정책에 포함된
항목이므로 임의로 삭제되지 않고 그대로 유지됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 재부팅 후 모드가 `permissive`로 되돌아감 | `setenforce 1`만 실행하고 `/etc/selinux/config`의 `SELINUX=` 항목을 수정하지 않음 |
| `SELINUX=` 설정이 무시되는 것처럼 보임 | `/etc/selinux/config`의 `=` 앞뒤에 공백이 포함됨 |
| `restorecon` 이후 파일 컨텍스트가 예전 값으로 돌아감 | `chcon`으로 설정했음. `semanage fcontext` 규칙 등록 필요 |
| `semanage fcontext -a`를 실행했는데 파일이 바뀌지 않음 | 규칙을 적용하는 `restorecon -Rv` 실행 누락 |
| 디렉터리는 정상인데 내부 파일은 바뀌지 않음 | 경로 표현식에서 `(/.*)?` 누락 |
| `mv`로 옮긴 파일의 유형이 잘못됨 | `mv`는 기존 컨텍스트를 유지하므로 `restorecon` 재실행 필요 |
| 켜 둔 불리언이 재부팅 후 꺼짐 | `-P` 없이 `setsebool` 실행 (`semanage boolean -l`에서 `(on, off)` 표시) |
| 비표준 포트에서 서비스가 시작되지 않음 | 해당 도메인이 요구하는 유형에 포트가 선언되지 않음 |
| `semanage: command not found` | `policycoreutils-python-utils` 패키지 미설치 |

이유 없이 접근이 거부될 때는 허용(`permissive`) 모드에서도 거부 이벤트가 로그에 기록됩니다.

```bash
sudo ausearch -m avc --success no
sudo ausearch -m avc --success no | audit2why
```

`audit2why`는 거부 사유를 알기 쉽게 풀어 주며, 단순한 불리언 전환만으로 해결되는 경우를 자주
짚어 줍니다. `audit2allow`로 정책 모듈을 생성하는 방법은 레이블 수정과 불리언 전환을 모두
시도한 뒤에 쓰는 **최후의** 수단입니다. 무작정 모듈을 만들어 적용하면 격리된 도메인이 시스템
유형에 쓰기 권한을 갖게 될 위험이 있고, 대개는 `restorecon` 한 번으로 해결될 잘못된 레이블링
문제를 덮어 버리게 됩니다.

### 실습 환경 원복

```bash
sudo semanage port -d -p tcp 2222
sudo setsebool -P samba_export_all_ro off
sudo semanage fcontext -d "/opt/partage-demo(/.*)?"
sudo restorecon -Rv /opt/partage-demo
sudo rm -rf /opt/partage-demo
sudo setenforce 1
```

여기에서도 순서가 중요합니다. `semanage fcontext -d`로 규칙을 삭제해도 `restorecon`을
다시 실행하기 전까지는 파일에 기존 레이블이 남아 있습니다. 설정할 때와 똑같은 원리가 반대
방향으로 작동합니다.

```text
Relabeled /opt/partage-demo from system_u:object_r:samba_share_t:s0 to system_u:object_r:usr_t:s0
Relabeled /opt/partage-demo/memo.txt from system_u:object_r:samba_share_t:s0 to system_u:object_r:usr_t:s0
```

모든 설정이 완전히 초기화되었는지 확인하세요. 로컬 사용자 지정 목록 세 곳이 모두 비어 있고,
강제(`enforcing`) 모드가 활성화되어 있어야 합니다.

```bash
sudo semanage fcontext -l -C
sudo semanage boolean -l -C
sudo semanage port -l -C
getenforce
```

> **`setsebool -P <name> off`는 사용자 지정 설정을 삭제하는 것이 아니라 새 설정을 기록합니다.**
> `off`로 되돌린 뒤에도 `semanage boolean -l -C`에는 해당 불리언이 `(off, off)` 상태로
> 계속 남아 있습니다. 또한 `semanage port`나 `semanage fcontext`와 달리 `semanage boolean`에는
> **`-d` 옵션이 없습니다**. 직접 실행해 보면
> `error: one of the arguments -m/--modify -l/--list -E/--extract -D/--deleteall is required`
> 메시지가 출력됩니다. 항목을 완전히 지우려면 `semanage boolean -D`를 써야 하는데, 이
> 명령은 직접 변경한 항목뿐 아니라 시스템의 **모든** 불리언 사용자 지정 설정을 삭제합니다.
> 실습용 머신에서만 사용하세요.
