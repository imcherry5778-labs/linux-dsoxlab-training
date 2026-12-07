# 실습 — NetworkManager로 영구 정적 IPv4 구성

## 핵심 복습

[**NetworkManager 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/networkmanager/) (영문)

RHEL 계열에서는 `NetworkManager`가 네트워크 인터페이스를 관리합니다. `nmcli con add`로 연결 프로필을 생성하고, `ipv4.method manual`과 `ipv4.addresses`로 정적 주소를 설정합니다. 프로필이 `/etc/NetworkManager/system-connections/`에 저장되므로 재부팅 후에도 유지됩니다. 반면 `ip addr add`로 부여한 주소는 휘발성입니다.

반드시 과제 안내에 명시된 전용 인터페이스에서만 작업하고, 관리 인터페이스는 절대 건드리지 마세요.

## 개념 및 실습 강의

아래 예제에서는 테스트 인터페이스 `demo0`, 연결 이름 `demo-static`, 주소 `198.51.100.20/24`를 사용합니다. 실제 챌린지에서는 다른 인터페이스, 다른 연결 이름, 다른 주소를 요구합니다. 핵심은 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 출력 결과는 `nmcli` 1.56이 설치된 AlmaLinux 10 VM에서 얻은 것이며, `198.51.100.0/24`는 문서화 전용으로 예약된 대역이므로 실제 머신에서는 사용하지 않는 주소입니다.

### 먼저 세션을 유지하는 연결 파악하기

원격 머신에서 설정을 변경하기 전에 가장 먼저 입력해야 할 명령어입니다. 현재 트래픽이 어떤 인터페이스를 통해 나가는지, 따라서 어떤 인터페이스를 절대 건드리면 안 되는지 알려 줍니다.

```bash
ip route get 1.1.1.1
nmcli -t -f NAME,DEVICE,STATE con show --active
```

```text
1.1.1.1 via 10.10.30.1 dev eth0 src 10.10.30.12 uid 1001
    cache
cloud-init eth0:eth0:activated
lo:lo:activated
```

기본 경로는 `eth0`로 나가며, `eth0`는 `cloud-init eth0`라는 연결이 제어하고 있습니다. **이 프로필은 절대 건드리지 마세요.** 잘못된 `nmcli con mod`에 이어 `nmcli con up`을 실행하는 순간 접속이 즉시 끊기며, 연계 가이드에서도 명확히 경고하듯 콘솔 접근 없이는 어떤 명령으로도 되돌릴 수 없습니다. 이 강의 전체를 실습용으로 별도 생성한 인터페이스에서 진행하는 이유가 바로 여기에 있습니다.

### `ip addr add`로는 해결되지 않는 것

커널이 요청 시 즉시 생성해 주는 순수 소프트웨어 네트워크 카드인 `dummy` 유형의 테스트 인터페이스를 만들고 수동으로 주소를 부여해 보겠습니다.

```bash
sudo ip link add demo0 type dummy
sudo ip link set demo0 up
sudo ip addr add 198.51.100.20/24 dev demo0
ip -4 addr show demo0
```

```text
5: demo0: <BROADCAST,NOARP,UP,LOWER_UP> mtu 1500 [...] state UNKNOWN
    inet 198.51.100.20/24 scope global demo0
```

주소도 들어갔고 카드 상태도 `UP`이니 겉보기에는 작업이 끝난 것처럼 보입니다. 이제 NetworkManager가 이 인터페이스를 어떻게 인식하는지 살펴보겠습니다.

```bash
nmcli device status
nmcli -f NAME,FILENAME con show
```

```text
DEVICE  TYPE      STATE                    CONNECTION
demo0   dummy     connecting (externally)  demo0
NAME             FILENAME
cloud-init eth0  /etc/NetworkManager/system-connections/cloud-init-eth0.nmconnection
demo0            /run/NetworkManager/system-connections/demo0.nmconnection
```

여기에 "아무 일도 안 일어나는 것"보다 훨씬 교묘한 함정이 숨어 있습니다. 데몬이 인터페이스를 **임시로 편입**(adopted)해 같은 이름의 연결을 자동으로 만들어 낸 것입니다. `nmcli con show`만 대충 훑어보면 정상적인 프로필이 만들어진 것처럼 착각하기 쉽습니다. 하지만 `FILENAME` 열을 보면 진실이 드러납니다. 이 프로필은 `/etc`가 아니라 **`/run` 아래에** 존재합니다.

```bash
findmnt -no TARGET,FSTYPE /run
```

```text
/run tmpfs
```

