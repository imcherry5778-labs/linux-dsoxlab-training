# 실습 — 지정된 UID·셸·그룹으로 로컬 계정 생성

## 핵심 복습

[**사용자 및 그룹 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/users-groups/) (영문)

`useradd -u <uid> -m -d <home> -s <shell> -g <primary> -G <supplementary> <name>` 명령으로 모든 속성을 지정한 계정을 생성할 수 있습니다. 사용자는 **단 하나의 기본 그룹**(`-g`)과 개수 제한 없는 **보조 그룹**(`-G`)을 가집니다. 계정을 만든 뒤 그룹을 추가할 때는 `usermod -aG <group> <user>`를 사용합니다. 이때 `-a` 옵션이 필수이며, 빼먹으면 기존의 모든 보조 그룹이 덮어쓰기로 사라집니다. 결과는 `id`와 `getent passwd`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 `bureau`, `archives`, `impression` 그룹에 속하는 `lucien`과 `hector` 계정을 생성합니다. 실제 챌린지에서는 다른 계정 이름, 다른 UID, 다른 그룹을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설정 절차와 검증 방법을 익히는 것입니다.

이 페이지의 모든 출력 결과는 **AlmaLinux 10** VM에서 얻은 것입니다. Debian과 Ubuntu에서는 일부 경로와 기본값이 다르며, 해당하는 부분은 본문 중간에 따로 짚어 드립니다.

### `useradd` 기본값이 결정되는 출처

`useradd`는 스스로 결정하는 항목이 거의 없으며 두 개의 설정 파일을 참조합니다. 첫 번째는 **`/etc/default/useradd`** 파일이며, `useradd -D`는 이 파일의 내용을 그대로 읽어 보여 줍니다.

```bash
sudo useradd -D
```

```plaintext
HOME=/home
SHELL=/bin/bash
SKEL=/etc/skel
CREATE_MAIL_SPOOL=yes
[...]
```

나머지 정책은 **`/etc/login.defs`** 파일에 정의되어 있습니다.

```bash
grep -E '^(UID_MIN|UID_MAX|HOME_MODE|UMASK|USERGROUPS_ENAB|CREATE_HOME)' /etc/login.defs
```

```plaintext
UMASK		022
HOME_MODE	0700
UID_MIN                  1000
UID_MAX                 60000
USERGROUPS_ENAB yes
CREATE_HOME	yes
```

기억해 두어야 할 네 가지 항목입니다.

- **`UID_MIN 1000`**: 시스템 계정과 일반 사용자 계정을 가르는 경계선입니다. UID를 수동으로 지정할 때는 이 값 이상으로 설정해야 서비스 계정 대역과 섞이지 않습니다.
- **`HOME_MODE 0700`**: 새로 생성되는 홈 디렉터리의 기본 권한입니다.
- **`USERGROUPS_ENAB yes`**: `-g`로 기본 그룹을 지정하지 않으면 `useradd`가 계정 이름과 **같은 이름의 개인 그룹**을 자동으로 생성합니다.
- **`CREATE_HOME yes`**: 바로 아래의 주의 사항처럼 함정이 될 수 있는 설정입니다.

> **AlmaLinux 10에서는 `-m` 옵션이 차이를 만들지 않습니다.** 온라인 가이드에서는 `useradd`만 단독으로 실행하면 홈 디렉터리가 생성되지 않는다고 설명하지만, 이곳에서는 그렇지 않습니다. `/etc/login.defs`에 `CREATE_HOME yes`가 설정되어 있어 아무 옵션 없이 `sudo useradd lucien`만 실행해도 `/etc/skel` 내용이 복사된 `/home/lucien`이 만들어집니다. 하지만 이 기본값은 배포판마다 다르므로 의존하지 마세요. 홈 디렉터리 생성을 요구하는 과제에서는 반드시 `-m`을 명시해야 합니다.

