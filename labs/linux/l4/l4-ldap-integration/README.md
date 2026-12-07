# 실습 — SSSD를 이용한 LDAP 인증

## 핵심 복습

[**SSSD + LDAP 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/ldap-sssd/) (영문)

SSSD는 시스템을 대신해 LDAP 디렉터리에 질의하는 클라이언트 데몬입니다. 설정은 `/etc/sssd/sssd.conf`(권한 `0600` 필수)에 작성하며, `id_provider`, `ldap_uri`, `ldap_search_base`로 도메인을 선언합니다. 이어서 `authselect`로 NSS와 PAM을 SSSD에 연결하면, 그 시점부터 `getent passwd`와 `id`가 디렉터리를 기준으로 응답합니다.

## 개념 및 실습 강의

아래의 모든 예제는 챌린지와 **다른 디렉터리와 다른 계정**을 다룹니다. 기준 DN이 `dc=atelier,dc=demo`인 389 Directory Server와 SSSD 클라이언트를 함께 호스팅하는 AlmaLinux 10 실습용 머신을 사용합니다. 이 머신에는 사용자 `nlefevre`(uid `4201`)와 그룹 `redaction`(gid `4200`)이 등록되어 있으며, 이 강의의 모든 출력 결과는 해당 머신에서 직접 생성한 것입니다.

### 신원 처리 체인: NSS는 "누구인가", PAM은 "어떤 비밀번호인가"

`id`를 입력해도 시스템은 처음부터 어디를 조회해야 할지 알지 못합니다. 어떤 순서로 정보 소스를 조회할지는 `/etc/nsswitch.conf`가 알려 줍니다. 반면 로그인할 때 비밀번호를 어떤 방식으로 검증할지는 PAM이 결정합니다. 두 체인은 **서로 독립적**이며, SSSD는 양쪽 모두를 처리합니다.

```text
getent / id        login / su / ssh
     |                    |
  nsswitch             PAM (pam_sss)
     |                    |
     +-------- SSSD ------+   (local on-disk cache)
               |
            LDAP (directory)
```

이 주제에서 발생하는 장애의 절반은 바로 이러한 독립성 때문에 생깁니다. 어떤 계정이 `getent passwd`에서는 완벽하게 조회되는데 모든 로그인 시도가 거부될 수도 있고, 그 반대의 상황도 발생할 수 있습니다. 또한 `getent`는 `-s` 옵션으로 **단일 소스만** 지정해 조회할 수 있어 "이 계정이 어디에서 온 것인가?"라는 의문을 즉시 해결해 줍니다.

```bash
getent -s files passwd nlefevre   # 출력 없음, rc=2: 로컬 계정 없음
getent -s sss   passwd nlefevre   # nlefevre:*:4201:4200:...:/bin/bash
getent -s files passwd student    # student:x:1000:1000::/home/student:/bin/bash
```

디렉터리 계정은 `sss`에만 존재하고, 로컬 계정은 `files`에만 존재합니다. 챌린지 검증 과정에서도 바로 이 점을 확인합니다.

### 패키지 설치와 `sssd.conf` 작성하기

AlmaLinux 10에서는 데몬과 LDAP 커넥터가 별도의 패키지로 나뉘어 있으며, 여기에 홈 디렉터리 자동 생성 모듈과 진단 도구를 함께 설치합니다.

```bash
sudo dnf install -y sssd-ldap oddjob-mkhomedir sssd-tools openldap-clients
```

시간을 절약해 주는 두 가지 참고 사항이 있습니다. 최소 설치 환경에도 `sssd-common`(데몬과 `sss_cache` 포함)은 이미 들어 있지만, **`sssctl`은 기본으로 설치되어 있지 않습니다**. 이 명령은 `sssd-tools` 패키지에서 제공합니다. 또한 `openldap-servers`는 RHEL 10 및 파생 배포판에서 더 이상 제공되지 않으며, 서버 측에는 `389-ds-base`를 사용합니다.

클라이언트 설정 전체는 파일 하나에 담깁니다.

```ini
[sssd]
services = nss, pam
domains = ATELIER

[domain/ATELIER]
id_provider = ldap
auth_provider = ldap
ldap_uri = ldap://10.10.30.14
ldap_search_base = dc=atelier,dc=demo
ldap_id_use_start_tls = False
override_homedir = /home/%u
default_shell = /bin/bash
cache_credentials = true
```

