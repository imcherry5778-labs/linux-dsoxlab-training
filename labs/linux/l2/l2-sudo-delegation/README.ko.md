# 실습 — sudoers 드롭인으로 제한된 sudo 권한 위임

## 핵심 복습

[**sudo 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/sudo/) (영문)

sudo 정책은 `/etc/sudoers.d/` 아래에 드롭인(drop-in) 파일(권한 `0440`)로 작성합니다. 규칙은 `누가 어디서=(어떤 권한으로) 어떤 명령` 형식으로 읽으며, `%group`은 그룹을 지정하고 `NOPASSWD:`는 비밀번호 입력을 생략합니다. 허용할 명령을 명시적으로 나열하는 것이 최소 권한 원칙의 핵심입니다. 구문 오류 하나로 전체 sudo가 마비될 수 있으므로 **항상** `visudo -cf <file>`로 검증하세요. 실제 적용된 정책은 `sudo -l -U <user>`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 `/etc/sudoers.d/30-sauvegarde` 드롭인 파일을 사용해 `sauvegarde` 그룹과 사용자 `nadia`에게 백업 관련 명령 권한을 위임합니다. 실제 챌린지에서는 다른 그룹, 다른 계정, 다른 파일, 다른 명령을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설정 절차와 검증 방법을 익히는 것입니다.

아래의 모든 출력 결과는 `sudo 1.9.17p2`가 설치된 AlmaLinux 10.2에서 얻은 것입니다. 실제 출력되는 호스트 이름은 각 실습 머신의 이름으로 표시됩니다.

> 첫 번째 변경을 시작하기 전에 **두 번째 SSH 세션**을 하나 더 열어 그대로 유지해 두세요. 잘못된 sudoers 구성은 이미 인증되어 있는 셸에서 복구해야 하며, 방금 `sudo` 권한을 잃어버린 터미널에서는 복구할 수 없습니다.

### 시연 환경 구성

```bash
sudo groupadd sauvegarde
sudo useradd -m -G sauvegarde nadia
id nadia
sudo -l -U nadia
```

```text
uid=1002(nadia) gid=1003(nadia) groups=1003(nadia),1002(sauvegarde)
User nadia is not allowed to run sudo on atelier.
```

특정 그룹에 속해 있더라도 해당 그룹을 지정하는 규칙이 없으면 아무 권한도 주어지지 않습니다. 기존 설정을 덮어쓰지 않도록 현재 어떤 파일이 있는지도 함께 확인합니다.

```bash
sudo ls -l /etc/sudoers.d/ ; sudo grep -n includedir /etc/sudoers
```

```text
-r--r-----. 1 root root 188 Jul 22 13:30 90-cloud-init-users
120:#includedir /etc/sudoers.d
```

`90-cloud-init-users` 파일에는 VM 관리자 계정의 sudo 정책이 들어 있으므로 절대 건드리지 말고 항상 **직접 만든 별도의 파일**에 작성하세요. 참고로 AlmaLinux 10은 `@includedir` 대신 과거 형식인 `#includedir`을 여전히 사용하고 있으며, 두 형식 모두 정상 동작합니다.

### 규칙 작성, 검증, 그리고 실제 적용 여부 확인하기

규칙은 `누가 호스트=(대상) 명령` 형태로 한 줄에 작성하며, 명령은 반드시 **절대 경로**로 지정합니다. 먼저 `/etc/sudoers.d/`가 아닌 다른 위치에 파일을 작성하고, 배치하기 전에 구문부터 검증하세요.

```bash
cat -n /tmp/30-sauvegarde.bad
sudo visudo -c -f /tmp/30-sauvegarde.bad ; echo "rc=$?"
```

```text
     1	# Delegation sauvegarde
     2	Cmnd_Alias TAILLES = /usr/bin/du
     3	%sauvegarde ALL=(root) NOPASSWD /usr/bin/du

/tmp/30-sauvegarde.bad:3:44: syntax error
%sauvegarde ALL=(root) NOPASSWD /usr/bin/du
                                           ^
rc=1
```

오류 메시지는 **파일**, **줄**, **열**과 커서 위치를 정확히 알려 줍니다. 여기서는 `NOPASSWD:` 뒤의 콜론이 빠졌습니다. `rc`가 1인 상태의 파일은 절대 `/etc/sudoers.d/`에 넣어서는 안 됩니다.

오류를 고쳤다면 제자리에서 편집하고 저장 시 자동 검증을 수행하는 `visudo -f`로 설치합니다.

```bash
sudo visudo -f /etc/sudoers.d/30-sauvegarde
sudo ls -l /etc/sudoers.d/30-sauvegarde
sudo visudo -c ; echo "rc=$?"
```

