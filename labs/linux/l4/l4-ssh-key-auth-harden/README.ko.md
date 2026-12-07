# 실습 — 서비스 사용자 SSH 키 인증 보안 강화

## 핵심 복습

[**SSH 키 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/ssh/ssh-keys/) (영문)

`sshd`는 키 관련 파일에 엄격한 권한을 요구합니다. `~/.ssh`는 권한 `0700`에 해당 사용자 소유여야 하고, `authorized_keys`는 권한 `0600`에 해당 사용자 소유여야 합니다. 권한이 지나치게 열려 있거나 다른 사용자 소유이면 해당 키는 **조용히 무시됩니다**. 권한과 소유권은 `stat -c '%a %U:%G'` 명령으로 확인하세요.

## 개념 및 실습 강의

아래 예제에서는 `sonde`라는 서비스 계정과 실습을 위해 새로 만든 키를 사용합니다. 실제 챌린지에서는 다른 계정과 다른 파일을 다루게 되므로, 명령어 한 줄을 그대로 복사하는 것이 아니라 작업 절차와 검증 습관을 익히는 것이 목표입니다.

이 강의에 실린 모든 출력 결과는 SELinux가 `Enforcing` 모드인 AlmaLinux 10(OpenSSH_9.9p1) 환경에서 직접 얻은 것입니다.

> **주의.** 이 강의에서는 현재 접속에 사용 중인 SSH 서비스 자체의 설정을 변경합니다. `sshd` 설정을 수정하기 전에 반드시 **두 번째 세션**을 하나 더 열어 두고, 검증이 끝날 때까지 닫지 마세요. 그것이 유일한 안전망입니다.

### 키 쌍 생성하기

`ssh-keygen`은 떼어 놓을 수 없는 두 개의 파일을 생성합니다. 클라이언트 머신 밖으로 절대 내보내지 않는 **개인 키**와, 여러 서버에 배포하기 위한 **공개 키**(`.pub`)입니다.

```bash
ssh-keygen -t ed25519 -C "sonde@atelier"
```

```text
Generating public/private ed25519 key pair.
Enter file in which to save the key (/home/ansible/.ssh/id_ed25519):
Enter passphrase for "/home/ansible/.ssh/id_ed25519" (empty for no passphrase):
Enter same passphrase again:
Your identification has been saved in /home/ansible/.ssh/id_ed25519
Your public key has been saved in /home/ansible/.ssh/id_ed25519.pub
The key fingerprint is:
SHA256:eIkhcUdYg2tDanqBuoN2taSnjSN+11IiQazjJ4P6bLw sonde@atelier
[...]
```

세 가지 질문에 차례로 답합니다. 먼저 저장 경로(기본값을 쓰려면 Enter)를 지정하고, 그다음 암호문(passphrase)을 두 번 입력합니다. 연계 가이드에서는 OpenSSH 6.5 이후부터 **Ed25519**를 권장합니다. 키 길이가 짧고 속도가 빠르면서도 RSA 4096만큼 안전하기 때문입니다. `-t rsa -b 4096`은 Ed25519를 지원하지 않는 구형 시스템과 통신할 때만 사용하세요.

`ssh-keygen`은 파일 권한도 알아서 올바르게 설정하며, 다음 명령으로 확인할 수 있습니다.

```bash
ls -l ~/.ssh/id_ed25519 ~/.ssh/id_ed25519.pub
```

```text
-rw-------. 1 ansible ansible 399 Jul 22 16:25 /home/ansible/.ssh/id_ed25519
-rw-r--r--. 1 ansible ansible  95 Jul 22 16:25 /home/ansible/.ssh/id_ed25519.pub
```

개인 키는 `600`, 공개 키는 `644`가 규칙이며 기본값으로 지켜집니다. 문제가 생기는 시점은 키 파일이 복사, 아카이브, `scp` 등을 거쳐 이동하면서 도중에 권한이 바뀌었을 때입니다.

### 대상 계정에 공개 키 설치하기

두 가지 방법이 있지만 목적은 같습니다. **서버 쪽** 대상 계정의 `~/.ssh/authorized_keys` 파일에 공개 키 한 줄을 추가하는 것입니다.

수동 설치 방식은 시험에서 요구하는 방법이자, 비밀번호 로그인이 이미 비활성화된 환경에서 사용할 수 있는 유일한 방법입니다.

```bash
sudo install -d -o sonde -g sonde -m 700 /home/sonde/.ssh
echo 'ssh-ed25519 AAAA... sonde@atelier' | sudo tee -a /home/sonde/.ssh/authorized_keys
sudo chown sonde:sonde /home/sonde/.ssh/authorized_keys
sudo chmod 600 /home/sonde/.ssh/authorized_keys
sudo restorecon -Rv /home/sonde/.ssh
```

