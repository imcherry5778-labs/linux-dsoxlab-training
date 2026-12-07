# 실습 — ufw 방화벽으로 서비스 포트 개방

## 핵심 복습

[**ufw 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/ufw/) (영문)

`ufw allow <service|port>`로 허용 규칙을 추가하고, `ufw enable`로 방화벽을 활성화하는 동시에 부팅 시 자동 적용되도록 영구 설정하며, `ufw status`로 현재 규칙을 확인합니다. Debian 계열에서 `firewall-cmd`에 대응하는 도구입니다. 방화벽을 활성화하기 전에 항상 `OpenSSH` 허용 규칙을 유지하세요.

## 개념 및 실습 강의

아래 예제에서는 `9100/tcp` 포트의 모니터링 서비스와 `5432/tcp` 포트의 PostgreSQL 데이터베이스를 개방합니다. 실제 챌린지에서는 다른 서비스를 요구하게 됩니다. 명령어 한 줄을 그대로 베끼지 말고 허용 / 활성화 / 확인 / 원복의 흐름을 익히는 것이 목표입니다. 여기에 실린 실제 출력 결과는 `ufw 0.36.2-6`이 설치된 Ubuntu 24.04.4 LTS에서 얻은 것입니다.

### 이 머신의 현재 ufw 상태 확인하기

규칙을 단 하나라도 추가하기 전에 나중에 원복해야 할 초기 상태부터 기록해 두세요. 여기에는 함정이 하나 숨어 있습니다.

```bash
sudo ufw status ; systemctl is-enabled ufw ; systemctl is-active ufw
grep ^ENABLED /etc/ufw/ufw.conf ; sudo iptables -S
```

```text
Status: inactive
enabled
active
ENABLED=no
-P INPUT ACCEPT
-P FORWARD ACCEPT   [...]
```

결과를 주의 깊게 읽어 보세요. systemd 유닛 `ufw.service`는 **`enabled`이자 `active` 상태**인데, `ufw status`는 **`inactive`라고 응답**합니다. 이 둘은 서로 다른 개념입니다. systemd 유닛은 단순한 실행기일 뿐이며, 방화벽의 실제 활성 상태는 오직 `ufw enable`과 `ufw disable`만 기록하는 `/etc/ufw/ufw.conf`의 `ENABLED` 값에 달려 있습니다. 따라서 실무적으로 중요한 결론이 나옵니다. **`systemctl status ufw`로는 방화벽이 실제로 트래픽을 필터링하고 있는지 절대 알 수 없습니다.** 신뢰할 수 있는 유일한 확인 방법은 `ufw status`이며, 세 개의 `iptables` 기본 정책이 모두 `ACCEPT`로 되어 있는지 보아도 이를 재확인할 수 있습니다. Ubuntu는 ufw를 설치해 두되 기본값으로는 해제된 상태로 제공하며, 바로 이 상태가 비교 기준점이 됩니다.

### 황금률: 활성화하기 전에 SSH부터 허용하기

ufw의 기본 정책은 `deny incoming`이므로 활성화하는 순간 22번 포트를 포함해 **명시적으로 허용하지 않은 모든 인바운드 연결이 차단됩니다**. 따라서 원격 서버에서는 다음 두 명령어의 순서에 따라 접속 권한을 지킬 수 있을지가 결정됩니다. 먼저 규칙을 추가하고, 그다음 활성화합니다.

```bash
sudo ufw allow OpenSSH
sudo ufw show added
```

```text
Rules updated
Added user rules (see 'ufw status' for running firewall):
ufw allow OpenSSH
```

ufw가 비활성 상태인 동안에는 추가한 규칙이 아직 아무 트래픽도 필터링하지 않습니다. 대신 규칙들은 대기열에 쌓여 `ufw show added`로 확인할 수 있으며, 방화벽을 활성화하는 시점에 한꺼번에 적용됩니다. 덕분에 사전 준비를 위험 없이 진행할 수 있습니다.

```bash
sudo ufw enable ; sudo ufw status verbose
```

```text
Command may disrupt existing ssh connections. Proceed with operation (y|n)? y
Firewall is active and enabled on system startup
Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), disabled (routed)
New profiles: skip

To                         Action      From
22/tcp (OpenSSH)           ALLOW IN    Anywhere
[...]
```

