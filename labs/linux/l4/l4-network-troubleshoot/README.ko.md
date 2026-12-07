# 실습 — 중단된 네트워크 연결 진단

## 핵심 복습

[**네트워크 진단 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/diagnostics/) (영문)

네트워크가 "동작하지 않을 때" 중요한 질문은 어떤 명령어를 실행할지가 아니라 어느 계층에서 장애가 발생했는가입니다. 따라서 링크, 주소, 경로, 이름 해석, 서비스 순서로 차근차근 올라가며 점검합니다. 각 계층에는 전용 명령어(`ip link`, `ip addr`, `ip route get`, `getent hosts`, `ss -tlnp`)와 고유한 증상이 있습니다. 인터페이스가 완벽하게 설정되어 있더라도 비활성 상태일 수 있으므로, 판단 기준은 설정 파일이 아니라 언제나 현재 살아 있는 실시간 상태입니다.

## 개념 및 실습 강의

아래 예제에서는 `203.0.113.0/24` 서브넷과 8080 포트의 HTTP 서버로 구성된 완전한 시연용 네트워크를 네트워크 네임스페이스 안에 직접 구축합니다. 실제 챌린지에서는 다른 인터페이스, 다른 주소, 다른 도구를 다룹니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 증상을 읽는 법을 익히는 것입니다.

진단을 시작하기 전에 현재 머신에 어떤 도구가 설치되어 있는지부터 파악하세요. 이 실습의 AlmaLinux 10 VM에서 확인해 보겠습니다.

```bash
for c in ip ss ping curl getent dig nc traceroute mtr nmap; do
  printf "%-12s %s\n" "$c" "$(command -v $c || echo ABSENT)"
done
```

```text
ip           /usr/sbin/ip
ss           /usr/sbin/ss
[...]
dig          /usr/bin/dig
nc           ABSENT
traceroute   ABSENT
mtr          ABSENT
nmap         ABSENT
```

온라인 연계 가이드에서는 여러 진단 경로의 첫 번째 명령어로 소개하지만, 이 환경에는 `nc`, `traceroute`, `mtr`이 **설치되어 있지 않습니다**. 따라서 이 도구들 없이도 진단할 수 있어야 합니다. `curl`로 TCP 포트를 테스트할 수 있고, **bash** 자체도 `/dev/tcp/<host>/<port>`를 이용해 소켓을 직접 열 수 있습니다. 반대로 `ifconfig`, `netstat`, `route`는 VM 준비 과정에서 설치된 `net-tools` 패키지 덕분에 존재하지만, 이들은 지원 중단 예정인 구식 명령어이므로 `ip`와 `ss`를 사용하세요.

### 일회용 테스트 환경: 네트워크 네임스페이스

현재 접속 중인 머신의 네트워크를 직접 망가뜨리면서 학습할 수는 없습니다. **네트워크 네임스페이스**(`netns`)를 사용하면 자체 인터페이스, 라우팅 테이블, 방화벽 규칙을 갖춘 완전히 격리된 네트워크 스택을 만들 수 있습니다. 케이블의 양 끝처럼 서로 맞물린 가상 인터페이스 쌍인 `veth`로 이 네임스페이스를 호스트에 연결합니다.

```bash
sudo ip netns add banc
sudo ip link add veth-atelier type veth peer name veth-banc
sudo ip link set veth-banc netns banc
sudo ip addr add 203.0.113.1/24 dev veth-atelier
sudo ip link set veth-atelier up
sudo ip netns exec banc ip link set lo up
sudo ip netns exec banc ip link set veth-banc up
sudo ip netns exec banc ip addr add 203.0.113.2/24 dev veth-banc
```

`ip netns exec banc <command>`는 네임스페이스 **내부에서** 명령을 실행합니다. 내부에서 바라보면 호스트의 나머지 네트워크는 존재하지 않습니다.

```bash
sudo ip netns exec banc ip -br addr
# lo               UNKNOWN        127.0.0.1/8 ::1/128
# veth-banc@if4    UP             203.0.113.2/24 fe80::c098:bdff:fecf:9d1a/64
```