`/run`은 RAM 위의 파일 시스템인 `tmpfs`로, 부팅할 때마다 비어 있는 상태로 다시 생성됩니다. 따라서 이 프로필은 주소와 마찬가지로 재부팅 시 사라집니다. **`FILENAME`을 꼭 확인하세요.** `/etc`는 영구적, `/run`은 휘발성을 의미합니다. 이제 `sudo ip link del demo0`으로 정리하면 인터페이스와 `/run` 아래의 연결이 한 번에 사라집니다.

### 영구 프로필 생성하기

프로필은 명령어 한 줄로 생성합니다. 여기서는 연계 가이드의 `type ethernet` 대신 `type dummy` 키워드를 썼을 뿐, 나머지 옵션은 실제 네트워크 카드에 작성할 내용과 완전히 동일합니다.

```bash
sudo nmcli connection add type dummy ifname demo0 con-name demo-static \
  ipv4.method manual ipv4.addresses 198.51.100.20/24 autoconnect no
```

```text
Connection 'demo-static' (ac314bb7-9bee-493d-9a47-bec7ceef5710) successfully added.
```

각 키워드의 역할은 다음과 같습니다. `ifname demo0`는 대상 네트워크 카드를 지정하고, `con-name demo-static`은 프로필 이름을 정합니다(이후 모든 명령에서 이 이름을 사용합니다). `ipv4.method manual`은 "DHCP 없이 고정 주소 사용"을 뜻하며, `ipv4.addresses`는 주소와 서브넷 마스크를 지정합니다. 연계 가이드에서는 `ip4 198.51.100.20/24` 단축 표현을 사용하면 `ipv4.method`가 자동으로 `manual`로 전환된다고 안내하는데, 위의 명시적 형식도 의도를 분명히 드러내면서 같은 작업을 수행합니다.

`autoconnect no`는 뒤에서 재부팅 함정을 직접 확인하기 위해 의도적으로 넣은 설정입니다. 또한 명령어에 **빠져 있는** 두 항목, 즉 `ipv4.gateway`와 `ipv4.dns`에도 주목하세요. 실제 네트워크 카드에서는 연계 가이드에 나온 것처럼 두 항목을 추가하지만, 테스트 인터페이스에서는 생략합니다. 게이트웨이를 지정하면 기본 경로가 추가되어 기존 관리 링크의 기본 경로와 충돌할 수 있기 때문입니다.

### 설정되었다고 활성화된 것은 아닙니다

프로필은 생성되었지만 인터페이스는 아직 존재하지 않습니다.

```bash
nmcli con show
ip -br link
```

```text
NAME             UUID                                  TYPE      DEVICE
cloud-init eth0  1dd9a779-d327-56e1-8454-c65e2556c12c  ethernet  eth0
demo-static      ac314bb7-9bee-493d-9a47-bec7ceef5710  dummy     --

lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>
eth0             UP             52:54:00:cd:00:11 <BROADCAST,MULTICAST,UP,LOWER_UP>
```

`ip -br link`에 `demo0`가 보이지 않습니다. `DEVICE` 열의 `--` 표시가 바로 그 신호로, 프로필만 등록되어 있고 연결된 네트워크 카드가 없다는 뜻입니다. 연계 가이드에서 강조하는 근본적인 구분이 바로 이것입니다. `nmcli connection`은 **프로필**을 다루고, `nmcli device`는 **네트워크 카드**를 다룹니다. 이제 프로필을 활성화해 보겠습니다.

```bash
sudo nmcli connection up demo-static
nmcli -f GENERAL.DEVICE,GENERAL.STATE,GENERAL.CONNECTION,IP4.ADDRESS device show demo0
```

```text
Connection successfully activated (D-Bus active path: [...]/ActiveConnection/4)
GENERAL.DEVICE:                         demo0
GENERAL.STATE:                          100 (connected)
GENERAL.CONNECTION:                     demo-static
IP4.ADDRESS[1]:                         198.51.100.20/24
```

`GENERAL.STATE: 100 (connected)`가 카드의 **실제** 상태이며, `GENERAL.CONNECTION`은 그 상태를 만들어 낸 프로필을 알려 줍니다. 두 명령어는 서로 다른 질문에 답합니다. `con show`는 **기록된 설정**을 보여 주고, `device show`는 **현재 동작 중인 상태**를 보여 줍니다.

트러블슈팅의 고전적인 사례도 바로 여기에서 비롯됩니다. `nmcli connection modify`는 프로필 파일에만 기록할 뿐, 실행 중인 인터페이스에 즉시 적용하지 않습니다.

