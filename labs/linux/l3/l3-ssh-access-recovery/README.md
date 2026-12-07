# 실습 — 손상된 sshd 설정 복구

## 핵심 복습

[**SSH 접속 불가 트러블슈팅 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/troubleshoot/lost-ssh-access/) (영문)

sshd는 `/etc/ssh/sshd_config`와 `/etc/ssh/sshd_config.d/` 아래의 드롭인(drop-in) 파일들을 읽습니다. `sshd -t`는 설정을 오프라인으로 검증합니다. 손상된 설정은 다음 재로드나 재부팅 시점에 비로소 문제를 일으키므로, 재로드하기 전에는 **항상** `sshd -t`를 실행하세요. `sshd -T`는 실제로 적용되는 유효 설정값을 출력합니다. `systemctl reload sshd`는 기존 연결을 끊지 않고 유효한 설정을 반영합니다.

## 개념 및 실습 강의

아래 예제에서는 `depanne`이라는 일회용 계정, `60-atelier.conf` 파일, 그리고 `LoginGraceTime` 지시문을 다룹니다. 실제 챌린지에서는 다른 파일과 다른 지시문을 다루게 됩니다. 여기서 익혀야 할 것은 그대로 복사할 설정 한 줄이 아니라 **진단 방법**입니다.

모든 출력 결과는 OpenSSH_9.9p1이 설치되고 SELinux가 `Enforcing` 모드인 AlmaLinux 10.2에서 직접 수집했습니다.

> **주의.** SSH 접속을 복구하는 방법을 배우려면 먼저 접속을 망가뜨려 보아야 합니다. 이 연습을 안전하게 진행하기 위해 타협할 수 없는 두 가지 규칙이 있습니다. 첫째, 시작하기 전에 **두 번째 세션**을 열어 두고 끝까지 유지하세요. 이미 수립된 세션은 설정이 망가져도 끊어지지 않으므로 유일한 비상구가 됩니다. 둘째, 본인 계정이 아니라 **방금 새로 만든 계정**의 접속만 망가뜨리세요. 이 강의의 모든 장애는 작업 세션을 위험에 빠뜨리지 않은 채 `depanne` 계정에서만 재현했습니다.

### 서버를 건드리기 전에 거부 유형부터 구분하기

클라이언트가 출력하는 메시지만 보아도 원인을 세 가지 범주로 나눌 수 있으며, 각 범주는 원인도 해결 절차도 서로 다릅니다.

| 클라이언트 메시지 | 의미 | 추정 원인 |
|---|---|---|
| `Connection refused` | 서버가 응답하지만 해당 포트에서 **수신 대기 중인 프로세스가 없음** | `sshd` 중지 또는 다른 포트에서 수신 대기 |
| `Connection timed out` | **응답 자체가 없으며** 패킷이 조용히 폐기됨 | 방화벽, 보안 그룹, 머신 전원 꺼짐 |
| `Permission denied (publickey)` | 연결 자체는 **성공**했으나 **인증** 단계에서 실패 | 키, `authorized_keys` 권한, 또는 계정 문제 |

앞의 두 가지는 아무것도 망가뜨리지 않고 명령어 한 줄로 바로 재현할 수 있습니다.

```bash
ssh -o ConnectTimeout=5 -p 2222 depanne@127.0.0.1 true
ssh -o ConnectTimeout=5 depanne@10.255.255.1 true
```

```text
ssh: connect to host 127.0.0.1 port 2222: Connection refused
ssh: connect to host 10.255.255.1 port 22: Connection timed out
```

연결 거부(`Connection refused`)는 머신이 살아 있고 도달 가능하다는 증거입니다. 네트워크는 정상이며 문제는 서비스 쪽에 있습니다. 반면 시간 초과(`Connection timed out`)는 서비스 상태에 대해 아무것도 알려 주지 않습니다. 따라서 먼저 어떤 프로세스가 어느 포트에서 수신 대기 중인지 확인하세요.

```bash
sudo ss -tlnp | grep -E ':22\b'
```

```text
LISTEN 0      128          0.0.0.0:22        0.0.0.0:*    users:(("sshd",pid=1104,fd=7))
LISTEN 0      128             [::]:22           [::]:*    users:(("sshd",pid=1104,fd=8))
```

이 강의의 나머지 내용은 서버가 클라이언트에 아무 이유도 알려 주지 않는 세 번째 유형을 다룹니다.