`install -d`는 소유자와 권한 모드를 한 번에 지정하므로, 디렉터리가 잘못된 권한으로 잠깐이라도 존재하는 틈을 남기지 않습니다. `restorecon`은 수동으로 생성한 파일에 기대되는 SELinux 컨텍스트(`ssh_home_t`)를 복구합니다. 테스트 머신에서는 컨텍스트가 이미 올바라 아무 출력도 나오지 않았지만, 습관처럼 실행해 두어 손해 볼 일은 없습니다.

다른 방법인 `ssh-copy-id`는 클라이언트 쪽에서 같은 작업을 처리합니다.

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub sonde@127.0.0.1
```

이 도구의 장점은 권한을 잘못 설정할 일이 없다는 점이며, 스크립트 본문을 직접 읽어 보면 확인할 수 있습니다(`ssh-copy-id`는 셸 스크립트입니다).

```bash
grep -nE "mkdir|chmod" /usr/bin/ssh-copy-id | head -4
```

```text
333:	-mkdir "$AUTH_KEY_DIR"
334:	chmod 700 "$AUTH_KEY_DIR"
336:	chmod 600 "$AUTH_KEY_FILE"
```

설치 후에는 항상 권한과 소유권을 확인하고 실제 접속을 테스트하세요.

```bash
sudo stat -c '%a %U:%G %n' /home/sonde/.ssh /home/sonde/.ssh/authorized_keys
ssh -i ~/.ssh/id_ed25519 sonde@127.0.0.1 'id -un'
```

```text
700 sonde:sonde /home/sonde/.ssh
600 sonde:sonde /home/sonde/.ssh/authorized_keys
sonde
```

### 권한: 가장 흔한 1순위 장애 원인

**클라이언트** 쪽에서 개인 키가 다른 사용자에게 읽기 가능한 상태라면, 서버에 연결을 시도하기도 전에 `ssh` 자체가 키 사용을 거부합니다. 오류 메시지도 명확합니다.

```bash
chmod 644 ~/.ssh/id_ed25519
ssh -i ~/.ssh/id_ed25519 sonde@127.0.0.1
```

```text
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/home/ansible/.ssh/id_ed25519' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/home/ansible/.ssh/id_ed25519": bad permissions
sonde@127.0.0.1: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

해결 방법은 개인 키에 `chmod 600`을 적용하는 것입니다.

**서버** 쪽에서도 `sshd`가 같은 종류의 검사를 수행하지만, **클라이언트에게는 아무 설명도 돌려주지 않습니다**. 테스트 계정에서 경우의 수별로 직접 확인한 결과는 다음과 같습니다.

| `~sonde/.ssh` 및 `authorized_keys` 상태 | 결과 |
|---|---|
| `700 sonde:sonde` / `600 sonde:sonde` | 연결 허용 |
| 디렉터리 `770 sonde:sonde` (그룹 쓰기 가능) | **거부됨** |
| 디렉터리 `755 root:root` (잘못된 소유자) | **거부됨** |
| `authorized_keys` 권한 `660` (그룹 쓰기 가능) | **거부됨** |
| `authorized_keys` 권한 `644`, 디렉터리 `700 sonde:sonde` | 허용 |

이 표가 알려 주는 핵심은 분명합니다. `sshd`는 **소유자 외의 계정이 디렉터리나 파일에 쓸 수 있거나**, 디렉터리가 올바른 사용자 소유가 아니면 즉시 인증을 거부합니다. `authorized_keys`가 단순히 모든 사용자에게 **읽기**만 가능한 상태라면 통과되기도 합니다. 그렇다고 그대로 두어도 된다는 뜻은 아닙니다. 모든 보안 감사에서 확인하는 기준이자 실수의 여지가 없는 목표 값은 여전히 `700`과 `600`입니다. 다만 장애를 진단할 때는 먼저 **쓰기 권한**이 열려 있거나 **소유자**가 잘못되어 있지 않은지 살펴보세요.

서버 로그에는 정확한 원인이 기록됩니다.

```text
Authentication refused: bad ownership or modes for directory /home/sonde/.ssh
Authentication refused: bad ownership or modes for file /home/sonde/.ssh/authorized_keys
```

### `sshd -T`로 실제 적용된 설정 읽기

이것이 보안 강화(하드닝)에서 가장 중요한 핵심이며, systemd의 `systemctl show`와 똑같은 원리입니다. **설정 파일이 아니라 명령어가 진실을 말해 줍니다.** `sshd -T`는 모든 포함(`Include`) 파일을 해석한 뒤 `sshd`가 실제로 인식하고 있는 최종 설정을 출력합니다.