`@if4` 표시는 반대편 인터페이스의 인덱스를 알려 주는 유용한 정보입니다. 호스트 측에서 `ip link show veth-atelier`를 실행하면 대칭적으로 `link-netns banc`가 표시됩니다.

### 링크 계층: 무엇보다 먼저 `ip link` 확인하기

링크에는 **두 가지** 상태가 있으며, 가장 먼저 확인해야 할 항목입니다. 관리 상태(`UP` 또는 `DOWN`)는 인터페이스를 활성화했는지 여부를 나타내고, 물리 상태(`LOWER_UP`)는 케이블이 실제로 연결되어 있는지 여부를 나타냅니다. 테스트 환경 안쪽의 케이블 연결을 끊어 보겠습니다.

```bash
sudo ip netns exec banc ip link set veth-banc down
ip -br link show veth-atelier
```

```text
veth-atelier@if3 DOWN           9a:1d:e8:2a:ca:4c <NO-CARRIER,BROADCAST,MULTICAST,UP>
```

출력을 주의 깊게 읽어 보세요. `UP` 플래그는 여전히 남아 있지만(인터페이스는 활성화됨), `LOWER_UP`이 사라지고 `NO-CARRIER`가 나타났습니다. 반대편에 아무것도 연결되어 있지 않다는 뜻입니다. `ip -br addr` 출력은 훨씬 더 혼동하기 쉽습니다. 아무 문제 없는 것처럼 주소가 그대로 표시되기 때문입니다.

```text
veth-atelier@if3 DOWN           203.0.113.1/24 fe80::981d:e8ff:fe2a:ca4c/64
```

주소도 설정되어 있고 경로도 존재하는데 `ping`에는 아무 응답도 오지 않습니다. `veth` 쌍은 케이블이 뽑혔거나 스위치 포트가 꺼진 증상을 정확하게 재현합니다. 링크를 다시 올리면 트래픽이 곧바로 복구됩니다.

```bash
sudo ip netns exec banc ip link set veth-banc up
ip -br link show veth-atelier
# veth-atelier@if3 UP    9a:1d:e8:2a:ca:4c <BROADCAST,MULTICAST,UP,LOWER_UP>
```

이 계층의 진단을 완성하는 명령어가 두 가지 더 있습니다. `ip neigh show dev veth-atelier`는 반대편에서 학습한 MAC 주소(`203.0.113.2 lladdr c2:98:bd:cf:9d:1a STALE`)를 보여 주어 2계층(L2)이 정상 동작함을 증명하고, `ip -s link show <iface>`는 `errors`와 `dropped` 카운터를 보여 주며 이 값들은 0으로 유지되어야 합니다.

### 주소와 경로: `ip route`보다 `ip route get` 사용하기

`ip route`는 전체 라우팅 테이블을 나열하지만, `ip route get <destination>`은 가장 중요한 단 하나의 질문인 "**바로 이** 패킷이 어느 경로로 나가는가?"에 답해 줍니다. 이 차이는 사소한 표현 차이가 아닙니다. 주소는 부여했지만 인터페이스를 아직 활성화하지 않은 시점의 테스트 환경으로 돌아가 확인해 보겠습니다.

```bash
ip route | grep 203 || echo "(aucune route 203.0.113.0/24)"
ip route get 203.0.113.2
```

```text
(aucune route 203.0.113.0/24)
203.0.113.2 via 10.10.30.1 dev eth0 src 10.10.30.12
    cache
```

일반적인 머신에서 마주하는 라우팅 장애의 실제 모습은 바로 이렇습니다. 직접 연결 경로가 없으므로(커널은 인터페이스가 활성화된 뒤에야 연결 경로를 생성합니다) 패킷이 잘못된 인터페이스를 통해 **기본 게이트웨이**로 빠져나가 유실되며, 결국 `curl`은 시간 초과로 끝납니다. 연계 가이드에서는 라우팅 문제 시 `unreachable`이 발생한다고 안내하지만, 기본 경로가 존재하는 환경에서는 `unreachable` 대신 엉뚱한 `dev`가 표시됩니다. 바로 이 한 줄을 읽어 낼 수 있어야 합니다.

인터페이스를 활성화하고 나면 같은 명령어가 올바른 경로를 알려 줍니다.

