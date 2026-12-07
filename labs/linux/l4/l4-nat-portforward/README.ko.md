# 실습 — nftables로 영구 NAT 포트 포워딩 구성

## 핵심 복습

[**NAT 및 포트 포워딩 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/nat-port-forwarding/) (영문)

트래픽을 전달하려면 `net.ipv4.ip_forward = 1` 설정이 필요하며(`/etc/sysctl.d/`에 영구 저장), 실제 변환 작업은 nftables가 수행합니다. `nat` 테이블에 `prerouting` 체인(`dnat` = 포트 포워딩)과 `postrouting` 체인(`masquerade` = SNAT)을 구성합니다. RHEL 계열에서는 `/etc/sysconfig/nftables.conf`(사용자 `.nft` 파일을 `include`)와 활성화(enabled)된 `nftables` 서비스를 통해 재부팅 후에도 설정이 유지됩니다.

## 개념 및 실습 강의

아래 예제에서는 가상의 두 네트워크 사이에 시연용 게이트웨이를 구성하며, 고유의 포트와 주소를 사용합니다. 실제 챌린지에서는 다른 포트와 주소를 요구합니다. 핵심은 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 검증 방법을 익히는 것입니다. 이하의 모든 출력 결과는 AlmaLinux 10에서 직접 실행해 얻은 것입니다.

### NAT의 두 가지 방향

NAT는 게이트웨이를 통과하는 패킷의 주소를 다시 쓰며, nftables는 이를 서로 다른 두 체인에서 처리합니다.

- **`prerouting`** (수신): 패킷이 도착하자마자 **목적지** 주소를 다시 씁니다. 이것이 포트 포워딩에 쓰이는 **DNAT**입니다.
- **`postrouting`** (송신): 패킷을 내보내기 직전에 **출발지** 주소를 다시 씁니다. 이것이 **SNAT**이며, 송신 인터페이스의 주소를 자동으로 사용하는 형태가 **masquerade**입니다.

연계 가이드의 공식을 기억하세요: **들어올 때는 DNAT, 나갈 때는 masquerade**입니다. 그리고 검증 방법도 함께 기억하세요. 포트 포워딩은 규칙을 눈으로 읽어서 확인하는 것이 아니라, 규칙이 있을 때와 없을 때 두 차례 측정해서 증명해야 합니다.

### 테스트 환경 구성: 두 번째 머신 없이 두 네트워크 만들기

포트 포워딩을 증명하려면 외부에서 접속하는 클라이언트와 도달할 서비스가 모두 필요합니다. **네트워크 네임스페이스**(`ip netns`)를 사용하면 머신 한 대에서 양쪽을 모두 만들 수 있습니다. 각 네임스페이스는 독립된 네트워크 스택, 인터페이스, 라우팅 테이블을 가지며, `veth` 쌍이 케이블처럼 이들을 호스트와 연결합니다.

```bash
for ns in client backend; do sudo ip netns add demo-$ns; done
sudo ip link add to-client  type veth peer name eth-c
sudo ip link add to-backend type veth peer name eth-b
sudo ip link set eth-c netns demo-client
sudo ip link set eth-b netns demo-backend

# 호스트 측: 게이트웨이가 양쪽 네트워크에 각각 인터페이스를 둠
sudo ip addr add 198.51.100.1/24 dev to-client  && sudo ip link set to-client up
sudo ip addr add 203.0.113.1/24  dev to-backend && sudo ip link set to-backend up

# 클라이언트: 호스트를 기본 경로로 설정
sudo ip netns exec demo-client ip addr add 198.51.100.2/24 dev eth-c
sudo ip netns exec demo-client ip link set eth-c up
sudo ip netns exec demo-client ip route add default via 198.51.100.1

# 백엔드: 의도적으로 기본 경로를 설정하지 않음 (뒤에서 설명)
sudo ip netns exec demo-backend ip addr add 203.0.113.2/24 dev eth-b
sudo ip netns exec demo-backend ip link set eth-b up
```

마지막으로 상위 포트 `18443`에서 동작하는 두 개의 서비스를 띄웁니다. 하나는 호스트에, 다른 하나는 백엔드에 두고, 각 서비스가 어느 쪽에서 응답했는지 알 수 있는 페이지를 반환하도록 구성합니다.

```bash
sudo mkdir -p /tmp/demo-local /tmp/demo-distant
echo SERVEUR-LOCAL-PORT-18443   | sudo tee /tmp/demo-local/index.html
echo SERVEUR-DISTANT-PORT-18443 | sudo tee /tmp/demo-distant/index.html
sudo sh -c 'cd /tmp/demo-local && setsid python3 -m http.server 18443 &'
sudo sh -c 'cd /tmp/demo-distant && setsid ip netns exec demo-backend \
  python3 -m http.server 18443 >/tmp/demo-distant.log 2>&1 &'
```

