# 실습 — AppArmor 프로필 관리: complain 모드 전환

## 핵심 복습

[**AppArmor 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/apparmor/) (영문)

AppArmor는 바이너리별 프로필을 사용해 프로그램의 동작을 제한합니다. `aa-status`는 로드된 프로필과 각 프로필의 모드를 보여 주며, `aa-complain <profile>`은 프로필을 `complain` 모드(경고 기록, 로그만 남기고 차단하지 않는 학습 모드)로 전환합니다. `aa-enforce`는 다시 `enforce` 모드(강제)로 되돌리고, `aa-disable`은 프로필을 언로드합니다. Debian 계열에서 SELinux에 대응하는 보안 체계이지만, 시스템 전체가 아니라 프로필 단위로 제어한다는 점이 다릅니다.

## 개념 및 실습 강의

아래 예제에서는 일회용 테스트 바이너리 `/usr/local/bin/atelier-lecteur`에 대해 프로필을 처음부터 직접 작성해 동작을 제한합니다. 실제 챌린지에서는 배포판이 이미 제공하는 프로필을 다루게 됩니다. 명령어 한 줄을 그대로 베끼기보다 관찰 / 조정 / 강제 적용의 순환 절차를 익히는 데 집중하세요. 여기에 실린 출력 결과는 `apparmor`와 `apparmor-utils` 패키지 버전 `4.0.1really4.0.1-0ubuntu0.24.04.7`이 설치된 Ubuntu 24.04.4 LTS에서 실제로 실행해 얻은 것입니다.

> **본인의 접속 경로를 보호하는 프로필은 절대 `enforce` 모드로 전환하지 마세요.** `sshd`, `dhclient`, `systemd`, `netplan`에 지나치게 엄격한 프로필을 적용하면 스스로 서버 밖으로 쫓겨나게 되며, 여기에는 **안전망이 없습니다**. `student` 계정 역시 게스트 에이전트 채널 없이 동일한 22번 포트를 통해 접속하기 때문입니다.

### 이 머신의 현재 AppArmor 상태 확인하기

`aa-status`(별칭 `apparmor_status`)가 **유일한** 진실의 원천입니다. `systemctl` 상태도, `/etc/apparmor.d/`에 파일이 존재한다는 사실도 커널이 실제로 무엇을 강제 적용하고 있는지는 알려 주지 못합니다. 나중에 원래 상태로 되돌릴 수 있도록 시작 시점의 상태를 기록해 두세요.

```bash
sudo aa-status
```

```text
apparmor module is loaded.
117 profiles are loaded.
23 profiles are in enforce mode.
   /usr/bin/man
   [...]
4 profiles are in complain mode.
   transmission-cli
   [...]
0 profiles are in prompt mode.
0 profiles are in kill mode.
90 profiles are in unconfined mode.   [...]
1 processes have profiles defined.
1 processes are in enforce mode.
   /usr/sbin/rsyslogd (710) rsyslogd
```

앞부분의 여섯 개 숫자와 마지막 블록을 기억해 두세요. 실습을 마칠 때 원복 여부를 확인할 기준점이 됩니다. 여기서 곧바로 이해해야 할 두 가지가 있습니다. 첫째, 배포판이 **이미 기본으로** 여러 프로필을 제공합니다(관리자가 요청하지 않았는데도 117개가 로드되어 있고 그중 4개는 `complain` 모드입니다). 둘째, 로드된 프로필 수와 실제 제한 중인 **프로세스** 수는 별도로 집계되며, 현재 이 머신에서 제한되는 프로세스는 1개뿐입니다. 커널 모듈 활성 여부는 별도 경로에서 확인하며, 연계 가이드에서 강조하듯 Debian, Ubuntu, openSUSE에서는 GRUB 매개변수를 따로 지정하지 않아도 AppArmor가 **기본값으로** 로드됩니다.

```bash
cat /sys/module/apparmor/parameters/enabled ; cat /sys/kernel/security/lsm
dpkg -l apparmor apparmor-utils | grep ^ii | awk '{print $2, $3}'
```

```text
Y
lockdown,capability,landlock,yama,apparmor
apparmor 4.0.1really4.0.1-0ubuntu0.24.04.7   [...]
```

`apparmor-utils`가 없으면 `aa-*` 명령어를 전혀 사용할 수 없습니다. `command not found`가 발생하면 가장 먼저 이 패키지 설치 여부를 확인하세요.

### 프로필 하나, 경로 하나: SELinux와의 차이점