갓 설치한 AlmaLinux 10에서 명령어 두 줄로 이를 확인할 수 있습니다.

```bash
sudo grep -n -iE '^#?PasswordAuthentication' /etc/ssh/sshd_config
sudo sshd -T | grep -i '^passwordauthentication'
```

```text
65:#PasswordAuthentication yes
passwordauthentication no
```

주 설정 파일만 보면 주석 처리된 줄이므로 OpenSSH 기본값인 `yes`가 적용된 것처럼 보입니다. 하지만 실제로 적용된 값은 `no`입니다. 이 값은 다른 파일에서 왔습니다.

```bash
sudo grep -r . /etc/ssh/sshd_config.d/ | grep -i password
```

```text
/etc/ssh/sshd_config.d/50-cloud-init.conf:PasswordAuthentication no
```

`/etc/ssh/sshd_config`만 읽고 이 서버를 감사했다면 완전히 오판했을 것입니다. 참고로 `sshd -T`는 호스트 키도 함께 읽으므로 root 권한이 필요합니다.

### 첫 번째 항목이 우선 적용되는 규칙

RHEL, AlmaLinux, Debian, Ubuntu 모두 `/etc/ssh/sshd_config`의 첫머리에서 다음 지시어를 사용합니다.

```text
Include /etc/ssh/sshd_config.d/*.conf
```

그런데 `sshd`는 마지막 값이 우선하는 `sudoers`와 달리, 대부분의 지시어에서 **가장 먼저 마주친 값**을 채택합니다. `Include`가 맨 앞에 위치하므로 `sshd_config.d/` 안의 파일들이 주 설정 파일 본문보다 **먼저**, 그리고 파일 이름의 사전식(lexical) 순서대로 읽힙니다.

시연용 파일 두 개를 배치해 직접 검증해 보겠습니다.

```bash
sudo grep -r MaxAuthTries /etc/ssh/sshd_config.d/
sudo sshd -T | grep -i '^maxauthtries'
```

```text
/etc/ssh/sshd_config.d/00-demo-atelier.conf:MaxAuthTries 4
/etc/ssh/sshd_config.d/99-demo-atelier.conf:MaxAuthTries 2
maxauthtries 4
```

실제로 `00-` 파일이 우선 적용되었습니다. 여기서 두 가지 작업 원칙이 나옵니다. 배포판이나 cloud-init이 넣은 파일보다 앞서 읽히도록 직접 작성하는 설정 파일에는 **낮은 번호**(`00-hardening.conf`)를 접두사로 붙이고, `sshd -T`로 확인하기 전에는 절대 결론을 내리지 마세요.

`sshd_config`를 직접 수정하는 대신 `sshd_config.d/` 아래에 별도 파일을 만들어 작업하면 또 하나의 이점이 있습니다. 원본 파일을 훼손할 위험 없이 해당 파일만 삭제하면 깔끔하게 원복할 수 있습니다.

### 스스로 접속을 차단하지 않고 보안 강화하기

작업 순서는 타협할 수 없습니다. `sshd -t`는 **구문**을 검증하며, 오류가 있으면 문제 파일 이름과 줄 번호를 출력하고 종료 코드 255를 반환합니다.

```bash
sudo sshd -t; echo "return code = $?"
```

```text
/etc/ssh/sshd_config.d/99-demo-atelier.conf: line 2: Bad configuration option: PermitRootLogn
/etc/ssh/sshd_config.d/99-demo-atelier.conf: terminating, 1 bad configuration options
return code = 255
```

오타 하나를 놓친 채 서비스를 재시작하면 `sshd`가 올라오지 못하고, 현재 세션이 끊기는 순간 서버 밖으로 완전히 쫓겨나게 됩니다. 오타를 고치고 나면 `sshd -t`는 아무것도 출력하지 않고 0을 반환합니다. 즉, 아무 출력이 없는 것이 성공입니다.

전체 절차는 다음 네 단계로 진행합니다.

```bash
sudo sshd -t                                       # 1. 구문 검사
sudo sshd -T | grep -iE 'allowusers|passwordauth'  # 2. 실제 적용 값 확인
sudo systemctl reload sshd                         # 3. restart가 아닌 reload 실행
ssh user@server                                    # 4. 새 테스트 세션으로 접속 확인
```

`reload`는 **이미 연결된 세션을 끊지 않고** 설정을 다시 불러오는 반면, `restart`는 기존 세션을 종료합니다. 서비스 이름은 RHEL 및 AlmaLinux에서는 `sshd`, Debian 및 Ubuntu에서는 역사적으로 `ssh`입니다.