표시되는 경고는 형식적인 문구가 아닙니다. 이미 열려 있는 터미널에서만 확인하지 말고 반드시 **새로운** 연결을 열어 접속이 되는지 검증하세요.

> **반대로 실수했을 때 벌어지는 일.** 이 강의를 집필하는 과정에서 ufw가 활성화된 상태로 SSH 규칙을 먼저 삭제해 보았습니다. ufw는 이미 수립된 연결을 유지하므로 현재 세션은 살아남았지만, **다음** 접속 시도는 조용히 끊어졌습니다(`ssh: connect to host ... port 22: Connection timed out`). 거부 응답도, 오류 메시지도 없이 패킷이 그대로 폐기되었으며, `student` 계정 역시 동일한 22번 포트를 쓰므로 다른 계정으로도 복구할 수 없었습니다. 결국 하이퍼바이저 쪽에서 머신을 끄고 디스크의 설정을 `ENABLED=no`로 다시 써야 했습니다. **복구 콘솔이 없다면 이 실수는 되돌릴 수 없습니다.**

여기서 두 가지 습관이 나옵니다. 첫째, 방화벽을 건드리기 전에 반드시 **두 번째 SSH 세션을 미리 열어 두세요**. 실수를 저질러도 기존 세션은 유지되므로 그 창에서 `sudo ufw disable`을 입력해 되돌릴 수 있습니다. 둘째, SSH가 인터넷에 노출되어 있다면 `allow` 대신 `ufw limit 22/tcp`를 사용하세요. 연계 가이드에 따르면 `limit`은 30초 동안 6회 이상 연결을 시도하는 출발지 주소를 자동으로 차단합니다.

### ufw가 실제로 netfilter 내부에 만드는 규칙

ufw는 독립된 방화벽이 아니라 netfilter 규칙을 대신 작성해 주는 **프런트엔드**입니다.

```bash
sudo iptables -S | wc -l
sudo iptables -S INPUT
sudo iptables -S ufw-user-input
update-alternatives --display iptables | sed -n '3p'
sudo nft list tables
```

```text
101
-P INPUT DROP
-A INPUT -j ufw-before-logging-input
[...]
-A ufw-user-input -p tcp -m tcp --dport 22 -m comment --comment "\'dapp_OpenSSH\'" -j ACCEPT
  link currently points to /usr/sbin/iptables-nft
# Warning: table ip filter is managed by iptables-nft, do not touch!
```

활성화 전에는 세 줄뿐이던 규칙이 활성화 후에는 101줄로 늘어납니다. `INPUT` 체인의 기본 정책은 `ACCEPT`에서 `DROP`으로 바뀌고, 체인 자체는 10여 개의 `ufw-*` 체인으로 처리를 위임합니다. 사용자가 추가한 규칙은 그중 단 하나의 체인인 `ufw-user-input`에 들어갑니다. Ubuntu 24.04에서 `iptables`는 실제로 `iptables-nft`이며, 이 모든 규칙은 결국 nftables에 기록됩니다(출력의 경고 메시지도 이를 직접 알려 줍니다). 그래서 연계 가이드에서는 **ufw와 수동으로 설정한 iptables 규칙을 절대 섞어 쓰지 마세요**라고 경고합니다. `INPUT` 체인에 수동 규칙을 직접 넣으면 `ufw-*` 체인보다 먼저 평가되어, 자신이 작성한 규칙만 알고 있는 `ufw status` 출력과 조용히 어긋나게 됩니다. 참고로 규칙을 적용하지 않고 미리 확인해 보려면 `ufw --dry-run allow …`를 사용합니다.

### 애플리케이션 프로필

firewalld와 구별되는 ufw만의 특징이자 시험에서 자주 다루는 기능입니다. **프로필**은 서비스를 설치하는 패키지가 `/etc/ufw/applications.d/`에 배치하는 정의 파일입니다. 직접 하나 만들어 보겠습니다.

```bash
sudo tee /etc/ufw/applications.d/atelier-exporter <<'EOF'
[Exporteur]
title=Exporteur de metriques
description=Agent de collecte interroge par le superviseur
ports=9100/tcp
EOF
sudo ufw app list ; sudo ufw app info Exporteur
```