`/etc/skel`은 새 홈 디렉터리가 만들어질 때 그대로 복사되는 템플릿입니다. 여기서는 `ls -A /etc/skel`로 `.bash_logout`, `.bash_profile`, `.bashrc`를 확인할 수 있습니다. 이 디렉터리에 파일을 넣어 두면 이후 새로 생성되는 **모든** 계정의 홈 디렉터리에 자동으로 배치되지만, 이미 존재하는 계정에는 반영되지 않습니다.

### 지정된 속성으로 계정 생성하기

가장 핵심적인 작업입니다. `useradd`는 그룹을 대신 만들어 주지 않으므로 그룹을 **먼저** 생성해야 합니다.

```bash
sudo groupadd bureau
sudo groupadd archives
sudo useradd -u 2400 -m -d /home/hector -s /bin/bash \
             -g bureau -G archives -c "Hector, poste 42" hector
```

- **`-u`** 옵션은 UID를 지정합니다. 이미 사용 중인 UID라면 명령이 실패합니다.
- **`-m`** 옵션은 홈 디렉터리를 생성하고, **`-d`** 옵션은 그 경로를 지정합니다.
- **`-s`** 옵션은 로그인 셸을 지정합니다.
- **`-g`** 옵션은 **기본** 그룹을, **`-G`** 옵션은 **보조** 그룹 목록을 지정합니다.
- **`-c`** 옵션은 순수 설명용인 코멘트(GECOS) 필드를 채웁니다.

결과는 두 가지 명령으로 확인하며, 각 명령이 보여 주는 정보가 다릅니다.

```bash
getent passwd hector
id hector
```

```plaintext
hector:x:2400:1003:Hector, poste 42:/home/hector:/bin/bash
uid=2400(hector) gid=1003(bureau) groups=1003(bureau),1004(archives)
```

`getent passwd`는 `/etc/passwd`의 일곱 개 필드(사용자 이름, `/etc/shadow`를 가리키는 `x`, UID, **기본 GID**, 코멘트, 홈 디렉터리, 로그인 셸)를 출력합니다. 두 명령 중 **홈 디렉터리**와 **셸**을 보여 주는 것은 이 명령뿐입니다. 반면 `id`는 숫자 식별자를 이름으로 변환해 주고, `/etc/passwd`에는 나오지 않는 **보조 그룹** 목록까지 함께 표시합니다.

이 역할 분담 때문에 흔한 혼동이 생깁니다.

```bash
getent group bureau archives
```

```plaintext
bureau:x:1003:
archives:x:1004:hector
```

`bureau`는 `hector`의 기본 그룹인데도 구성원이 비어 있는 것처럼 보입니다. 이는 정상적인 동작입니다. **기본 그룹 소속 정보는 `/etc/passwd`에**(4번째 필드), **보조 그룹 소속 정보는 `/etc/group`에** 기록되기 때문입니다. `getent group`만 보고 구성원을 찾으면 해당 그룹을 기본 그룹으로 사용하는 모든 계정을 놓치게 됩니다.

`-g`를 지정할 때 나타나는 두 가지 부수 효과도 확인해 두세요. 계정과 같은 이름의 그룹이 따로 생성되지 않으며(`getent group hector`가 오류로 종료), 홈 디렉터리는 해당 계정과 기본 그룹 소유가 되고 `HOME_MODE` 설정대로 `0700` 권한이 부여됩니다.

```plaintext
$ ls -ld /home/hector
drwx------. 2 hector bureau 62 Jul 22 14:57 /home/hector
```

### `-aG` 대 `-G`: 가장 치명적인 실수

`usermod -aG`는 보조 그룹을 **추가**합니다. `lucien`을 `bureau`와 `archives` 그룹에 추가한 뒤, **`-a` 없이** `impression` 그룹을 추가해 보겠습니다.

