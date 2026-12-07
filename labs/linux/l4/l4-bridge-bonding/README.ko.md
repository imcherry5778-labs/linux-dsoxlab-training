# 실습 — nmcli로 본드 + 브리지 링크 집계

## 핵심 복습

[**본드와 브리지 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/bond-bridge/) (영문)

**본드**(bond)는 이중화 또는 처리량 향상을 위해 여러 링크를 하나의 논리 인터페이스로 묶으며, **브리지**(bridge)는 여러 인터페이스를 동일한 L2 세그먼트에 연결하는 소프트웨어 스위치입니다. 두 기술은 아래쪽에 본드를 두고 그 위에 브리지를 올리는 방식으로 결합할 수 있습니다. `nmcli con add type bond|dummy|bridge` 명령과 `bond.options` 옵션, 그리고 controller/port 쌍으로 전체 구조를 연결하며, 각 연결 프로필은 재부팅 후에도 유지됩니다. 커널 측의 실제 상태는 `/proc/net/bonding/<bond>`와 `/sys/class/net/<bridge>/brif/`에서 확인할 수 있습니다. 반드시 과제에 지정된 전용 인터페이스에서만 작업하고, 관리 인터페이스는 절대 건드리지 마세요.

## 개념 및 실습 강의

아래 예제에서는 테스트용 링크 두 개(`demo0`, `demo1`)로 `agg0` 본드를 구성하고 그 위에 `pont0` 브리지를 올리며, `miimon=200`과 주소 `192.0.2.10/24`를 사용합니다. 실제 챌린지에서는 다른 이름과 다른 값을 요구합니다. 여기서의 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 구성 절차와 원리를 익히는 것입니다. 모든 출력 결과는 `nmcli` 1.56이 설치된 AlmaLinux 10.2 VM(커널 6.12)에서 수집했으며, `192.0.2.0/24`는 문서 작성용으로 예약된 대역이므로 실제 어떤 머신에서도 사용하지 않습니다.

### 먼저 현재 세션을 담당하는 네트워크 카드 확인하기

연계 가이드도 가장 먼저 이 경고로 시작합니다. 현재 접속에 사용 중인 인터페이스를 본드에 편입시키면 본인 세션이 즉시 끊어지며 되돌릴 방법이 없습니다.

```bash
ip route get 1.1.1.1
nmcli -t -f NAME,DEVICE,TYPE con show --active
```

```text
1.1.1.1 via 10.10.30.1 dev eth0 src 10.10.30.14 uid 1001
cloud-init eth0:eth0:802-3-ethernet
```

기본 경로는 `cloud-init eth0` 프로필이 관리하는 `eth0`으로 나갑니다. **이 카드와 이 프로필은 이 강의의 어떤 명령어에도 등장해서는 안 됩니다.**

### 서로 반대 목적을 해결하는 브리지와 본드

명령줄에서 생김새가 비슷해 자주 혼동되지만, 연계 가이드에서는 두 기술이 바라보는 방향으로 명확히 구분합니다.

- **본드**(링크 집계)는 **이중화**(케이블 하나가 끊어지면 다른 케이블이 이어받음) 또는 **처리량** 향상을 위해 여러 물리 링크를 하나의 인터페이스로 합칩니다. 즉 하드웨어가 있는 **아래쪽**을 바라봅니다.
- **브리지**는 **가상 머신**이나 컨테이너에 네트워크 접근을 제공하기 위해 여러 인터페이스를 같은 세그먼트에 두는 **소프트웨어 스위치**입니다. 즉 머신들이 연결되는 **위쪽**을 바라봅니다.

이 둘을 조합하는 구성이 바로 가상화 호스트의 전형적인 아키텍처입니다. 본드의 **모드**는 링크들이 서로 협력하는 방식을 결정하며, 운영 환경에서 가장 중요한 것은 오른쪽 열의 제약 조건입니다.

| 모드 | 동작 방식 | 스위치 측 제약 조건 |
|---|---|---|
| `active-backup` (1) | 링크 하나만 활성, 나머지는 대기 | **없음** |
| `balance-rr` (0) | 패킷 단위 라운드 로빈 분산 | 없음(단, 패킷 순서 뒤바뀜 위험) |
| `802.3ad` (4, LACP) | LACP 협상을 통해 링크 대역폭 합산 | **맞은편 스위치에 LACP 포트 채널 구성 필요** |