```text
-rw-r-----. 1 root root 77 Jul 22 14:57 /etc/sudoers.d/30-sauvegarde

/etc/sudoers.d/30-sauvegarde: bad permissions, should be mode 0440
/etc/sudoers: parsed OK
/etc/sudoers.d/90-cloud-init-users: parsed OK
rc=1
```

직관에 어긋나는 첫 번째 함정입니다. `visudo -f`는 파일 권한을 `0440`이 아니라 `0640`으로 생성합니다. sudo 자체는 이 파일로도 규칙을 적용하지만, `visudo -c`는 검증을 거부합니다. 문제가 된 파일은 `parsed OK`를 받지 **못하고** 종료 코드가 1이 됩니다. `chmod 0440`을 실행하면 세 파일 모두 정상으로 돌아옵니다.

```bash
sudo chmod 0440 /etc/sudoers.d/30-sauvegarde
sudo visudo -c ; echo "rc=$?"
```

```text
/etc/sudoers: parsed OK
/etc/sudoers.d/30-sauvegarde: parsed OK
/etc/sudoers.d/90-cloud-init-users: parsed OK
rc=0
```

더 교묘한 두 번째 함정은 드롭인 파일이 **아무 경고 없이 무시될 수 있다**는 점입니다. 똑같은 파일의 이름을 `30-sauvegarde.conf`로 바꾸면 다음과 같이 동작합니다.

```bash
sudo visudo -c ; echo "rc=$?" ; sudo -l -U nadia
```

```text
/etc/sudoers: parsed OK
/etc/sudoers.d/90-cloud-init-users: parsed OK
rc=0
User nadia is not allowed to run sudo on atelier.
```

`visudo -c`는 종료 코드 0을 반환하면서도 해당 파일을 아예 언급하지 않습니다. 파일 이름에 마침표(`.`)가 포함되거나 `~`로 끝나면 아무런 경고도 없이 건너뛰기 때문입니다. 마침표가 없도록 이름을 바꾸면 목록에 다시 나타나며 규칙이 적용됩니다. 권한이 `0666`으로 남아 있는 파일도 마찬가지로 무시되며, 다만 경고 메시지(`sudo: /etc/sudoers.d/30-sauvegarde is world writable`)가 출력된다는 점만 다릅니다.

따라서 파일을 배치한 뒤에는 절대로 추측하지 말고 반드시 `sudo -l -U <user>`를 실행해 sudo가 실제로 어떻게 해석했는지 확인하는 습관을 들이세요.

### NOPASSWD와 일치하는 규칙이 없을 때의 거부 메시지

`NOPASSWD:` 태그가 없으면 규칙은 호출한 사용자의 비밀번호를 요구합니다.

```text title="/etc/sudoers.d/30-sauvegarde"
Cmnd_Alias TAILLES = /usr/bin/du -sh /var/log
%sauvegarde ALL=(root) TAILLES
```

```bash
sudo -u nadia sudo -n du -sh /var/log
```

```text
sudo: a password is required
```

`sudo -n`(*non interactive*, 비대화형)은 비밀번호를 묻는 대신 즉시 거부하므로, 비밀번호가 요구되는지 확인하는 용도로 활용합니다. 이제 `%sauvegarde ALL=(root) NOPASSWD: TAILLES`처럼 태그를 추가해 보겠습니다.

```bash
sudo -l -U nadia | tail -2 ; sudo -u nadia sudo -n du -sh /var/log
```

```text
    (root) NOPASSWD: /usr/bin/du -sh /var/log
5.7M	/var/log
```

별칭(alias)이 **풀어서 해석**되었으므로 sudo는 별칭 이름이 아닌 실제 명령어를 표시합니다. 위임 범위도 정확히 제한되어 있어 인자가 조금만 달라져도 더 이상 일치하지 않습니다. `sudo -u nadia sudo -n du -sh /var/log/dnf`는 `sudo: a password is required`를 반환하며, 전혀 관련 없는 경로인 `du -sh /etc`도 똑같은 응답을 보입니다.

**이 메시지는 오해를 부르기 쉽습니다.** 명시적인 거부 메시지가 나올 것으로 기대하기 쉽지만, `NOPASSWD:`는 **실제로 일치하는** 명령에만 적용되므로 sudo는 우선 비밀번호를 요구합니다. 두 번째 시도에서 사용자가 인증을 마치고 나면 비로소 진짜 판정이 내려집니다.

```text
Sorry, user nadia is not allowed to execute '/bin/du -sh /etc' as root on atelier.lab.
```