```plaintext
$ sudo usermod -aG archives lucien ; sudo usermod -aG bureau lucien ; id lucien
uid=1002(lucien) gid=1002(lucien) groups=1002(lucien),1003(bureau),1004(archives)
$ sudo usermod -G impression lucien ; id lucien
uid=1002(lucien) gid=1002(lucien) groups=1002(lucien),1005(impression)
```

`bureau`와 `archives`가 사라졌습니다. 명령어는 **경고도, 오류도, 0이 아닌 종료 코드도** 출력하지 않았습니다. `-G`는 기존 목록 전체를 새로 지정한 목록으로 덮어써 버립니다. 설정 파일을 보면 삭제된 사실이 그대로 드러납니다.

```bash
grep -E '^(bureau|archives|impression):' /etc/group
```

```plaintext
bureau:x:1003:
archives:x:1004:hector
impression:x:1005:lucien
```

`hector`는 `archives`에 그대로 남아 있습니다. 명령에 지정된 계정만 다시 쓰였기 때문입니다. 실제 운영 서버에서 같은 실수를 저지르면 사용자가 `wheel` 그룹(Debian 계열에서는 `sudo` 그룹)에서 빠져 그 즉시 관리자 권한을 잃게 됩니다.

두 가지 습관을 들이세요. 그룹을 변경하기 **전에** 반드시 `id`로 현재 상태를 기록하고, 단독 `-G`는 전체 목록을 의도적으로 새로 지정할 때만 사용하세요. 그룹 하나만 제거하고 싶을 때는 목록을 손으로 다시 조합하는 것보다 `gpasswd -d <user> <group>`을 쓰는 편이 훨씬 안전합니다.

> **이미 열려 있는 세션**은 로그인 시점에 보유하던 그룹 목록을 그대로 유지합니다. 그룹을 추가한 뒤에는 사용자가 다시 로그인해야 하며, `id` 확인도 **새 세션**에서 수행해야 합니다.

### 계정을 사용 불가 상태로 만드는 네 가지 방법

아래 네 가지 상태는 서로 혼동하기 쉽고 중첩 적용될 수 있으며, 각각 차단하는 대상이 다릅니다. 이 상태들은 오직 두 파일에서만 확인합니다.

**1. 사용 가능한 비밀번호가 없는 상태.** 새로 만든 계정의 초기 상태입니다. `/etc/shadow`의 비밀번호 필드에 **해시 없이** `!`만 들어 있습니다. `echo 'lucien:<secret>' | sudo chpasswd`를 실행하고 나면 실제 해시가 기록됩니다.

```plaintext
$ sudo getent shadow lucien ; sudo passwd -S lucien     # new account
lucien:!:20656:0:99999:7:::
lucien L 2026-07-22 0 99999 7 -1
$ sudo getent shadow lucien ; sudo passwd -S lucien     # after chpasswd
lucien:$y$j9T$dAMR20K0L1tMxzejKPxtR/$NfkS8E1[...]:20656:0:99999:7:::
lucien P 2026-07-22 0 99999 7 -1
```

새 계정에서는 아무것도 잠그지 않았는데도 `passwd -S`가 `L`을 출력한다는 점에 주의하세요. 단지 비밀번호가 설정된 적이 없을 뿐입니다.

**2. 비밀번호가 잠긴 상태.** `usermod -L`(또는 완전히 동일하게 동작하는 `passwd -l`)은 기존 해시 앞에 `!`를 붙입니다.

```plaintext
$ sudo usermod -L lucien ; sudo getent shadow lucien
lucien:!$y$j9T$dAMR20K0L1tMxzejKPxtR/$NfkS8E1[...]:20656:0:99999:7:::
```

기존 해시가 **그대로 보존**되므로 `passwd -u`로 즉시 원래대로 복원할 수 있습니다. 바로 여기에 함정이 있습니다. 잠금은 **오직 비밀번호 인증만** 차단합니다. `~/.ssh/authorized_keys`에 공개 키가 등록되어 있으면 SSH 접속은 여전히 통과합니다. 계정이 잠겨 `passwd -S`가 `L`을 표시하는 상태에서 VM으로 직접 검증한 결과입니다.