### 로컬 서비스로 포트 포워딩하기

첫 번째 사례는 진입 포트와 서비스가 **같은** 머신에 있는 경우입니다. `18443` 포트에서 수신 중인 서비스를 `9443` 포트로 노출해 보겠습니다.

측정 1: 규칙이 없는 상태에서 시도합니다.

```bash
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
curl: (7) Failed to connect to 198.51.100.1 port 9443 after 0 ms: Could not connect to server
```

이제 테이블, 체인, 규칙을 추가합니다.

```bash
sudo nft add table ip demo-nat
sudo nft add chain ip demo-nat prerouting '{ type nat hook prerouting priority dstnat ; }'
sudo nft add rule  ip demo-nat prerouting iifname "to-client" tcp dport 9443 dnat to 198.51.100.1:18443
sudo nft list table ip demo-nat
```

```text
table ip demo-nat {
	chain prerouting {
		type nat hook prerouting priority dstnat; policy accept;
		iifname "to-client" tcp dport 9443 dnat to 198.51.100.1:18443
	}
}
```

측정 2: 포워딩 상태를 먼저 확인한 뒤 동일한 `curl`을 실행합니다.

```bash
sysctl net.ipv4.ip_forward
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
net.ipv4.ip_forward = 0
SERVEUR-LOCAL-PORT-18443
```

**이 `0`을 꼭 기억하세요.** 로컬 서비스로의 포트 포워딩에는 라우팅이 필요하지 않습니다. 패킷이 들어온 뒤 목적지가 머신 자신의 주소로 바뀌어 로컬로 전달될 뿐, 다른 네트워크로 통과하지 않기 때문입니다.

측정 3: 다른 설정은 건드리지 않고 규칙만 제거합니다.

```bash
sudo nft flush chain ip demo-nat prerouting
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
curl: (7) Failed to connect to 198.51.100.1 port 9443 after 0 ms: Could not connect to server
```

세 차례의 측정에서 바뀐 변수는 오직 규칙 하나뿐입니다. 이로써 동작 원리가 증명되었습니다.

### 다른 머신으로 포워딩하기: 라우팅이 필수가 되는 지점

두 번째 사례는 실제 게이트웨이 구성입니다. 서비스가 **다른** 머신에 있으며, 바뀐 것은 `dnat`의 대상 주소뿐입니다.

```bash
sudo nft add rule ip demo-nat prerouting iifname "to-client" tcp dport 9443 dnat to 203.0.113.2:18443
sysctl net.ipv4.ip_forward
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
net.ipv4.ip_forward = 0
curl: (28) Connection timed out after 5003 milliseconds
```

증상이 달라진 점에 주목하세요. `(7)`이 `(28)`로 바뀌었습니다. 즉시 거부된다는 것은 "수신 중인 서비스가 없다"는 뜻이지만, **시간 초과**(timeout)는 패킷이 어딘가로 전달되었는데 아무 응답도 돌아오지 않았다는 뜻입니다. 여기서는 라우팅이 꺼져 있어 패킷이 폐기되었습니다.

```bash
sudo sysctl -w net.ipv4.ip_forward=1
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
net.ipv4.ip_forward = 1
curl: (28) Connection timed out after 5002 milliseconds
```

여전히 실패하지만 이제는 원인이 다릅니다. `conntrack`이 그 이유를 보여 줍니다.

```bash
sudo conntrack -L | grep dport=9443
```

```text
tcp 6 114 SYN_SENT src=198.51.100.2 dst=198.51.100.1 sport=59474 dport=9443 [UNREPLIED] src=203.0.113.2 dst=198.51.100.2 sport=18443 dport=59474
```

**두 개의 튜플**을 읽어 보세요. 첫 번째는 클라이언트 쪽에서 바라본 연결이고, 두 번째는 커널이 기다리는 반환 트래픽입니다. 즉 `203.0.113.2:18443`에서 `198.51.100.2`로 돌아와야 하는데, `[UNREPLIED]` 표시는 그 반환 패킷이 끝내 도착하지 않았음을 의미합니다. DNAT는 정상 동작했고 패킷도 라우팅되었지만, **응답**이 돌아오지 않고 있습니다.

### MASQUERADE: 응답 패킷을 되돌아오게 만들기

백엔드가 왜 응답하지 않을까요? 백엔드의 라우팅 테이블을 확인해 보면 답이 나옵니다.