중요한 항목은 다음과 같습니다. `id_provider`와 `auth_provider`는 신원 조회와 인증 소스를 지정하고, `ldap_uri`는 서버 주소를, `ldap_search_base`는 계정을 검색할 기준 분기를 지정합니다. `override_homedir`과 `default_shell`은 디렉터리가 해당 속성을 제공하지 않더라도 홈 디렉터리와 셸을 강제로 지정하며, `cache_credentials = true`는 디렉터리에 연결할 수 없는 상황에서도 로그인할 수 있게 해 줍니다. 도메인 이름(여기서는 `ATELIER`)은 자유롭게 정할 수 있지만, `domains =`와 `[domain/...]`에 정확히 동일한 이름으로 적어야 합니다.

> 연계 가이드에는 `[sssd]` 상단에 `config_file_version = 2`가 나와 있습니다. SSSD 2.12(AlmaLinux 10)에서도 이 지시문은 여전히 허용되지만, `sssctl config-check`에서는 허용되지 않는 항목으로 보고합니다. 이제는 더 이상 필요하지 않습니다.

**파일 권한은 반드시 `0600`이어야 하며, 그렇지 않으면 SSSD가 시작을 거부합니다.** 이는 단순 권고가 아니라 시작 시 수행하는 필수 검사입니다. 권한이 `0644`인 상태로 실행하면 다음과 같습니다.

```bash
sudo systemctl start sssd
sudo journalctl -u sssd -n 5 --no-pager
```

```text
sssd[29861]: [sssd] [access_check_file] (0x0020): Unexpected access to '/etc/sssd/sssd.conf' by other users
sssd[29861]: Can't read config: 'File ownership and permissions check failed'
sssd[29861]: Make sure configuration is readable by the user used to run service and doesn't have public rwx bits set.
```

`sudo chmod 0600 /etc/sssd/sssd.conf`를 실행한 뒤 `systemctl start sssd`를 실행하면 문제가 해결됩니다. 참고로 systemd 유닛 자체가 시작 과정에서 기대 권한을 다시 설정하므로, 시작 후에는 파일 소유권과 권한이 `root:sssd`의 `-rw-r-----`로 바뀝니다.

### `authselect`로 NSS와 PAM 연결하기

`authconfig`는 RHEL 8 이후로 사라졌으며, 이제 `/etc/nsswitch.conf`와 `/etc/pam.d/` 아래 파일들은 `authselect`가 관리합니다. 항상 현재 상태를 먼저 확인하는 것부터 시작하세요.

```bash
sudo authselect current
sudo authselect list
```

```text
Profile ID: local
Enabled features: None

- local  	 Local users only
- sssd   	 Enable SSSD for system authentication (also for local users only)
- winbind	 Enable winbind for system authentication
```

각 프로필은 선택적인 **기능**(feature)을 제공하므로 선택하기 전에 먼저 목록을 확인하는 것이 좋습니다(`authselect list-features sssd`를 실행하면 `with-mkhomedir`, `with-sudo`, `with-faillock` 등 20개 이상의 기능이 표시됩니다). 프로필 전환 명령은 다음과 같습니다.

```bash
sudo authselect select sssd with-mkhomedir
```

이 명령이 실제로 무엇을 바꾸는지 직접 확인해야 합니다. 전환 전에는 `/etc/nsswitch.conf`에 로컬 파일만 있었지만, 전환 후에는 `sss` 소스가 삽입됩니다.

```text
# before (local profile)
passwd:  files systemd
group:   files [SUCCESS=merge] systemd
shadow:  files systemd

# after (sssd profile)
passwd:  files sss systemd
group:   files [SUCCESS=merge] sss [SUCCESS=merge] systemd
shadow:  files systemd
```

`files`가 여전히 **가장 먼저** 위치합니다. 따라서 로컬 계정은 계속 로컬에서 조회되며, 디렉터리는 로컬에서 찾지 못한 항목에 대해서만 조회됩니다. 연계 가이드의 설명과 달리, AlmaLinux 10의 `sssd` 프로필은 `passwd`와 `group`에만 `sss`를 추가하고 **`shadow`에는 추가하지 않습니다**.

PAM 쪽에서는 `/etc/pam.d/system-auth`에 세 줄이 추가됩니다(`pam_usertype`과 `pam_localuser` 줄은 로컬 계정이 아닌 경우 `pam_unix`를 건너뛰기 위한 용도입니다).

```text
auth     [default=1 ignore=ignore success=ok]  pam_localuser.so
auth     sufficient   pam_unix.so nullok
auth     sufficient   pam_sss.so forward_pass
session  optional     pam_oddjob_mkhomedir.so
session  optional     pam_sss.so
```