```plaintext
$ ssh -i cle_lucien lucien@atelier.lab 'id -un'
lucien
```

**3. 계정이 만료된 상태.** 출입구를 진정으로 닫는 유일한 상태입니다. `/etc/shadow`의 **8번째 필드**에 1970년 1월 1일부터의 경과 일수로 기록됩니다.

```plaintext
$ sudo chage -E 1970-01-02 lucien
$ sudo chage -l lucien | grep -i 'account expires'
Account expires						: Jan 02, 1970
$ sudo getent shadow lucien | awk -F: '{print "champ 8 =", $8}'
champ 8 = 1
```

만료 설정은 그대로 둔 채 효과만 분리해 확인하기 위해 비밀번호 잠금을 해제해 보겠습니다.

```plaintext
$ sudo passwd -u lucien ; sudo passwd -S lucien
lucien P 2026-07-22 0 99999 7 -1
```

`passwd -S`는 `P`를 출력하며 아무 문제가 없는 것처럼 보입니다. 그런데도 접속을 시도하면 다음과 같이 차단됩니다.

```plaintext
$ ssh -i cle_lucien lucien@atelier.lab
Your account has expired; please contact your system administrator.
Connection closed by 10.10.30.14 port 22
```

**따라서 잠금이 해제된 계정이라도 완전히 사용 불가 상태일 수 있습니다.** 실무적 결론을 기억하세요. `passwd -S`는 만료 여부를 알려 주지 않으므로 반드시 `chage -l`로 확인해야 합니다. 만료 상태를 해제하려면 `chage -E -1`(8번째 필드가 다시 비어짐) 또는 `usermod --expiredate ""`를 실행합니다.

**4. 로그인 셸이 세션을 거부하는 상태.** 이번에는 `/etc/shadow`가 아니라 `/etc/passwd`의 **7번째 필드**에서 결정됩니다.

```plaintext
$ sudo usermod -s /sbin/nologin lucien ; getent passwd lucien
lucien:x:1002:1002::/home/lucien:/sbin/nologin
```

계정이 잠겨 있지도(`P`) 만료되지도(`never`) 않았지만, 단순 원격 명령 실행을 포함한 모든 접속이 거부됩니다.

```plaintext
$ ssh -i cle_lucien lucien@atelier.lab 'id -un'
This account is currently not available.
```

대화형 세션을 열 이유가 없는 서비스 계정의 정상적인 상태입니다. AlmaLinux 10에서는 `/sbin`이 `usr/sbin`을 가리키는 링크이므로 `/sbin/nologin`과 `/usr/sbin/nologin` 두 경로가 같은 바이너리를 가리킵니다. Debian과 Ubuntu에서는 `/usr/sbin/nologin`만 존재합니다.

네 가지 상태를 한눈에 정리한 판독표입니다.

| 관찰되는 값 | 위치 | 차단되는 범위 |
|---|---|---|
| `/etc/shadow`에 `!` 단독 기록 | 2번째 필드 | 비밀번호 미설정 상태; SSH 키 인증은 영향 없음 |
| 해시 앞에 `!` 추가 | 2번째 필드 | 비밀번호 잠김; **SSH 키 인증은 영향 없음** |
| 2번째 필드가 **비어 있음**(`passwd -S` = `NP`) | 2번째 필드 | 아무것도 차단하지 않음: 비밀번호 없이 로그인 가능하므로 즉시 수정 필요 |
| 8번째 필드에 과거 날짜 기록 | `/etc/shadow` | SSH 키를 포함한 **모든 접속** 차단 |
| 7번째 필드에 `/sbin/nologin` 지정 | `/etc/passwd` | `ssh <machine> <command>`를 포함한 모든 세션 차단 |