프로필은 `/etc/apparmor.d/` 아래에 프로그램당 텍스트 파일 하나씩 저장됩니다(이 머신에는 109개 항목이 있습니다). `cat`을 복사해 만든 일회용 테스트 바이너리에 프로필을 하나 작성해 보겠습니다.

```bash
sudo install -d /srv/atelier/donnees /srv/atelier/prive
printf 'temperature=21.4\n' | sudo tee /srv/atelier/donnees/mesures.txt
printf 'jeton=demo\n'       | sudo tee /srv/atelier/prive/secret.txt
sudo cp /usr/bin/cat /usr/local/bin/atelier-lecteur
sudo tee /etc/apparmor.d/usr.local.bin.atelier-lecteur <<'EOF'
abi <abi/4.0>,
include <tunables/global>

/usr/local/bin/atelier-lecteur {
  include <abstractions/base>

  /usr/local/bin/atelier-lecteur mr,
  /srv/atelier/donnees/** r,
}
EOF
```

세 가지 요소를 읽을 줄 알아야 합니다. **파일 이름**은 관례적으로 바이너리 경로의 슬래시를 점으로 바꿔 짓지만 기능상 중요하지 않습니다. 제한할 대상을 지정하는 것은 파일 첫머리의 `/usr/local/bin/atelier-lecteur {` 줄입니다. 각 규칙은 **경로** 뒤에 권한(`r` 읽기, `w` 쓰기, `m` 메모리 매핑)과 쉼표를 붙여 작성합니다. `include <abstractions/base>`는 모든 프로그램이 실행되는 데 필요한 공통 기반 권한을 포함하며, 이 줄이 없으면 프로그램이 아예 시작되지 못합니다.

바로 여기서 **inode**에 레이블을 붙이는 SELinux와 결정적으로 갈라집니다. SELinux에서는 컨텍스트가 파일 자체를 따라다니므로 `l4-selinux-diagnose-avc` 강의에서 확인했듯 `mv`를 실행해도 레이블이 그대로 유지됩니다(`~`에서 `/etc`로 옮긴 파일이 `user_home_t`로 남아 서비스 장애를 일으킵니다). 반면 AppArmor는 오직 **경로**만 인식합니다. 프로필을 `enforce` 모드로 로드한 상태에서 이를 직접 확인해 보겠습니다.

```bash
sudo cp -a /usr/local/bin/atelier-lecteur /usr/local/bin/atelier-copie
sudo ln    /usr/local/bin/atelier-lecteur /usr/local/bin/atelier-lien
stat -c '%i %n' /usr/local/bin/atelier-lecteur /usr/local/bin/atelier-lien
/usr/local/bin/atelier-lien /srv/atelier/prive/secret.txt
```

```text
44963 /usr/local/bin/atelier-lecteur
44963 /usr/local/bin/atelier-lien
jeton=demo
```

하드 링크는 **같은 inode**(44963)를 가지므로 완전히 동일한 바이너리를 가리키지만, 그 경로가 어떤 프로필에도 등록되어 있지 않습니다. 그 결과 **비제한 상태**(unconfined)로 실행되어 프로필이 금지한 파일을 그대로 읽어 버립니다. 복사본도 마찬가지입니다. SELinux에서는 레이블이 inode에 붙어 있으므로 하드 링크 역시 정책의 적용을 받습니다. 이것이 연계 가이드에서 설명하는 트레이드오프입니다. AppArmor는 구성이 더 단순하지만, 하드 링크나 바인드 마운트, 이름이 바뀐 바이너리는 규칙을 벗어날 수 있습니다.

### 로드됨, 강제 적용됨, 제한됨: 서로 다른 세 가지 상태

이 구분은 systemd 유닛에서 `enabled`와 `active`를 구분하는 것만큼이나 중요합니다.

```bash
sudo aa-status | grep -c atelier-lecteur          # 0: 파일은 존재하지만 로드된 내용 없음
sudo apparmor_parser -r /etc/apparmor.d/usr.local.bin.atelier-lecteur
sudo aa-status | grep -E "^[0-9]+ profiles are (loaded|in enforce)"
```

```text
0
118 profiles are loaded.
24 profiles are in enforce mode.
```