### 테스트 링크 두 개를 만들어 집계하기

`dummy` 인터페이스는 커널이 요청 시 생성하는 순수 소프트웨어 네트워크 카드입니다. 실제 카드와 완전히 똑같이 본드에 편입되므로, 관리 링크를 전혀 건드리지 않고도 전체 과정을 시연할 수 있습니다. 의도적으로 `balance-rr` 모드로 시작한 뒤 나중에 모드를 변경해 보겠습니다.

```bash
sudo nmcli con add type bond ifname agg0 con-name demo-agg \
  bond.options "mode=balance-rr,miimon=200" ipv4.method disabled ipv6.method disabled
sudo nmcli con add type dummy ifname demo0 con-name port-a controller demo-agg port-type bond
sudo nmcli con add type dummy ifname demo1 con-name port-b controller demo-agg port-type bond
ip -br link
```

```text
Connection 'demo-agg' (7937f0c0-22bd-49f0-8081-bbf9f68a8395) successfully added.
[... two identical lines for port-a and port-b ...]
agg0     UP        e6:20:b2:04:08:1d <BROADCAST,MULTICAST,MASTER,UP,LOWER_UP>
demo0    UNKNOWN   e6:20:b2:04:08:1d <BROADCAST,NOARP,SLAVE,UP,LOWER_UP>
demo1    UNKNOWN   e6:20:b2:04:08:1d <BROADCAST,NOARP,SLAVE,UP,LOWER_UP>
```

세 인터페이스 모두 본드의 **동일한 MAC 주소**를 공유합니다. 외부에서 보면 카드가 하나뿐인 것처럼 보입니다. `MASTER`와 `SLAVE` 플래그와 함께 이 점이 편입 성공의 신호입니다. 실제 동작 상태는 다음 커널 파일에 기록됩니다.

```bash
cat /proc/net/bonding/agg0
```

```text
Bonding Mode: load balancing (round-robin)
MII Status: up
MII Polling Interval (ms): 200
[...]
Slave Interface: demo0
MII Status: up
Link Failure Count: 0
[... same block for demo1 ...]
```

이 파일이 바로 **진실의 원천**(source of truth)입니다. 실제 적용된 모드, 감시 주기, 소속 링크 목록, 각 링크의 상태가 모두 담겨 있습니다. `miimon`은 커널에 200 ms마다 링크 상태를 점검하도록 지시하며, 이 설정이 없으면 자동 장애 조치가 동작하지 않습니다. 이제 우선 링크를 지정해 `active-backup` 모드로 전환해 보겠습니다.

```bash
sudo nmcli con mod demo-agg bond.options "mode=active-backup,miimon=200,primary=demo0"
grep "Bonding Mode" /proc/net/bonding/agg0     # => load balancing (round-robin)
```

디스크의 프로필에는 분명 `mode=active-backup`이 기록되었지만, 커널은 여전히 라운드 로빈으로 동작하고 있습니다. `nmcli con mod`는 설정을 디스크에 **기록**할 뿐 즉시 적용하지는 않기 때문입니다. 변경을 반영하려면 본드를 다시 활성화해야 하며, 컨트롤러를 재활성화하면 포트가 분리되므로 각 포트도 함께 다시 올려야 합니다.

```bash
sudo nmcli con up demo-agg
sudo nmcli con up port-a && sudo nmcli con up port-b
cat /proc/net/bonding/agg0
```

```text
Connection successfully activated (controller waiting for ports) [...]

Bonding Mode: fault-tolerance (active-backup)
Primary Slave: demo0 (primary_reselect always)
Currently Active Slave: demo0
MII Status: up
[...]
Slave Interface: demo0
MII Status: up
[... same for demo1 ...]
```

`controller waiting for ports` 메시지는 현재 상황을 그대로 설명합니다. 컨트롤러는 올라왔고 포트가 붙기를 기다리는 중이라는 뜻입니다. 소속 포트가 모두 내려간 본드는 `Currently Active Slave: None` 상태로 여기에 머뭅니다.

### 장애 조치 검증과 스위치 없는 LACP의 동작