```text
Available applications:
  Exporteur
  OpenSSH
Profile: Exporteur
Title: Exporteur de metriques
[...]
Port:
  9100/tcp
```

이제 포트 번호 대신 훨씬 읽기 쉬운 프로필 이름으로 규칙을 작성할 수 있습니다.

```bash
sudo ufw allow Exporteur ; sudo ufw allow postgresql ; sudo ufw status
```

```text
To                         Action      From
OpenSSH                    ALLOW       Anywhere
Exporteur                  ALLOW       Anywhere
5432/tcp                   ALLOW       Anywhere
```

이 두 `allow` 명령은 서로 다른 방식으로 동작하며, 출력 결과에서 그 차이가 그대로 드러납니다. `postgresql`은 `/etc/services`를 통해 단 한 번 포트 번호로 변환되는 **서비스** 이름(`grep ^postgresql /etc/services` 실행 시 `postgresql 5432/tcp` 반환)이므로, 상태 출력에는 이름 대신 `5432/tcp`만 남습니다. 반면 `Exporteur`는 **프로필**이므로 파일에서 정의를 다시 참조할 수 있도록 이름이 그대로 유지됩니다. 이 때문에 이미 사용 중인 프로필의 파일을 수정하는 것만으로는 변경이 즉시 적용되지 않습니다.

```bash
sudo sed -i 's|^ports=9100/tcp|ports=9100,9101/tcp|' /etc/ufw/applications.d/atelier-exporter
sudo ufw app update Exporteur
sudo ufw reload
sudo iptables -S ufw-user-input | grep Exporteur
```

```text
Rules updated for profile 'Exporteur'
Skipped reloading firewall
Firewall reloaded
-A ufw-user-input -p tcp -m multiport --dports 9100,9101 -m comment --comment "\'dapp_Exporteur\'" -j ACCEPT
```

`Skipped reloading firewall` 메시지를 놓치지 마세요. `app update`는 규칙 파일만 다시 쓸 뿐 **메모리에서 동작 중인 방화벽은 그대로 둡니다**. 이어서 `ufw reload`를 실행하지 않으면 실제 체인은 계속 9100번 포트만 열어 둔 상태로 남게 됩니다.

### 규칙의 순서가 중요한 이유와 확인 방법

`ufw status numbered`는 각 규칙에 번호를 매겨 출력하며, 이 번호가 바로 실제 평가 순서입니다. 광범위한 허용 규칙 **뒤에** 특정 호스트를 차단하는 규칙을 추가해 보겠습니다.

```bash
sudo ufw deny from 10.10.30.1 to any port 9100 proto tcp comment 'test ordre'
sudo ufw status numbered
```

```text
[ 1] OpenSSH                    ALLOW IN    Anywhere
[ 2] Exporteur                  ALLOW IN    Anywhere
[ 3] 5432/tcp                   ALLOW IN    Anywhere
[ 4] 9100/tcp                   DENY IN     10.10.30.1                 # test ordre
```

규칙이 목록에 올라와 있지만 실제로는 아무 역할도 하지 못합니다. 해당 포트에서 서비스가 수신 대기 중인 상태에서 10.10.30.1 호스트로부터 접속을 시도해 증명해 보겠습니다.

```bash
nc -zv 10.10.30.18 9100 ; sudo iptables -S ufw-user-input
```

```text
Connection to 10.10.30.18 9100 port [tcp/*] succeeded!
-A ufw-user-input -p tcp -m tcp --dport 9100 [...] -j ACCEPT
-A ufw-user-input -s 10.10.30.1/32 -p tcp -m tcp --dport 9100 -j DROP
```

netfilter는 규칙을 위에서 아래로 읽다가 처음 일치하는 판정에서 즉시 멈춥니다. 따라서 프로필의 `ACCEPT` 규칙이 먼저 매칭되어 마지막 줄의 `DROP`에는 도달조차 하지 못합니다. 자신을 포함하는 허용 규칙 뒤에 배치된 차단 규칙은 **결코 적용되지 않습니다**. 정확한 위치에 규칙을 삽입해 이 문제를 해결합니다.