첫 번째 단계로, `/etc/apparmor.d/`에 파일을 만들어 두었다고 해서 곧바로 **활성 프로필이 되는 것은 아닙니다**. `apparmor_parser -r`로 커널에 주입하기 전까지 `aa-status`는 그 파일을 무시합니다. 또한 프로필을 로드하면 `complain` 모드가 아니라 **`enforce` 모드로** 바로 로드된다는 점에 주의하세요. 별도 지정이 없으면 새로 작성한 프로필은 로드되는 첫 순간부터 접근을 차단합니다. 두 번째 단계로, 프로필이 로드되어 있다고 해서 현재 실행 중인 프로세스에 적용되고 있다는 뜻은 아닙니다. 계속 실행 상태를 유지하는 프로세스를 하나 띄워 확인해 보겠습니다.

```bash
setsid /usr/local/bin/atelier-lecteur > /dev/null < /dev/zero &
sudo aa-status | sed -n '/processes have profiles/,+3p'
cat /proc/$(pgrep -f atelier-lecteur | head -1)/attr/current
```

```text
2 processes have profiles defined.
2 processes are in enforce mode.
   /usr/local/bin/atelier-lecteur (3306)
   /usr/sbin/rsyslogd (707) rsyslogd
/usr/local/bin/atelier-lecteur (enforce)
```

`/proc/<pid>/attr/current`는 SELinux의 `ps -Z`에 해당하는 AppArmor 확인 경로입니다. 실행 중인 프로세스에 **실제로 적용된** 프로필과 모드를 그대로 보여 줍니다. 프로세스가 종료되면 카운터는 즉시 1로 내려가지만 프로필 자체는 로드된 상태로 유지됩니다. 당장 보호할 프로세스는 없지만 다음 실행 시 자동으로 적용됩니다.

### 먼저 complain, 그다음 enforce

이것이 AppArmor 운영의 정석 절차이며, 순서를 거꾸로 적용하면 운영 중인 서비스가 중단됩니다. `aa-complain`은 프로필을 학습 모드로 전환합니다.

```bash
sudo aa-complain /usr/local/bin/atelier-lecteur
sudo aa-status | grep -E "^[0-9]+ profiles are in (enforce|complain)"
grep flags /etc/apparmor.d/usr.local.bin.atelier-lecteur
```

```text
Setting /usr/local/bin/atelier-lecteur to complain mode.
23 profiles are in enforce mode.
5 profiles are in complain mode.
/usr/local/bin/atelier-lecteur flags=(complain) {
```

마지막 줄을 주목하세요. `aa-complain`은 `flags=(complain)`을 추가해 **프로필 파일을 직접 다시 씁니다**. 메모리에만 일시 적용되는 SELinux의 `setenforce 0`과 본질적으로 다릅니다. AppArmor에서는 이 모드 변경이 **영구적**이며 재부팅 후에도 유지됩니다. 실제 이 머신에서 `systemctl reboot` 후 `aa-status`를 확인해도 동일한 다섯 개 프로필이 `complain` 모드로 남아 있습니다. 현재 프로필은 `/srv/atelier/donnees/**`만 허용하고 있는데, `complain` 모드에서 그 범위 밖의 파일을 일부러 읽어 보겠습니다.

```bash
/usr/local/bin/atelier-lecteur /etc/hostname
sudo journalctl -k --since -2min | grep -i apparmor | tail -1
```

```text
atelier.lab
kernel: audit: type=1400 audit(1784745049.196:123): apparmor="ALLOWED"
 operation="open" class="file" profile="/usr/local/bin/atelier-lecteur"
 name="/etc/hostname" pid=2292 comm="atelier-lecteur" requested_mask="r"
 denied_mask="r" fsuid=1001 ouid=0
```

읽기는 통과되었지만 로그에는 `denied_mask="r"`이 함께 남습니다. 커널이 "원래는 거부했을 동작이지만 통과시켜 주었으며, 대신 기록해 둔다"고 알리는 것입니다. 읽을 줄 알아야 할 핵심 필드는 항상 같습니다. `apparmor=`(판정 결과), `operation=`(시도한 작업), `profile=`(적용된 프로필), `name=`(대상 리소스), `requested_mask`, 그리고 `denied_mask`입니다. `enforce` 모드에서는 같은 로그가 `apparmor="DENIED"`로 바뀌고 호출이 실패합니다.

```text
apparmor="DENIED" operation="open" class="file" profile="/usr/local/bin/atelier-lecteur"
 name="/srv/atelier/prive/secret.txt" pid=2751 requested_mask="r" denied_mask="r"
```

애플리케이션 입장에서는 Unix 권한이 정상인데도 평범한 `Permission denied`가 반환됩니다. SELinux AVC와 마찬가지로 강제 접근 제어(MAC) 거부의 전형적인 징후입니다.