```text
203.0.113.0/24 dev eth-b proto kernel scope link src 203.0.113.2
```

백엔드는 자신이 속한 네트워크만 알고 있습니다. 그런데 수신한 패킷의 출발지가 `src=198.51.100.2`이므로 도달할 경로가 전혀 없습니다. 연계 가이드에서 지적한 함정이 바로 이것입니다. 클라이언트로 되돌아가는 경로가 없으면 주소 변환이 중간에서 끊깁니다. 해결책은 두 가지입니다. 백엔드에 게이트웨이를 향하는 기본 경로를 추가하거나, 백엔드가 직결된 이웃 호스트와 통신한다고 여기도록 출발지 주소를 숨기는 것입니다. 두 번째가 NAT 방식입니다.

```bash
sudo nft add chain ip demo-nat postrouting '{ type nat hook postrouting priority srcnat ; }'
sudo nft add rule  ip demo-nat postrouting ip daddr 203.0.113.2 oifname "to-backend" masquerade
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
SERVEUR-DISTANT-PORT-18443
```

원격 서버의 로그(`/tmp/demo-distant.log`)를 보면 누가 접속했는지 확인할 수 있습니다.

```text
203.0.113.1 - - [22/Jul/2026 16:42:35] "GET / HTTP/1.1" 200 -
```

`203.0.113.1`은 클라이언트가 아니라 게이트웨이 주소입니다. 출발지가 정상적으로 마스커레이드되었습니다. 이제 `conntrack` 한 줄에 **두 가지** 주소 재작성이 모두 기록됩니다.

```text
tcp 6 119 TIME_WAIT src=198.51.100.2 dst=198.51.100.1 sport=37046 dport=9443 src=203.0.113.2 dst=203.0.113.1 sport=18443 dport=37046 [ASSURED]
```

목적지 주소가 바뀌었고(`198.51.100.1:9443`이 `203.0.113.2:18443`으로), 출발지 주소도 바뀌었습니다(`198.51.100.2`가 `203.0.113.1`로). `conntrack`은 내가 작성했다고 생각하는 규칙이 아니라 커널이 실제로 수행하는 동작을 보여 주므로 NAT 진단의 최우선 도구입니다.

### 모든 설정을 영구적으로 유지하기

지금까지 메모리에 적용한 설정은 두 가지이며, **둘 다 재부팅하면 사라집니다**.

**라우팅 설정.** `sysctl -w`는 재부팅 후 유지되지 않으므로 `/etc/sysctl.d/` 아래에 파일을 작성해야 합니다.

```bash
echo "net.ipv4.ip_forward = 1" | sudo tee /etc/sysctl.d/98-demo-routeur.conf
sudo sysctl --system
```

```text
* Applying /etc/sysctl.d/98-demo-routeur.conf ...
* Applying /etc/sysctl.d/99-sysctl.conf ...
```

`sysctl --system`은 부팅 시 실행되는 동작을 그대로 재현하므로 재부팅 없이도 설정 파일을 검증할 수 있습니다.

> **알아 두어야 할 함정.** 설정 파일을 삭제해도 이전 값이 자동으로 복원되지 않습니다. 실제로 파일을 `rm`으로 지운 뒤 `sysctl -n net.ipv4.ip_forward`를 확인해도 여전히 `1`을 반환합니다. 설정 파일은 현재 값이 아니라 **부팅 시** 적용할 값을 결정하기 때문입니다. 실제로 이전 값으로 되돌리려면 `sudo sysctl -w net.ipv4.ip_forward=0`으로 직접 설정해야 합니다.

**규칙 집합(ruleset).** 테이블을 파일로 저장한 뒤 재부팅을 시뮬레이션하여 이 파일만으로 규칙이 온전히 복원되는지 증명해 보겠습니다.

```bash
sudo sh -c 'nft list table ip demo-nat > /etc/nftables/demo-nat.nft'
sudo nft delete table ip demo-nat          # 재부팅 시와 동일: 모든 규칙이 사라짐
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
sudo nft -f /etc/nftables/demo-nat.nft     # 부팅 시 서비스가 수행할 동작
sudo ip netns exec demo-client curl -sS --max-time 5 http://198.51.100.1:9443/
```

```text
curl: (7) Failed to connect to 198.51.100.1 port 9443 after 0 ms: Could not connect to server
SERVEUR-DISTANT-PORT-18443
```

남은 작업은 부팅 시 이 파일이 자동으로 로드되도록 만드는 것이며, 이는 `nftables` 서비스의 역할입니다. **서비스가 어떤 경로를 읽는지 추측하지 말고 유닛 정의에서 직접 확인하세요.**