```text
203.0.113.2 dev veth-atelier src 203.0.113.1
    cache
```

`Network is unreachable` 메시지는 기본 경로를 포함해 목적지를 덮는 경로가 **하나도** 없을 때만 나타납니다. 기본 게이트웨이가 없는 테스트 네임스페이스에서 이를 직접 확인할 수 있습니다.

```bash
sudo ip netns exec banc ip route get 8.8.8.8
# RTNETLINK answers: Network is unreachable
sudo ip netns exec banc ping -c1 -W1 8.8.8.8
# ping: connect: Network is unreachable
```

마지막으로 `ip addr add`나 `ip link set up`으로 적용한 설정은 모두 **메모리에만** 존재하므로 재부팅하면 하나도 남지 않습니다. 영구 설정은 이 배포판 계열에서 NetworkManager가 별도로 관리합니다.

### 이름 해석: `ping`보다 `getent hosts` 사용하기

`ping <name>`으로 이름 해석을 테스트하면 두 가지를 한꺼번에 검사하는 셈이 되어 어느 쪽이 실패했는지 구분할 수 없습니다. 반면 `getent hosts`는 애플리케이션과 똑같은 경로(`/etc/nsswitch.conf` 설정)를 따라 이름 해석 **단독으로** 질의합니다.

```bash
getent hosts serveur-banc.lab ; echo "rc=$?"     # rc=2, 출력 없음
ping -c1 -W1 serveur-banc.lab
# ping: serveur-banc.lab: Name or service not known
curl -sS --connect-timeout 3 http://serveur-banc.lab:8080/
# curl: (6) Could not resolve host: serveur-banc.lab
```

네트워크로 나간 패킷 자체가 없으므로 방화벽을 뒤져 볼 필요가 없습니다. **오직** 이름 해석만 문제라는 사실을 증명하려면, 단일 요청에 한해 호스트 이름과 주소를 직접 매핑해 주는 `curl --resolve`로 이름 해석 단계를 우회해 보세요.

```bash
curl -sS --resolve serveur-banc.lab:8080:203.0.113.2 http://serveur-banc.lab:8080/
# page de test
```

서비스가 완벽하게 응답하므로 장애 원인이 이름 해석에 있음이 확실해졌습니다. 여기서 알아 두어야 할 함정이 두 가지 있습니다. 첫째, **`dig`는 `/etc/hosts`를 보지 않습니다**. 애플리케이션은 NSS를 거치지만 `dig`는 DNS 서버에 직접 질의합니다. 이 VM에서도 같은 이름에 대해 두 도구가 서로 다른 답을 내놓습니다.

```bash
getent hosts atelier.lab      # ::1        atelier.lab atelier.lab
dig +short atelier.lab        # 10.10.30.12
```

따라서 `dig`가 성공했다고 해서 애플리케이션도 같은 결과를 본다는 보장은 없습니다. 둘째, `dig +short`는 **NXDOMAIN이 발생해도 종료 코드 0을** 반환하고 출력만 비워 두는 반면, `getent hosts`는 2를 반환합니다. 스크립트에서 판별할 때는 `getent`를 사용하고, `dig`는 응답 헤더와 질의 대상 리졸버를 확인하는 용도로 활용하세요.

```bash
dig serveur-banc.lab | grep -E "^;; ->>HEADER|^;; SERVER"
# ;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 33212
# ;; SERVER: 10.10.30.1#53(10.10.30.1) (UDP)
```

이 리졸버는 `/etc/resolv.conf`에서 온 것입니다(여기서는 NetworkManager가 작성한 `nameserver 10.10.30.1`). 자주 언급되는 `resolvectl status` 명령도 주의하세요. 이 VM에서는 `systemd-resolved` 서비스가 **비활성 상태**이므로 명령이 `Failed to get global data: The name is not activatable` 오류로 실패합니다.

### 서비스 계층: 누가 수신 대기하고 누가 필터링하는가

마지막 계층은 원격 서비스입니다. `ss -tlnp`는 수신 대기 중인 소켓 목록을 보여 줍니다(`-t` TCP, `-l` 수신 대기, `-n` 이름 해석 생략, `-p` 프로세스 표시).

```bash
sudo ip netns exec banc ss -tlnp
```