> **complain 모드의 함정.** `complain` 모드가 곧 "보호 없음"을 뜻하지는 않습니다. **명시적인** `deny` 규칙은 여전히 접근을 차단합니다. 실제로 확인해 보면 `deny /srv/atelier/prive/** r,` 규칙은 `enforce` 모드뿐 아니라 `complain` 모드에서도 읽기를 거부하며, 심지어 저널에 **단 한 줄도** 남기지 않습니다. `deny`는 조용히 차단하므로 로그에서 거부 흔적을 찾을 수 없을 때는 프로필 파일 자체를 다시 읽어 보세요.

### aa-logprof: 로그 흔적을 규칙으로 변환하기

로그 흔적이 충분히 쌓이면 `aa-logprof`가 저널을 다시 읽어 관찰된 동작을 규칙으로 추가할지 제안합니다. Ubuntu 24.04에는 `rsyslog`가 설치되어 `/var/log/syslog` 파일이 존재하므로 도구가 스스로 로그를 찾습니다. 반면 **Debian 12**에는 해당 파일이 없으므로 연계 가이드에서 안내하는 우회 방법(`journalctl -b -k -e -f > /var/tmp/aa.log` 실행 후 `aa-logprof -f`)을 사용해야 합니다. 또한 자신이 다루는 이벤트만 따로 추려 전달하면 불필요한 제안이 섞이는 것도 막을 수 있습니다.

```bash
sudo journalctl -k --since -20min | grep atelier-lecteur > /var/tmp/aa-atelier.log
sudo aa-logprof -f /var/tmp/aa-atelier.log
```

```text
Reading log entries from /var/tmp/aa-atelier.log.
Complain-mode changes:
Profile:  /usr/local/bin/atelier-lecteur
Path:     /etc/hostname
New Mode: r
 [1 - /etc/hostname r,]
(A)llow / [(D)eny] / (I)gnore / (G)lob / Glob with (E)xtension / (N)ew / ...
Adding /etc/hostname r, to profile.
= Changed Local Profiles =
(S)ave Changes / Save Selec(t)ed Profile / [(V)iew Changes] / ...
Writing updated profile for /usr/local/bin/atelier-lecteur.
```

`a`와 `s` 두 번만 누르면 되지만, 이 도구는 반드시 **터미널을 요구합니다**. TTY 없이 실행하면 `termios.error: Inappropriate ioctl for device` 오류를 내며 종료됩니다. 연계 가이드에서 지적하듯 `aa-logprof`는 주제와 무관한 추상화(abstraction)를 제안하는 경우가 많으므로, 모든 제안을 무조건 수락하지 말고 선별해서 반영하세요. 저장을 마치면 `/etc/hostname r,` 줄이 삽입된 상태로 파일이 정리되어 다시 쓰입니다. 이제 마지막으로 `aa-enforce`를 실행해 `flags=(complain)`을 제거하고 즉시 다시 불러와 순환을 마무리합니다.

```bash
sudo aa-enforce /usr/local/bin/atelier-lecteur
sudo aa-status --json | python3 -c \
  "import json,sys; print(json.load(sys.stdin)['profiles']['/usr/local/bin/atelier-lecteur'])"
```

```text
Setting /usr/local/bin/atelier-lecteur to enforce mode.
enforce
```

스크립트에서 상태를 판별해야 할 때는 `aa-status --json` 형식을 우선 사용하세요. 텍스트를 문자열로 자를 필요 없이 각 프로필과 모드가 매핑된 `profiles` 딕셔너리를 바로 반환합니다.

### 다시 불러오기는 비활성화가 아닙니다

시험에서 자주 혼동하는 두 가지 인접한 작업입니다. 프로필 파일을 **편집**한 뒤에는 `apparmor_parser -r`(*replace*)을 실행해 파일을 다시 읽고 메모리의 정책을 교체해야 합니다. 이 과정을 생략하면 파일은 바뀌었더라도 커널은 여전히 예전 정책을 계속 적용합니다.

```bash
# 프로필에 "/srv/atelier/prive/** r," 줄을 추가한 뒤 실행:
/usr/local/bin/atelier-lecteur /srv/atelier/prive/secret.txt   # Permission denied
sudo apparmor_parser -r /etc/apparmor.d/usr.local.bin.atelier-lecteur
/usr/local/bin/atelier-lecteur /srv/atelier/prive/secret.txt   # jeton=demo
```