### 기본 설정 파일은 직접 수정하지 않기

`/etc/ssh/sshd_config`는 `Include /etc/ssh/sshd_config.d/*.conf`로 시작합니다. 기본 설정 파일을 직접 편집하기보다 해당 디렉터리에 별도의 설정 파일을 두는 편이 훨씬 안전합니다. 원본을 손상할 위험 없이 파일만 삭제하면 바로 원복할 수 있기 때문입니다. 그래도 작업 전에는 디렉터리 전체를 백업해 두세요.

```bash
sudo cp -a /etc/ssh/sshd_config.d /root/sshd_config.d.orig
```

파일 이름 앞의 숫자는 단순한 장식이 아닙니다. 대부분의 지시문에서 `sshd`는 나중에 나온 값이 이기는 `sudoers`와 달리 **가장 먼저 만난 값**을 채택합니다. `Include`가 기본 설정 파일 맨 위에 있으므로, `sshd_config.d/` 안의 파일들이 기본 파일보다 먼저 사전순으로 읽힙니다. 두 개의 테스트 파일을 넣어 직접 측정한 결과는 다음과 같습니다.

```bash
sudo grep -r LoginGraceTime /etc/ssh/sshd_config.d/
sudo sshd -T | grep -i '^logingracetime'
```

```text
/etc/ssh/sshd_config.d/60-atelier.conf:LoginGraceTime 45
/etc/ssh/sshd_config.d/10-atelier.conf:LoginGraceTime 90
logingracetime 90
```

실제로 `10-` 파일이 우선 적용되었습니다. 따라서 배포판이나 cloud-init의 설정보다 먼저 적용되게 하려면 **낮은** 숫자를 접두사로 붙이고, `sshd -T`로 확인하기 전에는 절대 결론을 내리지 마세요.

### 적용하기 전에 반드시 검증하기

드롭인(drop-in) 파일에 잘못된 값을 넣더라도 당장 문제가 터지지는 않습니다. 실행 중인 `sshd`는 시작 시점에 읽은 설정을 메모리에 계속 유지하기 때문입니다.

```bash
sudo sshd -t; echo "code retour = $?"
systemctl is-active sshd
```

```text
/etc/ssh/sshd_config.d/60-atelier.conf line 2: invalid time value.
code retour = 255
active
```

오류 메시지가 **파일**과 **줄 번호**를 정확히 짚어 줍니다. 이 한 줄이면 진단이 끝나며 아무런 위험도 없습니다. 참고로 `sshd -T` 역시 완전히 같은 오류로 실패합니다. 설정이 유효하지 않은 상태에서는 실제 적용값도 조회할 수 없습니다.

이 문제는 다음 재로드 시점에 터지는 지뢰와 같습니다. `systemctl cat sshd.service`를 보면 그 이유를 알 수 있습니다.

```text
ExecReload=/bin/kill -HUP $MAINPID
```

`reload`는 `SIGHUP` 시그널을 보내고, 이를 받은 `sshd`는 설정을 다시 읽으며 스스로 재시작합니다. 이때 설정이 유효하지 않으면 수신 소켓을 맡고 있던 프로세스가 그대로 종료됩니다. 22번 포트에는 아무것도 남지 않게 되어 이후 모든 새 연결이 `Connection refused`를 받게 됩니다. 재부팅을 해도 결과는 같습니다. 반면 현재 열려 있는 세션은 이미 분기(fork)된 별도 프로세스가 담당하므로 그대로 살아남습니다.

따라서 설정을 바꿀 때마다 반드시 다음 순서대로 작업하세요.

```bash
sudo sshd -t                          # 1. 구문 검증, 출력 없음 = 성공
sudo sshd -T | grep -i '<directive>'  # 2. 실제 적용되는 유효 값 확인
sudo systemctl reload sshd            # 3. 반드시 restart가 아닌 reload 사용
ssh user@server                       # 4. 새로운 테스트 세션으로 접속 확인
```

`reload`는 이미 수립된 세션을 끊지 않고 설정을 다시 읽는 반면, `restart`는 기존 세션을 모두 끊어 버립니다. 파일을 실제 디렉터리에 넣기 전에 단독으로 검증하고 싶다면 `sshd -t -f`에 파일 경로를 지정할 수 있습니다.

```bash
sudo sshd -t -f /tmp/essai.conf; echo "code retour = $?"
```