```bash
sudo ufw --force delete 4 ; sudo ufw status numbered
sudo ufw insert 1 deny from 10.10.30.1 to any port 9100 proto tcp comment 'test ordre'
```

```text
Rule inserted
[ 1] 9100/tcp                   DENY IN     10.10.30.1                 # test ordre
[ 2] OpenSSH                    ALLOW IN    Anywhere
[...]
```

이제 동일한 `nc` 명령은 더 이상 통과하지 못합니다. 거부 응답 없이 타임아웃될 때까지 멈춰 있다가 종료 코드 124를 반환하며, 이것이 바로 `DROP`의 전형적인 동작입니다. 두 가지 세부 사항을 기억하세요. 규칙을 하나 삭제할 때마다 뒤의 번호들이 **앞으로 당겨지므로** `delete`를 연속 실행할 때는 중간에 반드시 `status numbered`를 다시 확인해야 합니다. 또한 `ufw delete allow Exporteur`처럼 규칙 내용으로 삭제하는 방식도 지원되며, 스크립트에서는 이쪽이 훨씬 안전합니다.

### 활성화와 영구 적용이 하나로 통합된 구조

`--permanent` 옵션을 매번 챙겨야 하는 firewalld와 비교해 사용성이 뚜렷하게 다른 부분입니다. ufw에서는 `ufw enable` 한 번으로 실시간 활성화와 영구 적용이 동시에 처리됩니다. `/etc/ufw/ufw.conf`에 `ENABLED=yes`가 기록되고, 규칙 자체는 `/etc/ufw/user.rules`(IPv6는 `user6.rules`)에 저장됩니다.

```bash
sudo sed -n '/### RULES ###/,/### END RULES ###/p' /etc/ufw/user.rules
```

```text
### tuple ### deny tcp 9100 0.0.0.0/0 any 10.10.30.1 in comment=74657374206f72647265
-A ufw-user-input -p tcp --dport 9100 -s 10.10.30.1 -j DROP
### tuple ### allow tcp 22 0.0.0.0/0 any 0.0.0.0/0 OpenSSH - in
-A ufw-user-input -p tcp --dport 22 -j ACCEPT -m comment --comment 'dapp_OpenSSH'
```

각 규칙은 이 파일에 두 줄로 기록됩니다. `### tuple ###` 줄은 ufw가 규칙을 다시 읽어 번호를 매길 때 쓰는 형식이고, 바로 다음 줄이 netfilter 규칙으로 변환된 형태입니다. 주석은 16진수로 인코딩되어 저장됩니다(`74657374206f72647265`를 디코딩하면 `test ordre`가 됩니다). 파일 내용만 믿고 끝내지 말고, 시험 채점 방식과 마찬가지로 실제 재부팅으로 검증하세요.

```bash
sudo systemctl reboot   # 재부팅 후 머신이 다시 올라오면 실행:
sudo ufw status numbered ; grep ^ENABLED /etc/ufw/ufw.conf
```

```text
Status: active
[ 1] 9100/tcp                   DENY IN     10.10.30.1                 # test ordre
[ 2] OpenSSH                    ALLOW IN    Anywhere
[...]
ENABLED=yes
```

활성 상태, 규칙 목록, **그리고 순서까지** 1번 위치에 삽입한 규칙을 포함해 그대로 복원되었습니다. `--permanent`도, 별도의 `systemctl enable`도 필요하지 않습니다.

마지막으로 로그에 대해 짚어 보겠습니다. `ufw status verbose`에 `Logging: on (low)`라고 표시되어 있더라도, 실제로 패킷이 한 건이라도 기록되기 전까지는 `/var/log/ufw.log` 파일이 **존재하지 않습니다**. 첫 로그가 발생하는 순간 `/etc/rsyslog.d/20-ufw.conf` 설정을 통해 `rsyslog`가 이 파일을 생성합니다. 닫힌 포트로 접속을 시도하면 파일이 만들어지며 `[UFW BLOCK] ... SRC=10.10.30.1 DST=10.10.30.18 PROTO=TCP DPT=4444 SYN` 같은 줄이 기록됩니다. 다만 이 로그에 무엇이 남는지는 주의해서 봐야 합니다. `low` 수준에서는 **기본 정책**에 의해 차단된 패킷만 기록됩니다. 앞서 9100번 포트에 명시적으로 추가한 차단 규칙은 로그에 흔적을 남기지 않습니다(`DPT=4444`는 4건이 잡히지만 `grep -c DPT=9100`은 `0`을 반환합니다). 즉 `ufw deny`는 조용히 차단하므로, 이 규칙까지 감사 로그로 남겨야 한다면 `sudo ufw logging medium`으로 수준을 높이세요.