```text
State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process
LISTEN 0      5        203.0.113.2:8080      0.0.0.0:*    users:(("python3",pid=3208,fd=3))
LISTEN 0      5          127.0.0.1:8081      0.0.0.0:*    users:(("python3",pid=3462,fd=3))
```

포트 번호뿐만 아니라 **Local Address** 열도 반드시 읽어야 합니다. 8081 포트 서비스는 `127.0.0.1`에서만 수신 대기하고 있습니다. `systemctl`에서는 멀쩡히 실행 중으로 나오지만 로컬 요청만 받고 외부 네트워크에서 들어오는 연결은 모두 거부합니다. 또한 `sudo` 없이 실행하면 `ss`가 소켓 목록은 보여 주지만 `Process` 열은 비어 있습니다.

`nc`가 없는 환경에서 포트를 테스트하는 방법은 두 가지입니다. 먼저 `bash`를 이용하면 가공되지 않은 원시 오류 메시지를 바로 얻을 수 있습니다.

```bash
timeout 3 bash -c "echo > /dev/tcp/203.0.113.2/9090"
# bash: connect: Connection refused
```

다음은 `curl`이지만 반드시 `-v` 옵션을 붙여야 합니다. 버전 8부터 요약 메시지가 실제 원인을 의미 없는 "Could not connect to server" 문구 뒤에 가려 버리기 때문입니다.

```bash
curl -v --connect-timeout 3 http://203.0.113.2:9090/ 2>&1 | grep "^\*"
```

```text
[...]
* connect to 203.0.113.2 port 9090 from 203.0.113.1 port 54814 failed: Connection refused
* Failed to connect to 203.0.113.2 port 9090 after 0 ms: Could not connect to server
```

이제 필터링을 걸어 보겠습니다. 네임스페이스는 **자체적인** `nftables` 규칙을 가지므로 아래 작업은 호스트에 전혀 영향을 주지 않습니다. 호스트 측에서 `nft list tables`를 실행해도 `inet firewalld` 테이블만 보입니다.

```bash
sudo ip netns exec banc nft add table inet filtre
sudo ip netns exec banc nft add chain inet filtre entree \
  "{ type filter hook input priority 0; policy accept; }"
sudo ip netns exec banc nft add rule inet filtre entree tcp dport 8080 drop
time curl -sS --connect-timeout 5 http://203.0.113.2:8080/
```

```text
curl: (28) Connection timed out after 5002 milliseconds
real	0m5.009s
```

같은 포트, 같은 서비스인데 메시지가 완전히 달라졌습니다. 위에서는 `Connection refused`였지만 여기서는 **시간 초과**(timeout)가 발생합니다. 거부(refused)는 상대방이 응답을 돌려줬다는 뜻이므로 호스트까지는 도달했으나 그 포트에서 수신 대기 중인 서비스가 없는 것입니다. 반면 시간 초과는 완전한 침묵이므로 중간 어딘가에서 패킷을 폐기하고 있습니다. 네 가지 오류 메시지 가운데 필터링을 가리키는 것은 오직 시간 초과뿐입니다.

### 네 가지 메시지와 네 가지 장애 유형, 그리고 `ping`의 함정

각 계층에는 고유한 오류 메시지가 있습니다. 이를 구분할 줄 알면 처음부터 전부 다시 확인하지 않고 곧바로 원인을 확인하는 명령어로 넘어갈 수 있습니다.

| 메시지 | 증명하는 사실 | 확인할 대상 |
|---|---|---|
| `Name or service not known`, `Could not resolve host` | 패킷이 전혀 나가지 않음, 이름 해석 실패 | `getent hosts`, `/etc/resolv.conf`, `dig` |
| `Network is unreachable` | 목적지를 덮는 경로가 없음 | `ip route get <ip>`, `ip route show default` |
| `Connection refused` | 호스트는 응답했으나 해당 포트에 수신 대기 프로세스 없음 | 원격 머신에서 `ss -tlnp` |
| 시간 초과(timeout) | 패킷은 나갔으나 응답이 돌아오지 않음: 필터링 | 양측 방화벽, 반환 경로 |