이 파일들은 `/etc/authselect/`를 가리키는 심볼릭 링크이며, `authselect check`로 일관성을 검증할 수 있습니다.

```bash
sudo authselect check
```

```text
Current configuration is valid.
```

이 파일 중 하나라도 수동으로 편집한 복사본으로 교체되었다면 검사가 명확하게 실패합니다(종료 코드 3).

```text
[error] [/etc/pam.d/system-auth] is not a symbolic link!
[error] [/etc/pam.d/system-auth] was not created by authselect!
Current configuration is not valid. It was probably modified outside authselect.
```

> authselect 1.5.2(AlmaLinux 10)에서는 이런 상황에서 **`--force` 없이** `authselect select`를 실행해도 작업이 중단되지 않습니다. 동일한 오류를 출력하고 "These changes will be overwritten. Please call 'authselect opt-out' in order to keep them" 메시지를 덧붙인 뒤 그대로 덮어써 버립니다. 따라서 `--force`를 생략하는 것을 안전장치로 믿지 말고, 변경 작업을 하기 전에 `/etc/pam.d/`의 백업 복사본을 먼저 만들어 두세요.

남은 작업은 데몬을 시작하는 것입니다. `with-mkhomedir` 기능을 선택했다면 **`oddjobd`도 함께** 시작해야 하며, `authselect` 출력에서도 이를 직접 안내합니다.

```bash
sudo systemctl enable --now sssd oddjobd
```

### 동작 확인: 신원 조회 후 실제 로그인 테스트

첫 번째 테스트는 비밀번호를 확인하지 않고, 시스템이 계정을 **인식하는지**만 점검합니다.

```bash
getent passwd nlefevre
id nlefevre
getent group redaction
```

```text
nlefevre:*:4201:4200:Nadia Lefevre:/home/nlefevre:/bin/bash
uid=4201(nlefevre) gid=4200(redaction) groups=4200(redaction)
redaction:*:4200:
```

두 번째 테스트는 PAM 체인 전체를 검증합니다. SSH 설정을 건드리지 않고도 비특권 계정에서 `su -`만 실행하면 충분합니다.

```bash
su - nlefevre -c id
```

```text
Password:
uid=4201(nlefevre) gid=4200(redaction) groups=4200(redaction) ...
```

맨 처음 시도에서 `oddjobd`가 중지된 상태라면 로그인 자체는 성공하지만 홈 디렉터리가 없어 `su: warning: cannot change directory to /home/nlefevre: No such file or directory` 경고가 출력됩니다. `systemctl enable --now oddjobd`를 실행한 뒤에는 `pam_oddjob_mkhomedir`가 정상 동작하며, `ls -ld /home/nlefevre` 결과가 `drwx------. 2 nlefevre redaction`으로 표시됩니다. 로컬에 만든 적이 전혀 없는 계정인데도 자신의 그룹과 홈 디렉터리를 갖추고 정상 로그인됩니다.

> 연계 가이드에서는 SSSD가 암호화되지 않은 `ldap://` 연결로 비밀번호 전송을 거부하는 "TLS 함정"과 `ldap_auth_disable_tls_never_use_in_production` 지시문을 설명합니다. SSSD 2.12(AlmaLinux 10)에서 직접 측정해 본 결과 **이 지시문 없이도 인증이 성공**하며, 오히려 `sssctl config-check`는 이 지시문을 허용되지 않은 설정으로 거부합니다. 다만 근본적인 보안 원칙은 여전히 유효합니다. 운영 환경에서는 반드시 `ldaps://` 또는 신뢰할 수 있는 인증서를 이용한 `ldap_id_use_start_tls = True`로 연결을 암호화하세요.

### SSSD 캐시: "고쳤는데 아무것도 안 바뀐다" 장애의 원인

SSSD는 신원 정보뿐만 아니라 **신원이 존재하지 않는다는 사실까지** 디스크(`/var/lib/sss/db/`)에 캐시합니다. 이는 잘못된 진단을 유발하는 가장 흔한 원인입니다. 디렉터리에서 사용자의 셸을 변경한 직후 조회해 보겠습니다.

```bash
ldapsearch -x -H ldap://127.0.0.1 -b "dc=atelier,dc=demo" "(uid=nlefevre)" loginShell
getent passwd nlefevre
```

```text
loginShell: /bin/zsh
nlefevre:*:4201:4200:Nadia Lefevre:/home/nlefevre:/bin/bash
```

무엇보다 **서비스를 재시작하는 것만으로는 충분하지 않습니다**. 캐시는 재시작 이후에도 그대로 남아 있기 때문입니다.