### 문제 해결 (트러블슈팅) 및 초기 상태 원복

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `systemctl is-active ufw`는 `active`인데 `ufw status`는 `inactive`로 표시됨 | 서로 다른 개념: `/etc/ufw/ufw.conf`에 `ENABLED=no` 설정됨 | `systemctl start`가 아니라 `sudo ufw enable` 실행 |
| `ufw enable` 직후 SSH 접속이 끊김 | 22번 포트를 허용하지 않은 채 `deny incoming` 정책 적용됨 | 복구 콘솔에서 `sudo ufw disable` 후 규칙 수정 및 재시도 |
| `status` 목록에 있는 `deny` 규칙이 차단하지 못함 | 해당 트래픽을 포괄하는 `allow` 규칙 뒤에 배치됨 | `sudo ufw status numbered` 확인 후 `ufw delete N` 및 `ufw insert 1 ...` 실행 |
| 수정한 애플리케이션 프로필이 반영되지 않음 | `ufw app update`가 파일만 갱신하고 재로드를 생략함 | `sudo ufw reload` 실행 |
| `status`는 정상인데 서비스에 접속되지 않음 | `ufw-*` 체인 앞단에 수동 `iptables` 규칙이 존재함 | `sudo iptables -S INPUT` 확인 및 두 도구 혼용 금지 |
| `/var/log/ufw.log`가 없거나 `iptables -L`에 규칙이 보이지 않음 | 아직 기록된 패킷이 없고, ufw는 전용 체인을 사용함 | 정상 동작이며 `ufw logging medium` 및 `iptables -S ufw-user-input` 사용 |

모든 설정을 원복할 때는 **순서가 결정적으로 중요합니다**. 반드시 SSH 규칙을 삭제하기 **전에** ufw를 먼저 비활성화해야 하며, 절대 그 반대로 실행하지 마세요.

```bash
sudo ufw disable                     # 먼저 방화벽 비활성화: 더 이상 필터링하지 않음
sudo ufw delete allow Exporteur      # 그다음 규칙 삭제
sudo ufw delete allow postgresql
sudo ufw delete deny from 10.10.30.1 to any port 9100 proto tcp
sudo ufw delete allow OpenSSH
sudo rm -f /etc/ufw/applications.d/atelier-exporter
```

규칙을 전체 설명으로 지정해 삭제하면 확인 질문 없이 바로 지워지고, 번호로 삭제하는 `ufw delete N`은 확인을 묻습니다. `ufw reset`은 이 모든 과정을 한꺼번에 처리하지만 SSH 허용 규칙 **역시** 함께 지워 버리므로 반드시 콘솔 앞에서만 사용하고, 직후에 `sudo ufw allow OpenSSH`를 다시 등록하세요. 마지막으로 첫 번째 절의 결과와 비교해 초기 상태로 돌아왔는지 확인합니다.

```bash
sudo ufw status ; sudo ufw show added ; sudo ufw app list ; sudo iptables -S
```

```text
Status: inactive
Added user rules (see 'ufw status' for running firewall):
(None)
Available applications:
  OpenSSH
-P INPUT ACCEPT
-P FORWARD ACCEPT   [...]
```

`disable` 직후에 비교해 보면 한 가지 특징이 보입니다. 규칙이 비워진 `ufw-*` 체인 자체는 다음 재부팅 전까지 **선언된 상태로 남아 있습니다**. 그래서 `sudo iptables -S`를 실행하면 실제 판정 규칙은 하나도 없는데 점프 구문 40여 줄이 출력됩니다. 이때 기준이 되는 것은 세 개의 `ACCEPT` 기본 정책입니다.