```text
/tmp/essai.conf line 2: invalid time value.
code retour = 255
```

마지막으로 주의할 점이 있습니다. `sshd -t`는 오직 **구문만** 검증할 뿐 접근 정책의 논리까지 검사하지는 않습니다. 본인 계정을 빼먹은 `AllowUsers` 설정도 `sshd -t`에서는 종료 코드 0으로 통과합니다.

### 하나의 클라이언트 메시지, 세 가지 서버 원인

여기가 이번 강의의 핵심입니다. `depanne` 계정에서 서로 무관한 장애를 유발했을 때, 클라이언트는 거의 매번 똑같은 메시지를 보여 줍니다. 반면 서버는 정확한 원인을 알고 있습니다.

| 유발한 장애 | 클라이언트에 보이는 메시지 | `journalctl -u sshd` 로그 |
|---|---|---|
| `~/.ssh` 권한이 `770` | `Permission denied (publickey,...)` | `Authentication refused: bad ownership or modes for directory /home/depanne/.ssh` |
| 계정에 존재하지 않는 셸 지정 | `Permission denied (publickey,...)` | `User depanne not allowed because shell /sbin/pas-de-shell does not exist` |
| `AllowUsers` 목록에 없는 계정 | `Permission denied (publickey,...)` | `User depanne from 127.0.0.1 not allowed because not listed in AllowUsers` |
| `authorized_keys` 파일 없음 | `Permission denied (publickey,...)` | *(명시적 오류 줄 없음)* `Connection closed by authenticating user depanne` |
| 만료된 계정 (`chage -E`) | `Connection closed by 127.0.0.1 port 22` | `fatal: Access denied for user depanne by PAM account configuration` |

여기서 세 가지 교훈을 얻을 수 있습니다. 첫째, **클라이언트 메시지는 진단 결과가 아니라** 단순한 거부 통보일 뿐입니다. 서버는 계정을 탐색하려는 공격자에게 정보를 주지 않기 위해 의도적으로 모호한 응답을 보냅니다. 둘째, 마지막 행은 이 규칙의 예외로서 **PAM** 거부는 키 검증 이후에 발생하므로 다른 메시지를 출력합니다. 셋째, 단순히 키가 없는 경우에는 명시적인 오류 로그가 **전혀** 남지 않으므로, 침묵 그 자체로부터 원인을 추론해야 합니다.

따라서 진단은 정보가 가장 풍부한 곳에서 세부적인 곳으로 다음 순서에 따라 진행하세요.

**1. 서버 저널 확인** — 항상 가장 먼저 확인하세요. 정답이 여기에 있습니다.

```bash
sudo journalctl -u sshd --since '-2min' --no-pager
```

```text
Jul 22 17:15:19 atelier.lab sshd-session[3448]: Authentication refused: bad ownership or modes for directory /home/depanne/.ssh
Jul 22 17:15:19 atelier.lab sshd-session[3448]: Connection closed by authenticating user depanne 127.0.0.1 port 54018 [preauth]
```

프로세스 이름이 `sshd`가 아니라 `sshd-session`인 점에 주목하세요. OpenSSH 9.8부터는 개별 세션을 별도 바이너리가 처리합니다. 단순 문자열로 `sshd`만 필터링하면 해당 로그를 놓칠 수 있지만, `journalctl -u sshd`는 자식 프로세스를 포함한 유닛 전체를 추적합니다.

**2. 클라이언트 측의 `ssh -vvv` 실행** — 서버 저널만으로 부족할 때 사용합니다. 같은 장애에서 실행한 결과입니다.

```bash
ssh -vvv -i ~/.ssh/depanne_key depanne@127.0.0.1 true 2>&1 | grep -iE 'Offering|continue|denied'
```

```text
debug1: Authentications that can continue: publickey,gssapi-keyex,gssapi-with-mic
debug1: Offering public key: /home/ansible/.ssh/depanne_key ED25519 SHA256:ZXi+Vtuh7NQzQ2ZPpg4jg6JqQxUHjhuBFeqQ5fBuEVc explicit
depanne@127.0.0.1: Permission denied (publickey,gssapi-keyex,gssapi-with-mic).
```

클라이언트는 **어떤** 키를 어떤 순서로 제시했는지만 알려 줄 뿐, 왜 거부되었는지는 절대 말하지 않습니다. 잘못된 키가 전송되고 있다고 의심할 때만 유용하며, 그 외의 원인 파악에는 도움이 되지 않습니다.