```bash
sudo systemctl restart sssd && getent passwd nlefevre   # 여전히 /bin/bash
sudo sss_cache -E        && getent passwd nlefevre      # /bin/zsh
```

음수 캐시(negative cache)는 더욱 혼란스럽습니다. 계정이 생성되기 **전에** 한 번 조회한 계정은 디렉터리에 생성된 직후에도 몇 초 동안 찾을 수 없는 상태로 남습니다.

```bash
getent passwd tmartin      # rc=2, 계정이 아직 존재하지 않음
# ... 디렉터리에 항목 생성 ...
getent passwd tmartin      # rc=2: 음수 캐시가 응답하는 상태
sudo sss_cache -E
getent passwd tmartin
```

```text
tmartin:*:4202:4200:Theo Martin:/home/tmartin:/bin/bash
```

반드시 익혀 두어야 할 습관이 있습니다. 디렉터리 쪽을 변경한 뒤에는 섣불리 결론을 내리기 전에 **항상** `sudo sss_cache -E`를 먼저 실행하세요.

### 문제 해결 (트러블슈팅)

`sssctl`(`sssd-tools` 패키지 제공)은 가장 유용한 두 가지 질문, 즉 설정이 유효한지와 도메인에 연결할 수 있는지에 대한 답을 바로 알려 줍니다.

```bash
sudo sssctl config-check
sudo sssctl domain-status ATELIER
```

```text
Issues identified by validators: 0

Online status: Online

Active servers:
LDAP: 10.10.30.14
```

강의 초반에 설명한 NSS와 PAM의 독립성을 직접 확인해 보겠습니다. `sssd.conf`의 `services =` 줄에서 `pam`을 제거하면 `getent passwd nlefevre`는 계속 정상 응답하지만, `su - nlefevre`는 `su: Authentication failure`로 실패합니다. 이때 로그를 보면 진짜 원인이 `pam_sss(su-l:auth): Request to sssd failed. Connection refused`로 기록되어 있습니다. 단순히 SSSD의 PAM 응답기(responder)가 실행되지 않았던 것입니다.

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| `sssd`가 실행 중인데도 `getent passwd`가 아무것도 반환하지 않음 | `nsswitch.conf`에 `sss` 누락 | `authselect current`, `grep ^passwd: /etc/nsswitch.conf` |
| `sssd`가 시작되지 않음 | `sssd.conf`가 다른 사용자에게 읽기 가능 | `journalctl -u sssd` 확인 후 `chmod 0600` 적용 |
| 신원 조회는 성공하지만 로그인 거부됨 | `services =`에 `pam` 누락 또는 PAM 미전환 | `/etc/pam.d/system-auth` 내 `pam_sss` 확인 |
| 설정을 수정했는데 아무 변화가 없음 | SSSD 캐시 잔존 | `sss_cache -E` 실행(`restart`만으로는 부족) |
| 로그인은 성공하지만 홈 디렉터리가 없음 | `oddjobd` 중지됨 | `systemctl is-active oddjobd` |
| 셸이 지정되지 않음(`/usr/sbin/nologin`) | 디렉터리가 `loginShell`을 제공하지 않음 | `sssd.conf`의 `default_shell` 확인 |
| 사용자는 조회되지만 소속 그룹은 조회되지 않음 | 현재 바인드 계정으로 해당 그룹 읽기 불가 | 익명 `ldapsearch -x`와 인증된 조회 결과 비교 |

마지막 항목은 이 실습 머신에서 실제로 겪은 사례이므로 한 번 더 짚고 넘어가겠습니다. `getent passwd`는 정상 응답하는데 `getent group`은 응답하지 않았고, 원인은 SSSD에 있지 않았습니다. 389 서버가 `groupOfNames` 항목에 대해서만 그룹의 익명 읽기를 허용하도록 설정되어 있었는데, 생성한 그룹은 단순한 `posixGroup`이었기 때문입니다. 익명 `ldapsearch -x`는 아무것도 반환하지 않았지만, 인증을 거친 동일한 `ldapsearch`는 항목을 정상적으로 반환했습니다. 이처럼 두 결과가 다르면 문제는 클라이언트가 아니라 디렉터리 권한에 있습니다. 게다가 운영 환경에서는 어차피 익명 바인드에 의존하지 않고, 읽기 전용 서비스 계정(`ldap_default_bind_dn`과 `ldap_default_authtok`)을 선언한 뒤 `access_provider = ldap`과 필터를 사용해 로그인 가능한 대상을 제한합니다.