`sudo: a password is required` 메시지는 권한 유무에 대해 **아무것도** 알려 주지 않는다는 점을 기억하세요. 권한을 정확히 확인하는 방법은 오직 `sudo -l -U`뿐입니다. 아울러 규칙에는 `/usr/bin/du`라고 적었는데 출력에는 `/bin/du`가 표시된 점도 참고하세요. 이 배포판에서는 `/bin`이 `usr/bin`을 가리키는 심볼릭 링크이며, sudo는 해석된 실제 경로를 기준으로 동작합니다.

### 마지막으로 일치하는 규칙의 우선 적용

"첫 번째 일치" 방식을 따르는 방화벽의 직관과 달리, sudo는 **마지막으로** 일치하는 규칙을 적용합니다. 순서만 다른 두 파일을 비교해 보겠습니다.

```text title="순서 A: 거부 후 허용"
%sauvegarde ALL=(root) NOPASSWD: !/usr/bin/find
%sauvegarde ALL=(root) NOPASSWD: /usr/bin/du, /usr/bin/find
```

`sudo -u nadia sudo -n find /var/log -maxdepth 0`을 실행하면 `/var/log`가 정상 출력됩니다. 뒤따르는 허용 규칙이 앞선 거부 규칙을 **무효화**했기 때문입니다. 다른 내용은 손대지 않고 두 줄의 순서만 바꿔 보겠습니다.

```text title="순서 B: 허용 후 거부"
%sauvegarde ALL=(root) NOPASSWD: /usr/bin/du, /usr/bin/find
%sauvegarde ALL=(root) NOPASSWD: !/usr/bin/find
```

```text
Sorry, user nadia is not allowed to execute '/bin/find /var/log -maxdepth 0' as root on atelier.lab.
```

같은 정책 문장을 적었는데도 정반대의 결과가 나옵니다. 이 규칙은 사전순(lexical order)으로 읽히는 `/etc/sudoers.d/` 안의 **파일 간에도** 동일하게 적용됩니다. 파일 이름 앞에 숫자 접두사(`30-`, `90-`)를 붙여 순서를 제어하는 관례가 바로 이 때문입니다.

### 바이너리 권한 위임이 실제로 부여하는 범위

겉보기에는 제한적으로 보이는 규칙이라도 사실상 root 권한 전체를 넘겨줄 수 있습니다. 인자 제한 없이 `find`만 단독으로 위임한 경우를 살펴보겠습니다.

```text
%sauvegarde ALL=(root) NOPASSWD: /usr/bin/du, /usr/bin/find
```

```bash
sudo -u nadia sudo -n find /var/log -maxdepth 0 -exec id \;
```

```text
uid=0(root) gid=0(root) groups=0(root) context=unconfined_u:unconfined_r:...
```

`find`는 다른 프로그램을 실행하는 기능을 갖추고 있으므로, 검색 명령 하나를 위임하는 것만으로 **root 권한 전체**를 위임하는 셈이 됩니다. `vim`, `less`, `awk`, `tar`도 동일한 위험을 안고 있습니다. 허용할 인자를 명시적으로 고정하면 이 구멍을 다시 막을 수 있습니다. 규칙을 `/usr/bin/find /var/log -name *.log`로 제한하면 의도한 검색은 정상 동작하지만 `-exec id \;`는 규칙과 일치하지 않아 `sudo: a password is required`로 차단됩니다.

편집기 위임 사례는 실무에서 가장 자주 발생하는 문제이므로 별도로 확인해 보겠습니다. `/usr/bin/vi`를 위임하면 편집기가 root 권한으로 실행되며, 내부의 `:!` 셸 탈출 기능 역시 root 권한으로 동작합니다.

```bash
sudo -u nadia sudo -n vi -es -c ':!id > /tmp/preuve-vi.txt' -c ':q!' /etc/motd
cat /tmp/preuve-vi.txt
```

```text
uid=0(root) gid=0(root) groups=0(root) [...]
```

`sudoedit`은 이 구조를 반대로 뒤집습니다. 최종적으로 대상 파일을 교체하는 단계만 특권으로 처리하고, 편집기 자체는 **호출한 사용자 본인**의 권한으로 실행합니다. 규칙을 `%sauvegarde ALL=(root) NOPASSWD: sudoedit /etc/motd`로 설정하고, `id` 출력을 파일에 기록하기만 하는 가짜 편집기를 실행해 보겠습니다.

```bash
sudo -u nadia env SUDO_EDITOR=/tmp/faux-editeur.sh sudoedit -n /etc/motd
cat /tmp/preuve-editeur.txt
```

```text
uid=1002(nadia) gid=1003(nadia) groups=1003(nadia),1002(sauvegarde) [...]
```

비슷해 보이는 두 규칙이지만 실제 권한 수준은 정반대입니다. 누군가에게 특정 파일의 편집 권한을 허용할 때는 절대로 `sudo <editor>`를 쓰지 말고 항상 `sudoedit`을 사용하세요.