**3. 마지막으로 `sshd -T` 확인** — 자신이 설정했다고 생각하는 내용과 `sshd`가 실제로 적용 중인 값을 대조합니다. 허용 목록(`AllowUsers`) 예시입니다.

```bash
sudo sshd -T | grep -iE '^(allowusers|strictmodes)'
```

```text
allowusers ansible
allowusers student
strictmodes yes
```

허용 목록을 작성할 때는 현재 의존하고 있는 본인 계정을 **먼저** 넣은 뒤 일회용 계정으로 테스트해야 합니다. 재로드가 끝나면 `depanne` 계정은 키와 권한이 완벽하더라도 접속이 거부됩니다.

> **OpenSSH 9.8 이상에서의 함정.** 짧은 시간 안에 인증 실패가 몇 차례 반복되면 출발지에 페널티가 부과되어 이후 연결이 인증 단계에 들어가기도 전에 끊어집니다. 이때 클라이언트는 `kex_exchange_identification: read: Connection reset by peer`라는 혼란스러운 메시지를 출력하고, 저널에는 `drop connection ... penalty: failed authentication`이 기록됩니다. 진단 도중에 이 메시지를 만나면 장애를 더 악화시켰다고 오해하기 쉽습니다. 관련 설정은 `sshd -T | grep -i persource`로 확인할 수 있으며, 테스트 머신에서는 20초도 지나지 않아 페널티가 해제되었습니다.

### 직접 측정한 정확한 권한 규칙

권한 오류는 가장 자주 발생하는 장애이지만, 흔히 알려진 단순 공식("600과 700이 아니면 동작하지 않는다")은 사실과 다릅니다. 테스트 계정에서 경우별로 직접 측정한 결과는 다음과 같습니다.

| `~depanne/.ssh` 및 `authorized_keys` 상태 | 결과 |
|---|---|
| 디렉터리 `700 depanne` / 파일 `600 depanne` | 허용 |
| 디렉터리 `750 depanne` / 파일 `600` | 허용 |
| 디렉터리 `755 depanne` / 파일 `600` | 허용 |
| 디렉터리 `770 depanne` (그룹 쓰기 권한 있음) | **거부** |
| 디렉터리 `700 root:root` | **거부** |
| 파일 `644 depanne` | 허용 |
| 파일 `664 depanne` (그룹 쓰기 권한 있음) | **거부** |
| 파일 `606 depanne` (기타 사용자 쓰기 권한 있음) | **거부** |
| 파일 `600 root:root` | **거부** |
| **홈 디렉터리** `/home/depanne` 권한이 `770` | **거부** |

이 표가 보여 주는 원칙은 명확합니다. `sshd`는 **소유자 외의 계정에 쓰기 권한이 있거나**, 소유자가 해당 계정이 아닐 때 즉시 접속을 거부합니다. 단순히 다른 사용자가 **읽기**만 가능한 파일은 여전히 통과하며, 권한 검사는 흔히 놓치기 쉬운 **홈 디렉터리**까지 거슬러 올라갑니다. 그렇다고 `644`로 내버려 두라는 뜻은 아닙니다. 모든 보안 감사에서 확인하는 기준은 디렉터리 `700`, 파일 `600`이므로 이를 목표로 유지해야 합니다. 다만 장애를 진단할 때는 **쓰기 권한**이나 잘못된 **소유자**부터 먼저 찾으세요.

한편 저널은 클라이언트가 하나로 뭉뚱그려 보여 주는 두 가지 상황을 명확히 구분합니다.

```text
Authentication refused: bad ownership or modes for directory /home/depanne/.ssh
Could not open user 'depanne' authorized keys '/home/depanne/.ssh/authorized_keys': Permission denied
```

첫 번째 줄은 권한이 너무 넓어서 `StrictModes`가 거부한 경우입니다. 두 번째 줄은 파일이나 디렉터리의 소유자가 **root**일 때 나타납니다. `sshd`는 해당 사용자를 대신해 파일을 읽기 위해 권한을 낮추기 때문에 root 소유 파일을 열 수 없게 됩니다. 두 경우 모두 다음 명령으로 복구합니다.