눈앞에서 직접 장애 조치를 확인해 보지 않은 본드 구성은 검증되지 않은 약속에 불과합니다.

```bash
sudo ip link set demo0 down
grep -E "Currently Active|Slave Interface|MII Status|Link Failure" /proc/net/bonding/agg0
ip -br link show agg0
```

```text
Currently Active Slave: demo1
MII Status: up
Slave Interface: demo0
MII Status: down
Link Failure Count: 1
Slave Interface: demo1
MII Status: up
Link Failure Count: 0
agg0    UP    6e:5b:a7:b8:ac:a2 <BROADCAST,MULTICAST,MASTER,UP,LOWER_UP>
```

여기서 세 가지를 확인하세요. 첫째, 활성 링크가 `demo1`으로 전환되었습니다. 둘째, `demo0`의 `Link Failure Count`가 **1**로 올라갔으며 이 카운터는 다시 내려가지 않습니다. 확인 시점에 모든 링크가 정상이라도 과거에 링크 장애가 있었음을 알려 주는 이력입니다. 셋째, 무엇보다 **본드는 계속 `UP` 상태를 유지**합니다. 상위 계층 입장에서는 아무 일도 일어나지 않은 셈입니다. 이제 링크를 다시 올려 보겠습니다.

```bash
sudo ip link set demo0 up
grep -E "Currently Active|Link Failure Count" /proc/net/bonding/agg0
```

```text
Currently Active Slave: demo0
Link Failure Count: 1
Link Failure Count: 0
```

`demo0`이 `primary`로 선언되어 있으므로 스스로 **다시 활성 역할을 되찾았습니다**. 이 매개변수가 없었다면 본드는 계속 `demo1`에 머물러 있었을 것입니다.

같은 작업을 `802.3ad` 모드(`bond.options "mode=802.3ad,miimon=200"` 설정 후 컨트롤러와 포트 재활성화)로 수행해 보면 흥미로운 결과가 나타납니다. `/proc/net/bonding/agg0`에는 `IEEE 802.3ad Dynamic link aggregation`이라고 표시되지만, 두 링크 모두 `MII Status: down` 상태가 되고 각각 **서로 다른 애그리게이터**(`Aggregator ID: 2`, `Aggregator ID: 3`)에 배치됩니다. 맞은편 스위치에 LACP 포트 채널이 구성되어 있지 않아 아무것도 집계되지 않은 것이며, 앞서 모드 표에서 본 제약 조건 그대로입니다. 교묘한 함정으로 본드 자체는 여전히 `MII Status: up`을 표시합니다. 따라서 그 한 줄만 믿지 말고 항상 하위 포트 상태까지 내려가서 확인하세요. 다음 단계로 넘어가기 전에 다시 `active-backup` 모드로 되돌려 놓습니다.

### 그 위에 브리지 올리기: IP 주소의 위치 이동

먼저 본드에 IP 주소를 부여한 다음 브리지를 생성해 보겠습니다. 브리지의 기본 매개변수도 눈여겨볼 만합니다.

```bash
sudo nmcli con add type bridge ifname pont0 con-name demo-pont ipv4.method disabled ipv6.method disabled
nmcli -f bridge.stp,bridge.forward-delay,bridge.priority con show demo-pont
cat /sys/class/net/pont0/bridge/forward_delay
```

```text
bridge.stp:                             yes
bridge.forward-delay:                   15
bridge.priority:                        32768
1500
```

`stp`는 **기본적으로 활성화**되어 있습니다. 브리지가 네트워크 루프를 탐지하는 *Spanning Tree Protocol*에 참여한다는 뜻입니다. `forward-delay`는 `nmcli` 쪽에서는 15초로, 1/100초 단위로 세는 커널 쪽에서는 `1500`으로 표시됩니다. 단위만 다를 뿐 같은 값입니다. 이제 본드를 브리지 포트로 편입시켜 보겠습니다.

```bash
ip -br addr show agg0
sudo nmcli con mod demo-agg controller demo-pont port-type bridge
sudo nmcli con up demo-agg && sudo nmcli con up port-a && sudo nmcli con up port-b
ip -br addr show agg0
nmcli -f ipv4.method,ipv4.addresses con show demo-agg
```