주의하세요. `sshd -t`는 문법만 검사할 뿐 접근 제어 논리까지는 검증하지 않습니다. 본인 계정을 빼먹은 `AllowUsers` 설정도 `sshd -t`는 문제없이 통과시킵니다. 이 지시어는 접속을 허용할 계정의 화이트리스트로, 가장 강력한 보안 강화(하드닝) 설정인 동시에 가장 위험한 설정이기도 합니다.

```bash
# /etc/ssh/sshd_config.d/00-demo-atelier.conf
AllowUsers ansible student
```

```bash
sudo sshd -T | grep -i '^allowusers'
```

```text
allowusers ansible
allowusers student
```

설정을 다시 불러오면 목록에 없는 `sonde` 계정은 키와 권한이 완벽하더라도 접속이 거부됩니다. 이러한 규칙은 항상 관리용 계정이 아니라 테스트 계정으로 먼저 검증하고, 무엇보다 본인이 서버 관리에 의존하는 계정이 목록에 빠져 있지 않은지 반드시 확인하세요.

### 거부 원인 진단: 서버 로그와 `ssh -vvv` 비교하기

접속 거부는 클라이언트와 서버 양쪽에서 확인해야 하며, 두 쪽이 알려 주는 정보는 서로 다릅니다.

`AllowUsers` 때문에 거부된 상황을 **클라이언트** 쪽에서 살펴보겠습니다.

```bash
ssh -vvv -i ~/.ssh/id_ed25519 sonde@127.0.0.1 2>&1 | grep -iE 'Offering|continue|denied'
```

```text
debug1: Offering public key: /home/ansible/.ssh/id_ed25519 ED25519 SHA256:E8nYXqP... explicit
debug1: Authentications that can continue: publickey,gssapi-keyex,gssapi-with-mic
sonde@127.0.0.1: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

클라이언트가 알 수 있는 사실은 자신의 키를 제시했고 서버가 이를 받아들이지 않았다는 것뿐입니다. **이 메시지는 앞서 `.ssh` 디렉터리 권한이 잘못되었을 때 나온 메시지와 완전히 똑같습니다.** 서로 전혀 다른 두 원인이 단 하나의 메시지로 보입니다. 계정을 탐색하는 공격자에게 단서를 주지 않기 위해 서버가 의도적으로 모호하게 응답하기 때문입니다.

반면 **서버** 쪽 로그는 정확한 이유를 그대로 알려 줍니다.

```bash
sudo journalctl -u sshd --no-pager --since '-1min'
```

```text
sshd-session[4844]: User sonde from 127.0.0.1 not allowed because not listed in AllowUsers
sshd-session[4844]: Connection closed by invalid user sonde 127.0.0.1 port 58660 [preauth]
```

프로세스 이름이 `sshd`가 아니라 `sshd-session`이라는 점에 주목하세요. OpenSSH 9.8부터는 개별 세션을 별도 바이너리가 처리합니다. 프로세스 이름을 `sshd`로 너무 좁게 필터링하면 해당 로그를 놓칠 수 있지만, `journalctl -u sshd`는 자식 프로세스를 포함한 유닛 전체를 추적하므로 여전히 올바른 조회 방법입니다.

이 두 관점은 서로 보완 관계에 있습니다. `ssh -vvv`는 **어떤 키**를 어떤 순서로 제시했는지 알려 주고, 서버 로그는 **왜** 거부되었는지 알려 줍니다.

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| `UNPROTECTED PRIVATE KEY FILE!` | 클라이언트 쪽 개인 키 권한이 지나치게 열려 있음 | 개인 키에 `chmod 600` 적용 |
| `Permission denied (publickey)`, 로그: `bad ownership or modes` | `~/.ssh` 또는 `authorized_keys`의 권한 또는 소유자 오류 | 두 경로 모두 `stat -c '%a %U:%G'`로 확인 |
| `Permission denied (publickey)`, 로그: `not listed in AllowUsers` | 서버 쪽 화이트리스트 제한 | `sshd -T \| grep -i allowusers` |
| 설정을 변경해도 반영되지 않음 | 더 먼저 읽힌 다른 항목이 우선 적용됨 | `sshd -T` 확인 후 `sshd_config.d/`에서 `grep -r` 검색 |
| `sshd -t`는 통과하지만 `restart` 실패 | 포트, 호스트 키, SELinux 문제 | `journalctl -u sshd -n 20` |

마지막으로 기억할 습관이 있습니다. `sshd -t`는 문법만 검사할 뿐 서비스가 실제로 시작할 수 있는지 보장하지 않으며, `sshd -T`는 `sshd`가 인식한 설정을 보여 줄 뿐 시스템의 실제 동작을 대신 증명하지 않습니다. 보안 강화가 올바르게 적용되었음을 입증하는 유일한 기준은 **새로운 연결이 실제로 성공하는 것**입니다.