실효성 있게 계정을 완전히 비활성화하려면 만료 설정, 비밀번호 잠금, 그리고 이미 열려 있는 세션 강제 종료를 함께 수행해야 합니다. 즉 `sudo chage -E 0 <user>`, `sudo passwd -l <user>`, `sudo pkill -KILL -u <user>`를 순서대로 실행합니다.

### 계정 삭제와 삭제 후 남는 흔적

계정을 삭제하기 **전에** 먼저 UID를 기록해 두세요. 계정이 사라지고 나면 사용자 이름도 함께 없어져 이름으로는 더 이상 파일을 검색할 수 없습니다.

```bash
id -u hector          # 2400
sudo userdel -r hector
```

`-r` 옵션의 삭제 범위는 명확하고 제한적입니다. **홈 디렉터리**와 **로컬 메일함**만 삭제합니다. 삭제 후 상태를 확인해 보겠습니다.

```plaintext
$ grep -c '^hector:' /etc/passwd /etc/group ; sudo grep -c '^hector:' /etc/shadow
/etc/passwd:0
/etc/group:0
0
$ ls -ld /home/hector /var/spool/mail/hector
ls: cannot access '/home/hector': No such file or directory
ls: cannot access '/var/spool/mail/hector': No such file or directory
```

반면 계정이 다른 위치에 소유하던 파일은 모두 그대로 남으며, 이제 매핑되는 사용자가 없는 UID가 **숫자 그대로** 표시됩니다. 또한 이름으로 검색하려 하면 오류가 발생합니다.

```plaintext
$ ls -l /srv/demo/rapport.txt
-rw-r--r--. 1 2400 bureau 0 Jul 22 14:58 /srv/demo/rapport.txt
$ sudo find /srv -user hector
find: invalid user name or UID argument to -user: ‘hector’
```

이때 두 가지 방법을 사용할 수 있습니다. 미리 기록해 둔 UID로 검색하거나, UID를 몰라도 동작하는 `-nouser` 옵션을 사용합니다.

```bash
sudo find / -xdev -uid 2400 -ls
sudo find / -xdev -nouser -ls
```

한편 `bureau` 그룹은 그대로 남아 있습니다. `userdel`은 계정과 이름이 같은 개인 그룹만 삭제하기 때문입니다. 수동으로 `groupadd`한 그룹은 수동으로 삭제해야 하며, 어떤 사용자의 기본 그룹으로 지정되어 있는 동안에는 `groupdel`이 삭제를 거부합니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `useradd: UID 2400 is not unique` | 요청한 UID가 이미 사용 중: `getent passwd <uid>`로 사용 중인 계정 확인 |
| `groupdel: cannot remove the primary group of user '<name>'` | 해당 사용자의 기본 그룹을 먼저 변경해야 함(`usermod -g`) |
| `useradd` 실행 후 홈 디렉터리가 생성되지 않음 | `CREATE_HOME`이 `no`로 설정된 환경에서 `-m` 옵션을 누락함 |
| 방금 추가한 구성원이 `getent group <g>`에 보이지 않음 | 해당 사용자의 **기본** 그룹임: `/etc/group`이 아니라 `/etc/passwd`에 기록됨 |
| 새 그룹을 추가했는데 권한이 적용되지 않음 | 그룹 추가 전에 열어 둔 세션임: 로그아웃 후 다시 로그인하여 `id` 확인 |
| 사용자의 기존 보조 그룹이 모두 사라짐 | `-a` 없이 `usermod -G`를 실행함: 경고 없이 덮어쓰므로 `id`로만 확인 가능 |
| 잠근 계정으로 여전히 로그인됨 | 잠금은 비밀번호 인증만 막음: 계정 만료 설정 필요 |
| `passwd -S`는 `P`인데 로그인이 거부됨 | 계정이 만료되었거나 `nologin` 셸이 지정됨: `chage -l` 및 `getent passwd` 확인 |
| `ls -l` 출력에 사용자 이름 대신 숫자가 표시됨 | 소유자 없는 고아 파일: `sudo find / -xdev -nouser -ls`로 탐색 |