반면 `aa-disable`은 프로필을 커널에서 **언로드**하고, 부팅 시 다시 로드되지 않도록 `/etc/apparmor.d/disable/`에 심볼릭 링크를 만들어 둡니다.

```bash
sudo aa-disable /usr/local/bin/atelier-lecteur
ls -l /etc/apparmor.d/disable/ ; sudo aa-status | grep "profiles are loaded"
```

```text
Disabling /usr/local/bin/atelier-lecteur.
usr.local.bin.atelier-lecteur -> /etc/apparmor.d/usr.local.bin.atelier-lecteur
117 profiles are loaded.
```

로드된 프로필 수는 118개에서 117개로 줄어들지만 프로필 파일 자체는 디스크에 그대로 남아 있으며, 해당 바이너리는 더 이상 AppArmor의 제어를 받지 않습니다. 바로 이 구조 때문에 연계 가이드에 나오는 전형적인 증상이 발생합니다. 링크만 지우고 다시 불러오지 않아 비활성화한 줄 알았던 프로필이 다음 부팅에 **다시 살아나거나**, 반대로 링크를 지우는 것을 잊어 프로필이 계속 비활성 상태로 남는 것입니다. 다시 활성화할 때는 두 작업을 반드시 함께 실행하세요.

```bash
sudo rm /etc/apparmor.d/disable/usr.local.bin.atelier-lecteur
sudo apparmor_parser -r /etc/apparmor.d/usr.local.bin.atelier-lecteur
```

### 문제 해결 (트러블슈팅) 및 초기 상태 원복

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `aa-complain: command not found` | `apparmor-utils` 미설치 | `sudo apt-get install apparmor-utils` |
| 수정한 프로필이 반영되지 않음 | 파일만 수정하고 커널에 다시 불러오지 않음 | `sudo apparmor_parser -r /etc/apparmor.d/<profile>` |
| 직접 작성한 프로필이 즉시 접근을 차단함 | `apparmor_parser -r`은 **enforce** 모드로 로드함 | 테스트 전 `sudo aa-complain <binary>` 실행 |
| Unix 권한이 올바른데 `Permission denied` 발생 | MAC 접근 거부 | `sudo journalctl -k \| grep -i apparmor`로 `DENIED` 검색 |
| 저널에서 거부 기록이 전혀 보이지 않음 | 로그를 남기지 않는 명시적 `deny` 규칙 존재 | 로그뿐 아니라 프로필 본문을 다시 확인 |
| `aa-logprof`: `termios.error` 발생 | 터미널(TTY) 없이 실행됨 | 실제 TTY 환경에서 다시 실행 |
| `aa-logprof`: `Can't find system log` (가이드 참고) | `rsyslog`가 없는 Debian 12 환경 | `journalctl -b -k -e -f > /var/tmp/aa.log` 후 `-f` 지정 |
| 비활성화한 프로필이 다시 살아남 (가이드 참고) | `disable/` 디렉터리에 링크가 남아 있음 | `rm /etc/apparmor.d/disable/<profile>` 후 `apparmor_parser -r` |

모든 실습 내용을 원복할 때는 **삭제하기 전에 먼저 언로드하세요**. 파일만 지워서는 커널 메모리에 올라간 프로필이 제거되지 않으며, 다음 재부팅 전까지 해당 프로필이 계속 적용됩니다.

```bash
sudo apparmor_parser -R /etc/apparmor.d/usr.local.bin.atelier-lecteur   # R = 제거(remove)
sudo rm /etc/apparmor.d/usr.local.bin.atelier-lecteur
sudo rm -f /usr/local/bin/atelier-lecteur /usr/local/bin/atelier-copie /usr/local/bin/atelier-lien
sudo rm -rf /srv/atelier
```

그다음 두 제어 디렉터리를 포함해 처음 기록해 둔 상태와 비교합니다.

```bash
sudo aa-status | grep -E "^[0-9]+ profiles"
ls -A /etc/apparmor.d/disable/ /etc/apparmor.d/force-complain/
```

```text
117 profiles are loaded.
23 profiles are in enforce mode.
4 profiles are in complain mode.   [...]
90 profiles are in unconfined mode.
```

여섯 개의 카운터가 시작 시점과 일치하고 `disable/` 디렉터리가 비어 있다면 머신이 깔끔하게 원복된 것입니다. 만약 숫자 중 하나가 원래대로 돌아오지 않았다면 모드가 파일 안에 기록되므로 `/etc/apparmor.d/` 아래 파일에 `flags=(complain)`이 남아 있지 않은지 찾아보세요.