```bash
sudo nmcli connection modify demo-static ipv4.addresses 198.51.100.21/24
nmcli -g ipv4.addresses con show demo-static      # 설정된 값
nmcli -g IP4.ADDRESS device show demo0            # 현재 활성화된 값
```

```text
198.51.100.21/24
198.51.100.20/24
```

두 값이 다른 것은 버그가 아닙니다. 저장된 설정과 현재 상태는 별개이기 때문입니다. 프로필을 다시 활성화하면 두 상태가 일치하게 되며, 이후 `nmcli -g IP4.ADDRESS device show demo0`는 `198.51.100.21/24`를 반환합니다.

```bash
sudo nmcli connection up demo-static
```

### 디스크에 저장되는 파일과 `0600` 권한

재부팅 후 유지(영속성)를 보장하는 것은 오직 디스크에 저장된 이 파일 하나뿐입니다.

```bash
sudo ls -l /etc/NetworkManager/system-connections/
sudo cat /etc/NetworkManager/system-connections/demo-static.nmconnection
```

```text
-rw-------. 1 root root 331 Jul 22 13:30 cloud-init-eth0.nmconnection
-rw-------. 1 root root 232 Jul 22 16:35 demo-static.nmconnection

[connection]
id=demo-static
uuid=ac314bb7-9bee-493d-9a47-bec7ceef5710
type=dummy
autoconnect=false
interface-name=demo0

[ipv4]
address1=198.51.100.20/24
method=manual
[...]
```

사람이 읽기 쉬운 INI 형식이며, `root` 소유에 권한은 `0600`입니다. 이 권한은 형식적인 제한이 아닙니다. 이 파일들에는 Wi-Fi 키나 VPN 자격 증명 같은 민감한 정보가 평문으로 저장될 수 있으므로, NetworkManager는 권한이 지나치게 열려 있는 파일의 로드를 **거부**합니다. 간단한 작업 한 번으로 직접 확인할 수 있습니다.

```bash
sudo chmod 0644 /etc/NetworkManager/system-connections/demo-static.nmconnection
sudo nmcli connection load /etc/NetworkManager/system-connections/demo-static.nmconnection
sudo journalctl -u NetworkManager -b --no-pager | tail -2
```

```text
Could not load file '/etc/NetworkManager/system-connections/demo-static.nmconnection'
[...] settings: load: failure to load "[...]/demo-static.nmconnection": File permissions (100644) are insecure
[...] audit: op="connections-load" [...] result="fail"
```

이 상태로 재부팅하면 결과는 명확합니다. 파일은 디스크에 그대로 남아 있는데도 `nmcli con show`에서 해당 연결이 **사라집니다**. `chmod 0600`으로 권한을 복구한 뒤 `nmcli connection load`를 실행하면 즉시 다시 나타나며, `autoconnect`가 `yes`로 설정되어 있으면 곧바로 활성화됩니다.

### `autoconnect`: 재부팅 후 유지 여부를 가르는 핵심

지금 프로필은 디스크에 정상적으로 저장되어 있고 권한도 `0600`이지만, 재부팅하면 여전히 올라오지 않습니다.

```bash
nmcli -f connection.autoconnect con show demo-static
```

```text
connection.autoconnect:                 no
```

연계 가이드에서 유일하게 확실한 검증으로 꼽는 재부팅으로 영속성 검증을 진행해 보겠습니다.

```bash
sudo systemctl reboot
```

재부팅 후 돌아와서 `nmcli con show`와 `ip -br link`를 실행하면 다음과 같습니다.

```text
demo-static      ac314bb7-9bee-493d-9a47-bec7ceef5710  dummy     --

lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>
eth0             UP             52:54:00:cd:00:11 <BROADCAST,MULTICAST,UP,LOWER_UP>
```

프로필은 살아남았지만 인터페이스는 올라오지 않았습니다. 이 주제의 핵심 함정이 바로 이것입니다. 디스크에 파일이 존재하는 것만으로는 부족하며, NetworkManager가 부팅 시 자동으로 활성화할 수 있도록 허용되어 있어야 합니다. 수정은 한 줄이면 충분합니다.

```bash
sudo nmcli connection modify demo-static connection.autoconnect yes
sudo grep -n autoconnect /etc/NetworkManager/system-connections/demo-static.nmconnection \
  || echo "(plus de ligne autoconnect)"
```

```text
(plus de ligne autoconnect)
```