```text
agg0    UP    192.0.2.10/24
agg0    UP
```

IP 주소가 **사라졌고**, 마지막 명령어는 아무것도 출력하지 않습니다. 연결이 브리지의 포트가 되면 NetworkManager가 해당 연결의 IPv4 설정을 전부 제거하기 때문입니다. 디스크의 프로필 파일을 확인해 봐도 `[ipv4]` 섹션이 비어 있는 `[bridge-port]` 섹션으로 바뀌고 헤더에 `port-type=bridge`가 설정되어 있습니다. 이 주제에서 가장 흔히 놀라는 부분입니다. **포트에는 IP 주소가 없으며, 브리지가 주소를 가집니다.** 따라서 실제 카드에서는 서비스 중단을 막기 위해 운영 IP 주소를 브리지로 옮기는 작업을 한 번에 함께 처리해야 합니다.

```bash
sudo nmcli con mod demo-pont ipv4.method manual ipv4.addresses 192.0.2.10/24
sudo nmcli con up demo-pont
ip -br addr show pont0
bridge link show
```

```text
pont0    DOWN    192.0.2.10/24
14: agg0: <BROADCAST,MULTICAST,MASTER,UP,LOWER_UP> mtu 1500 master pont0 state listening priority 32 cost 100
```

브리지가 주소를 받았지만 **`DOWN` 상태**이고 포트는 `listening`에 머물러 있습니다. 고장 난 것이 아니라 STP가 정상적으로 동작하는 중입니다. 5초 간격으로 상태를 확인해 보면 전체 전환 과정이 드러납니다.

```text
  5s  port: learning     pont0  DOWN  <NO-CARRIER,BROADCAST,MULTICAST,UP>
 15s  port: learning     pont0  DOWN  <NO-CARRIER,BROADCAST,MULTICAST,UP>
 20s  port: forwarding   pont0  UP    <BROADCAST,MULTICAST,UP,LOWER_UP>
```

브리지 포트는 `forwarding`으로 전환되기 전에 각각 `forward-delay` 시간 동안 `listening`과 `learning` 단계를 거칩니다. 즉 브리지가 트래픽을 전혀 전달하지 않는 **약 30초간의 침묵 구간**이 생깁니다. 이 주제에서 "동작하지 않는다"고 오해하는 가장 큰 원인은 너무 일찍 테스트하기 때문입니다. 루프가 발생할 수 없는 환경이라면 `sudo nmcli con mod demo-pont bridge.stp no`를 설정한 뒤 브리지, 컨트롤러, 포트를 재활성화해 이 대기 시간을 없앨 수 있습니다. 그러면 `bridge link show`에 **즉시** `state forwarding`이 나타나고 곧바로 `pont0`이 올라옵니다. 물론 대가도 따릅니다. STP가 꺼진 상태에서 같은 스위치 사이에 경로가 두 개 생기면 세그먼트를 마비시키는 브로드캐스트 스톰이 발생합니다. 외부 연결 링크가 하나뿐인 가상화 호스트에서는 루프가 불가능하므로 STP를 끄는 경우가 흔하지만, 그 외의 환경에서는 켜 두세요. 스택 전체를 최종 점검하면 `ls /sys/class/net/pont0/brif/`에서 `agg0`을 확인할 수 있고, `ip -br link`에서는 네 인터페이스 모두 동일한 MAC 주소를 공유합니다.

### `master`/`slave`와 `controller`/`port`: 바뀐 용어 체계

온라인에 남아 있는 많은 가이드가 여전히 `master <bond> slave-type bond` 표기를 사용하고 있어 혼란을 일으킵니다. `nmcli` 1.56에서는 두 용어 체계가 모두 동작하며 **같은 속성**을 조회합니다.

```bash
nmcli -f connection.master,connection.slave-type,connection.controller,connection.port-type con show port-a
```

```text
connection.master:                      7937f0c0-22bd-49f0-8081-bbf9f68a8395
connection.slave-type:                  bond
connection.controller:                  7937f0c0-22bd-49f0-8081-bbf9f68a8395
connection.port-type:                   bond
```