### Defaults: 비밀번호 재입력 생략 시간과 감사 로그

sudo는 한 번 인증하면 몇 분 동안 비밀번호를 다시 묻지 않습니다. 인증된 세션의 **타임스탬프**(timestamp)를 유지하기 때문입니다. `NOPASSWD:`가 **없는** 규칙으로 같은 셸에서 두 번 연속 호출한 결과입니다.

```text
uid=0(root)                            <- 1st call, password entered
--- 2nd call, no password ---
uid=0(root)
```

이 유지 시간은 `Defaults` 지시문으로 조정하며, 특정 사용자 한 명에게만 적용할 수도 있습니다.

```text title="/etc/sudoers.d/30-sauvegarde"
Defaults:nadia timestamp_timeout=0
Defaults:nadia logfile=/var/log/sudo-sauvegarde.log
%sauvegarde ALL=(root) /usr/bin/id
```

```bash
sudo -l -U nadia | head -3
```

```text
Matching Defaults entries for nadia on atelier:
    !visiblepw, always_set_home, [...] secure_path=/sbin\:/bin\:/usr/sbin\:/usr/bin,
    timestamp_timeout=0, logfile=/var/log/sudo-sauvegarde.log
```

`timestamp_timeout=0`으로 설정하면 두 번째 호출에서도 즉시 비밀번호를 다시 요구합니다(`sudo: a password is required`). 또한 `logfile`은 허용된 실행과 거부된 시도를 모두 전용 로그 파일에 별도로 기록합니다.

```bash
sudo cat /var/log/sudo-sauvegarde.log
```

```text
Jul 22 15:00:22 : nadia : PWD=/home/ansible ; USER=root ; COMMAND=/usr/bin/id
Jul 22 15:00:22 : nadia : a password is required ; PWD=/home/ansible ; USER=root
    ; COMMAND=/usr/bin/id
```

이 `Defaults` 설정이 없으면 모든 기록이 시스템 저널로 전송되며, 거기서도 동일하게 판정 내역을 확인할 수 있습니다. 예를 들어 `sudo journalctl -t sudo --no-pager | tail -2`를 실행하면 `nadia : command not allowed ; ... ; COMMAND=/bin/du -sh /etc` 같은 기록이 표시됩니다.

마지막으로 알아 두어야 할 `Defaults` 옵션은 터미널 없이 sudo 실행을 금지하는 `requiretty`입니다. 위 출력의 `Matching Defaults` 목록에 이 옵션이 포함되어 있지 **않기** 때문에, 이 강의의 모든 명령어가 tty 없이 `ssh <host> 'command'` 형태로 정상 실행될 수 있었습니다.

### 문제 해결 (트러블슈팅) 및 초기화

| 증상 | 추정 원인 |
|---|---|
| 파일이 존재하는데도 `X is not allowed to run sudo` 발생 | 파일 이름에 `.`이 포함되었거나 `~`로 끝나 아무 경고 없이 건너뜀 |
| `bad permissions, should be mode 0440`, `visudo -c` 종료 코드 `rc=1` | 드롭인 파일 권한 문제: `visudo -f`가 `0640`으로 남기므로 `chmod 0440`으로 수정 필요 |
| `is world writable` 발생 | 드롭인 파일 권한이 `0666`: sudo가 해당 파일을 완전히 무시함 |
| `NOPASSWD:` 규칙이 있는데도 `sudo: a password is required` 발생 | 입력한 명령이 규칙과 일치하지 않음(추가 인자, 다른 경로 등) |
| `Sorry, user ... is not allowed to execute ...` 발생 | 규칙이 해당 명령을 포함하지 않음: `sudo -l -U <user>` 결과와 대조 필요 |
| `!` 거부 규칙이 적용되지 않음 | 거부 규칙 **뒤에** 일치하는 허용 규칙이 존재함(마지막 규칙 우선) |
| 줄과 열 번호가 표시된 `syntax error` 발생 | 커서가 가리키는 문자를 다시 확인(대부분 `NOPASSWD:`의 `:` 누락) |
| 규칙이 올바른 것 같은데 변화가 없음 | 절대 경로가 아니거나 실제 바이너리 경로와 다름: `command -v <binary>`로 확인 필요 |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo rm -f /etc/sudoers.d/30-sauvegarde /var/log/sudo-sauvegarde.log
sudo userdel -r nadia
sudo groupdel sauvegarde
sudo visudo -c
sudo -l
```

마지막 두 명령은 선택 사항이 아닙니다. sudoers 구성이 다시 정상 상태인지, 그리고 **현재 계정의** 관리자 권한이 온전히 유지되고 있는지 최종적으로 증명하는 필수 확인 절차입니다.