```bash
systemctl cat nftables | grep ExecStart
```

```text
ExecStart=/sbin/nft -f /etc/sysconfig/nftables.conf
```

> **연계 가이드와의 차이점.** 연계 가이드에서는 Debian 관례에 따라 `nft list ruleset > /etc/nftables.conf`를 사용합니다. 하지만 이 AlmaLinux 10 환경에서는 `/etc/nftables.conf` 파일이 **존재하지 않으며**(`ls` 실행 시 "No such file or directory" 반환), 서비스는 `/etc/sysconfig/nftables.conf`를 읽습니다. 여기서 가이드를 문자 그대로 따라 하면 아무도 로드하지 않는 파일만 만들어 두고 영구 저장되었다고 착각하게 됩니다. 위의 `systemctl cat` 확인 습관은 어떤 배포판에서든 확실한 안전장치가 됩니다.

이 파일은 두 가지 방식을 모두 허용합니다. 규칙을 파일 안에 직접 작성하거나, 별도의 `.nft` 파일을 가리키는 `include` 지시문을 추가하는 방식입니다. 두 번째 방식을 사용하면 배포판 기본 설정과 사용자 규칙을 깔끔하게 분리할 수 있습니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| 즉시 `curl: (7)` 발생 | 일치하는 규칙 없음 | `nft list table ip <table>` |
| `curl: (28)` 시간 초과 발생 | 패킷이 나갔지만 응답이 돌아오지 않음 | `conntrack -L`에서 `[UNREPLIED]` 확인 |
| 로컬 DNAT 실패 | 잘못된 `iifname` 또는 포트 지정 | 아래처럼 `counter` 추가 |
| 원격 DNAT가 동작하지 않음 | 라우팅(포워딩) 비활성화 | `sysctl net.ipv4.ip_forward` 값이 `1`인지 확인 |
| 백엔드가 응답하지 않음 | 클라이언트로 가는 반환 경로 없음 | `postrouting`에 `masquerade` 추가 또는 백엔드에 기본 경로 설정 |
| 재부팅 시 모든 규칙이 사라짐 | 규칙 집합 영구 저장 누락 | `systemctl cat nftables`로 로드되는 설정 파일 확인 |

아무것도 동작하지 않을 때 가장 중요한 단 하나의 질문, 즉 "패킷이 실제로 이 규칙을 거치기는 하는가?"에 답해 주는 것이 바로 **카운터**(counter)입니다.

```bash
sudo nft add rule ip demo-nat prerouting iifname "to-client" tcp dport 9443 counter dnat to 203.0.113.2:18443
sudo nft list chain ip demo-nat prerouting
```

```text
iifname "to-client" tcp dport 9443 counter packets 1 bytes 60 dnat to 203.0.113.2:18443
```

카운터가 0이라면 NAT 문제는 즉시 배제할 수 있습니다. 패킷이 규칙까지 도달하지 못한 것이므로 인터페이스, 포트 또는 앞단의 라우팅을 점검하세요.

AlmaLinux에서는 **firewalld도 자체 테이블을 사용하며** 사용자가 만든 테이블과 공존합니다. 실행 순서는 체인의 우선순위(priority)로 결정됩니다.

```bash
sudo nft list ruleset | grep "hook prerouting priority dstnat"
```

```text
		type nat hook prerouting priority dstnat + 10; policy accept;
		type nat hook prerouting priority dstnat; policy accept;
```

첫 번째가 firewalld의 체인이고, 두 번째가 사용자가 생성한 체인입니다. 우선순위 값이 낮을수록 먼저 호출되므로 여기서는 사용자 체인이 먼저 실행됩니다.

> **서비스 제어 시 주의 사항.** `systemctl cat nftables`를 보면 `ExecStop=/sbin/nft flush ruleset`도 정의되어 있습니다. 즉 `nftables` 서비스를 중지하면 다른 방화벽의 테이블을 포함한 **전체** 규칙 집합이 비워집니다. 현재 SSH 세션이 유지되고 있는 머신에서는 다시 로드하는 테스트를 할 때 서비스 재시작 대신 `nft -f <file>` 명령을 사용하세요.

마지막으로 테스트 환경을 정리합니다. 네임스페이스를 삭제하면 그 안에 속한 `veth` 인터페이스와 실행 중인 프로세스도 함께 정리됩니다.

```bash
sudo nft delete table ip demo-nat
sudo ip netns delete demo-client && sudo ip netns delete demo-backend
sudo sysctl -w net.ipv4.ip_forward=0
```