알아 두면 좋은 세부 사항이 두 가지 있습니다. 첫째, 생성할 때 컨트롤러를 이름으로 지정했더라도 실제로 저장·반환되는 값은 컨트롤러의 **UUID**입니다. 둘째, 어떤 키워드로 입력하든 디스크에 기록되는 파일에는 항상 `controller=`와 `port-type=`이라는 **최신** 표기가 사용됩니다. 매뉴얼에서도 변화 방향을 확인할 수 있습니다. `man nmcli | grep -i "deprecated for ethernet"`을 실행하면 `bond-slave (deprecated for ethernet with controller)`와 `bridge-slave`의 대응 항목이 출력됩니다. 반대로 커널에서 나오는 출력은 모두 기존 용어를 그대로 씁니다. `/proc/net/bonding/`은 `Slave Interface`라 표기하고, `ip -br link`는 `MASTER`와 `SLAVE` 플래그를 표시하며, `bridge link show`는 `master pont0`이라 출력합니다. **`nmcli`는 새 용어를 쓰고, 커널은 예전 용어를 쓴다**는 규칙만 기억하세요. 결국 둘 다 같은 대상을 가리킵니다.

### 실습 환경 원복 및 트러블슈팅

명령어 한 줄로 네 개의 프로필과 관련 파일, 인터페이스를 모두 제거할 수 있습니다.

```bash
sudo nmcli con delete demo-pont demo-agg port-a port-b
nmcli con show ; ip -br link ; ls /proc/net/bonding
```

```text
Connection 'demo-pont' (8da45496-...) successfully deleted.
[... three identical lines ...]
cloud-init eth0  1dd9a779-d327-56e1-8454-c65e2556c12c  ethernet  eth0
lo               5a266d1c-6574-4c58-9d79-067b8f446d10  loopback  lo
eth0     UP        52:54:00:cd:00:13 <BROADCAST,MULTICAST,UP,LOWER_UP>
ls: cannot access '/proc/net/bonding': No such file or directory
```

삭제는 **비동기적**으로 진행됩니다. 명령 직후에는 `ip -br link`에 분리된 `agg0`, `demo0`, `demo1`이 새 MAC 주소와 함께 잠시 남아 있고, `nmcli con show`에도 `DEVICE` 열이 `--`인 프로필이 보일 수 있습니다. 몇 초 지나면 모든 항목이 사라지며, 본드가 하나도 남지 않으면 `/proc/net/bonding` 디렉터리 자체도 사라집니다. 프로필, 인터페이스, 커널 파일의 세 측면에서 모두 정리되었는지 확인하세요.

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| 프로필 모드와 `/proc/net/bonding` 내용이 다름 | `con mod`는 기록만 하고 적용하지 않음 | 컨트롤러를 재활성화한 **다음** 각 포트도 재활성화 |
| `Currently Active Slave: None`, `MII Status: down` | 컨트롤러 재활성화 후 포트를 다시 올리지 않음 | 각 포트에 `nmcli con up <port>` 실행 |
| `802.3ad` 모드에서 포트가 계속 `MII Status: down` | 맞은편 스위치에 LACP 미구성 | `active-backup`으로 전환하거나 포트 채널 구성 |
| 링크가 내려가도 장애 조치가 일어나지 않음 | `bond.options`에 `miimon` 누락 | `miimon=<ms>` 추가 |
| 우선 링크가 복구되어도 역할을 되찾지 못함 | `primary=` 미지정 | `bond.options`에 해당 옵션 추가 |
| 브리지가 `NO-CARRIER`로 계속 `DOWN` | STP 진행 중(`listening`/`learning` 상태) | `forward-delay`의 2배만큼 대기하거나 `bridge.stp no` 설정 |
| 편입한 인터페이스의 IP 주소가 사라짐 | 정상 동작 | 브리지 자체에 IP 주소 설정 |
| 원인을 알 수 없는 이상 동작 | 저널에 정확한 사유가 기록됨 | `sudo journalctl -u NetworkManager -b --no-pager \| tail -50` |

마지막으로 한 가지 습관을 들이세요. 작업을 검증하기 전에는 반드시 `/proc/net/bonding/<bond>`와 `/sys/class/net/<bridge>/brif/`를 다시 확인하세요. 사용자가 의도한 설정이 아니라 커널이 실제로 적용 중인 상태를 보여 주는 유일한 두 곳입니다.