```bash
sudo chown -R depanne:depanne /home/depanne/.ssh
sudo chmod 700 /home/depanne/.ssh
sudo chmod 600 /home/depanne/.ssh/authorized_keys
sudo restorecon -Rv /home/depanne/.ssh
```

### 어떤 세션도 접속되지 않을 때

서비스가 내려갔고 열려 있는 세션도 하나도 남지 않았다면 이 강의의 어떤 명령어도 실행할 수 없습니다. 이때는 `sshd`에 의존하지 않는 접속 수단, 즉 콘솔이 필요합니다.

- **하이퍼바이저 또는 호스팅 제공업체의 콘솔.** libvirt 가상 머신에서는 `virsh list --all` 후 `virsh console <domain>`으로 시리얼 터미널에 접속할 수 있습니다. 호스팅 제공업체라면 관리 인터페이스의 "VNC 콘솔" 또는 "시리얼 콘솔"을 사용합니다.
- **응급 모드(Emergency mode).** 머신이 로그인 단계까지 가지도 못할 때 사용합니다. GRUB 메뉴에서 `e`를 누른 뒤 커널 행에 `systemd.unit=emergency.target`을 추가합니다. 해당 타깃들은 실제로 존재하며 `systemctl list-units --type=target --all`에서 `rescue.target`과 `emergency.target`을 확인할 수 있습니다.
- **다른 머신에서 디스크 마운트하기.** 최후의 수단으로, 정상 동작하는 시스템에 디스크를 연결해 `/etc/ssh/sshd_config.d/`를 수정한 뒤 다시 분리합니다.

이 세 가지 경로는 이 강의를 작성할 때 실제로 실행하지 않았습니다. 장애를 모두 별도 계정에서 유발했기 때문에 테스트 머신은 처음부터 끝까지 정상적으로 접속 가능했기 때문입니다. 무엇보다 기억해야 할 점은, 가장 좋은 콘솔은 쓸 일이 없는 콘솔이라는 사실입니다. 작업하는 동안 두 번째 세션을 열어 두는 데는 3초밖에 걸리지 않지만, 콘솔 복구까지 가는 수고를 막아 줍니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| `Connection refused` | `sshd` 중지 또는 마지막 재로드 시 잘못된 설정을 다시 읽음 | `systemctl is-active sshd`, `sudo sshd -t` |
| `Connection timed out` | 방화벽 차단 또는 머신 전원 꺼짐 | 콘솔에서 `firewall-cmd --list-all` |
| `Permission denied (publickey)`, 저널에 `bad ownership or modes` | `~/.ssh`, 파일 또는 홈 디렉터리의 권한이 너무 넓음 | `stat -c '%a %U:%G' ~/.ssh ~/.ssh/authorized_keys` |
| `Permission denied (publickey)`, 저널에 `Could not open ... Permission denied` | 파일 또는 디렉터리 소유자가 root임 | `chown -R <user>:<user> ~<user>/.ssh` |
| `Permission denied (publickey)`, 저널에 `not listed in AllowUsers` | 서버 측 허용 목록 제한 | `sudo sshd -T \| grep -i allowusers` |
| `Access denied ... by PAM account configuration` | 만료되었거나 잠긴 계정 | `chage -l <user>`, `passwd -S <user>` |
| 설정을 바꾸어도 효과가 없음 | 더 먼저 읽힌 다른 설정이 우선 적용됨 | `sudo sshd -T` 후 `sshd_config.d/`에서 `grep -r` |
| 짧은 간격으로 `Connection reset by peer` 반복 | 인증 실패 누적에 따른 `PerSourcePenalties` 페널티 | `sudo sshd -T \| grep -i persource` 확인 후 대기 |
| `sshd -t`는 통과하지만 서비스 시작 실패 | 비표준 포트, SELinux 차단, 호스트 키 문제 | `journalctl -u sshd -n 20`, `ausearch -m avc -ts recent` |

RHCSA의 단골 주제인 SELinux에 의한 비표준 포트 차단 사례는 상단에 링크된 연계 가이드에서 자세히 다룹니다.

이런 연습을 마친 뒤 모든 변경 사항을 원복하려면 다음 명령을 실행하세요.

```bash
sudo rm -f /etc/ssh/sshd_config.d/60-atelier.conf
sudo sshd -t && sudo systemctl reload sshd
sudo userdel -r depanne
ssh user@server          # 새로운 세션으로 접속해 확인 (유일하게 믿을 수 있는 검증)
```