마지막으로 `ping`이 첫 번째 테스트로 부적절한 두 가지 이유를 짚고 넘어가겠습니다. 방금 보았듯 이름 해석과 도달 가능성을 한데 섞어 버리고, 게다가 대상 서비스가 사용하지도 않는 ICMP 프로토콜을 테스트합니다. 두 가지 오류 모두 테스트 환경에서 직접 증명할 수 있습니다. 8080 포트를 차단한 상태에서 `ping`을 날려 보면 서비스에는 전혀 접속할 수 없는데도 안심되는 정상 결과를 보여 줍니다.

```text
2 packets transmitted, 2 received, 0% packet loss, time 1006ms
```

반대로 ICMP만 차단해 보겠습니다.

```bash
sudo ip netns exec banc nft flush chain inet filtre entree
sudo ip netns exec banc nft add rule inet filtre entree ip protocol icmp drop
ping -c2 -W1 203.0.113.2 | tail -2
# 2 packets transmitted, 0 received, 100% packet loss, time 1033ms
curl -sS --connect-timeout 3 -o /dev/null -w "code=%{http_code}\n" http://203.0.113.2:8080/
# code=200
```

`ping`은 100% 실패하지만 서비스는 `200`으로 정상 응답합니다. 따라서 `ping` 응답이 없다고 해서 "머신이 꺼졌다"고 단정 짓는 것은 편법이 아니라 명백한 추론 오류입니다. 항상 실제로 사용하는 포트를 직접 테스트하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `ip -br link`에 `NO-CARRIER`와 `UP`이 함께 표시됨 | 인터페이스는 활성화되어 있으나 반대편에 연결된 대상 없음 |
| `ip addr`에 주소가 보이는데 통신이 전혀 되지 않음 | 링크 상태를 확인할 것: 링크가 죽어도 주소는 그대로 남음 |
| `ip route get`이 예상과 다른 `dev`를 가리킴 | 직접 연결 경로가 없어 패킷이 기본 경로로 빠져나감 |
| `Network is unreachable` | 기본 경로를 포함해 목적지를 덮는 경로가 없음 |
| `Name or service not known` | 이름 해석 실패로 패킷 미전송: `/etc/resolv.conf` 확인 |
| `dig`는 응답하는데 애플리케이션은 실패함 | `dig`는 `/etc/hosts`를 무시하므로 `getent hosts`와 비교 필요 |
| `Connection refused` | 수신 대기 중인 프로세스 없음: `ss -tlnp`로 바인딩 주소(`127.0.0.1` 여부 등) 확인 |
| 특정 포트에서 깔끔하게 시간 초과 발생 | 필터링: 로컬 방화벽, 원격 방화벽 또는 반환 경로 점검 |
| `ping`은 무응답인데 서비스에는 접속 가능 | ICMP가 필터링됨: `ping` 하나만으로 단정 금지 |
| `resolvectl`이 `not activatable` 오류로 실패 | 이 환경에서는 `systemd-resolved`가 비활성 상태이므로 `/etc/resolv.conf` 확인 |
| 재부팅 시 설정이 사라짐 | `ip addr add`는 영구 저장되지 않으므로 NetworkManager를 통해 설정 필요 |

테스트 환경을 해체할 때는 먼저 내부에서 실행 중인 프로세스를 종료한 뒤 네임스페이스를 삭제하세요. `veth` 쌍은 한쪽 끝이 사라지면 반대편도 함께 사라집니다.

```bash
sudo ip netns pids banc         # 네임스페이스 안에 살아 있는 프로세스 확인
sudo kill <pid> ...             # 프로세스 종료
sudo ip netns del banc
ip netns list                   # 출력 없음
ip -br link                     # veth-atelier가 사라짐
```

이 순서는 형식적인 절차가 아닙니다. 서버 프로세스가 아직 실행 중인 상태에서 `ip netns del banc`를 실행하면 `ip netns list` 목록은 비워지더라도 `veth-atelier`는 여전히 `UP` 상태로 남아 있습니다. 네임스페이스를 점유하는 프로세스가 하나라도 살아 있으면 이름이 삭제된 뒤에도 네임스페이스 자체는 유지되기 때문입니다. 따라서 정리 여부는 `ip netns list`가 아니라 `ip -br link`로 확인하세요.