유용한 세부 사항을 하나 짚고 넘어가겠습니다. `autoconnect=false` 줄이 `true`로 바뀐 것이 아니라 **삭제되었습니다**. 키파일(keyfile)은 기본값에서 벗어난 설정만 기록하며, `autoconnect`의 기본값이 `yes`이기 때문입니다. 따라서 파일에 해당 줄이 보이지 않는다고 해서 설정이 빠졌다고 단정 짓지 마세요. 이제 두 번째로 재부팅하면 이번에는 결과가 다릅니다.

```bash
nmcli con show --active
ip -4 -br addr show demo0
```

```text
NAME             UUID                                  TYPE      DEVICE
cloud-init eth0  1dd9a779-d327-56e1-8454-c65e2556c12c  ethernet  eth0
demo-static      ac314bb7-9bee-493d-9a47-bec7ceef5710  dummy     demo0

demo0            UNKNOWN        198.51.100.21/24
```

아무 명령도 입력하지 않았는데 인터페이스가 주소와 함께 스스로 올라왔습니다. 겸사겸사 `ip route`로 관리 링크에 변화가 없는지도 확인하세요.

```text
default via 10.10.30.1 dev eth0 proto dhcp src 10.10.30.12 metric 100
10.10.30.0/24 dev eth0 proto kernel scope link src 10.10.30.12 metric 100
198.51.100.0/24 dev demo0 proto kernel scope link src 198.51.100.21 metric 550
```

기본 경로는 여전히 `eth0` 하나뿐입니다. `demo0`의 경로는 `link` 범위이므로 자기 네트워크 대역에만 영향을 미칩니다.

### 원복 및 문제 해결 (트러블슈팅)

명령어 한 줄로 프로필, 디스크 파일, 인터페이스를 모두 제거할 수 있습니다.

```bash
sudo nmcli connection delete demo-static
nmcli con show
ip -br link
sudo ls -l /etc/NetworkManager/system-connections/
```

```text
Connection 'demo-static' (ac314bb7-9bee-493d-9a47-bec7ceef5710) successfully deleted.
NAME             UUID                                  TYPE      DEVICE
cloud-init eth0  1dd9a779-d327-56e1-8454-c65e2556c12c  ethernet  eth0
lo               6205a4b0-18bc-46db-8d76-6ac467bdb9cc  loopback  lo
[... ip -br link : plus de demo0 ...]
-rw-------. 1 root root 331 Jul 22 13:30 cloud-init-eth0.nmconnection
```

프로필, 인터페이스, 파일의 세 단계 모두에서 완전히 사라졌는지 확인하세요. 데몬이 변경 사항을 전파하는 데 1~2초가 걸려 명령 직후 `nmcli con show`에 연결이 잠시 남아 보일 수도 있습니다. 아래 표는 이 강의에서 다룬 장애 유형을 정리한 것입니다.

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `con show`에는 새 IP가, `ip addr`에는 이전 IP가 표시됨 | 프로필을 수정하고 다시 활성화하지 않음 | `sudo nmcli con up <profile>` |
| `DEVICE` 열이 `--`로 표시됨 | 프로필은 등록되었지만 비활성 상태 | `sudo nmcli con up <profile>` |
| 재부팅 시 주소가 사라짐 | `ip addr add`로 설정했거나 `connection.autoconnect`가 `no`임 | 프로필을 새로 생성하거나 `nmcli con mod <profile> connection.autoconnect yes` 실행 |
| 재부팅 후 `con show`에서 프로필이 사라짐 | 키파일 권한이 지나치게 열려 있어 로드 거부됨 | `sudo chmod 0600 <file>` 실행 후 `nmcli con load <file>` |
| `FILENAME`이 `/run/...`을 가리킴 | 수동으로 올린 인터페이스를 데몬이 임시 편입한 메모리 전용 연결 | `nmcli con add`로 정식 영구 프로필 생성 |
| 인터페이스가 계속 `unmanaged` 상태임 | 다른 네트워크 관리자가 해당 카드를 점유 중 | 진행 전에 현재 활성화된 데몬을 먼저 파악 |
| 원인이 전혀 파악되지 않음 | 저널 로그에 항상 정확한 이유가 기록됨 | `sudo journalctl -u NetworkManager -b --no-pager \| tail -50` |

어디서나 통하는 마지막 습관입니다. 검증을 실행하기 전에는 `ip addr` 출력이 아니라 **프로필**을 다시 읽어 확인하세요. 다음 부팅 때 실제로 재실행되는 것은 바로 프로필이기 때문입니다.

```bash
nmcli -f connection.autoconnect,ipv4.method,ipv4.addresses con show <profile>
```
