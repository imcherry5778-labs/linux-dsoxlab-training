# 실습 — netplan으로 정적 IP와 경로 구성

## 핵심 복습

[**netplan 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/netplan/) (영문)

netplan은 `/etc/netplan/*.yaml` 파일에 네트워크 구성을 선언합니다. 장치에는 정적 IP를
위한 `addresses:` 항목과 정적 경로를 위한 `routes:` (`to:`/`via:`) 항목을 지정합니다.
`netplan generate`는 아무것도 활성화하지 않고 백엔드 설정으로 변환만 수행하며,
`netplan try`는 자동 롤백 안전망과 함께 적용하고, `netplan apply`는 안전망 없이 즉시
적용합니다(두 경우 모두 부팅 시 영구 유지됩니다). 설정 파일의 권한은 반드시 `0600`이어야
합니다.

항상 과제가 지정한 전용 인터페이스에서만 작업하세요. 기본 경로가 연결된 관리 인터페이스는
절대 건드리지 마세요.

## 개념 및 실습 강의

아래 예제에서는 테스트 인터페이스 `atelier0`, 설정 파일 `/etc/netplan/70-atelier.yaml`,
그리고 주소 `203.0.113.10/24`를 사용합니다. 실제 챌린지에서는 다른 인터페이스, 다른 파일,
다른 주소를 요구하게 됩니다. 명령어나 YAML 한 줄을 그대로 복사하지 말고 전체 절차와 원리를
익히세요. 아래의 모든 출력 결과는 **netplan.io 1.1.2-8ubuntu1~24.04.2** 및 백엔드
**systemd-networkd** 환경의 **Ubuntu 24.04.4 LTS** VM(커널 **6.8.0-134-generic**)에서
직접 실행해 얻은 것입니다. `203.0.113.0/24`는 문서 예제용으로 예약된 IP 대역입니다.

> **이 주제는 전체 과정에서 가장 위험한 실습입니다.** netplan은 현재 SSH 세션이 연결된
> 인터페이스까지 함께 관리합니다. 잘못된 구성을 `netplan apply`로 적용하면 복구할 수단
> 없이 즉시 접속이 끊겨 콘솔로 직접 접근해야 합니다. 따라서 이 강의 전체는 실습을 위해
> 따로 만든 임시 인터페이스에서 진행합니다.

### 가장 먼저 확인할 사항: 세션이 지나는 인터페이스와 해당 설정 파일

파일을 하나라도 열기 전에 아래 두 명령어를 순서대로 실행하세요. 첫 번째 명령어는 외부로
나가는 트래픽이 어느 인터페이스를 타는지 알려 주고, 두 번째 명령어는 `/etc/netplan/`의
어느 파일이 그 인터페이스를 설정하고 있는지 알려 줍니다.

```bash
ip route get 1.1.1.1
sudo grep -l enp1s0 /etc/netplan/*.yaml
```

```text
1.1.1.1 via 10.10.30.1 dev enp1s0 src 10.10.30.19 uid 1001
    cache
/etc/netplan/50-cloud-init.yaml
```

`enp1s0`가 관리 인터페이스이고, `50-cloud-init.yaml`은 **절대 건드려서는 안 되는**
파일입니다. cloud-init이 생성한 이 파일은 MAC 주소로 링크를 지정하며
(`sudo netplan get ethernets`로 확인 가능) `dhcp4: true`를 설정합니다. 인터페이스 이름이
`eth0`가 아니라 `enp1s0`라는 점에도 주목하세요. Ubuntu의 예측 가능한 인터페이스 이름은
하드웨어 구성에 따라 달라집니다. 튜토리얼의 이름을 그대로 베끼지 말고 항상 `ip -br link`로
실제 머신의 인터페이스 이름을 확인하세요.

### 연습용 임시 인터페이스와 YAML 선언

`dummy` 인터페이스는 순수 소프트웨어 가상 네트워크 카드입니다. netplan은
`dummy-devices:` 섹션으로 이를 선언할 수 있으며, 그 아래에 적는 항목(`addresses`,
`routes`, `nameservers`)은 실제 물리 네트워크 카드와 **완전히 동일**합니다. 여기서 어떤
실험을 하더라도 SSH 세션이 끊길 일이 없으므로 이상적인 연습 공간입니다.

```yaml title="/etc/netplan/70-atelier.yaml"
network:
  version: 2
  renderer: networkd
  dummy-devices:
    atelier0:
      mtu: 1400
      addresses:
        - 203.0.113.10/24
      routes:
        - to: 192.168.240.0/24
          via: 203.0.113.254
          metric: 200
      nameservers:
        addresses: [9.9.9.9]
```

파일명의 `70-` 접두사는 읽기 순서에서 이 파일을 `50-cloud-init.yaml` **뒤에** 배치합니다
(자세한 내용은 아래에서 설명합니다). `version: 2`는 netplan 형식 버전이고, `renderer`는
실제 구성을 실행할 백엔드이며, `to:`/`via:` 형식의 `routes:`는 연계 가이드에 나와 있듯
netplan 0.103부터 사용이 중단된(deprecated) 옛 튜토리얼의 `gateway4:`를 대체합니다.

**들여쓰기는 단계마다 공백 두 칸을 사용하며 탭은 절대 쓰지 마세요.** 이 주제에서 가장
빈번하게 발생하는 실패 원인이며, 오류 메시지도 매우 명확합니다.

```text
/etc/netplan/70-atelier.yaml:7:1: Invalid YAML: tabs are not allowed for indent:
	- 203.0.113.10/24
^
```

들여쓰기 간격이 들쭉날쭉하면 비슷한 메시지인 `Invalid YAML: inconsistent indentation`이
출력됩니다. 두 경우 모두 netplan이 파일명, 줄 번호, 열 위치를 정확히 알려 주므로 메시지를
꼼꼼히 읽으면 오류 지점을 바로 찾을 수 있습니다.

**파일 권한도 중요합니다.** `tee`로 파일을 만들면 기본 권한이 `644`로 생성되며, netplan은
명령을 실행할 때마다 이에 대해 경고를 띄웁니다.

```text
** (generate:19679): WARNING **: Permissions for /etc/netplan/70-atelier.yaml
are too open. Netplan configuration should NOT be accessible by others.
```

단순히 까다롭게 구는 것이 아닙니다. netplan 설정 파일에는 `access-points:` 아래에 Wi-Fi
비밀번호가 **평문으로** 들어갈 수 있으며, 그렇지 않더라도 로컬의 모든 계정에 네트워크 주소
설계(addressing plan)가 노출됩니다. 파일을 만들 때마다 습관처럼 `sudo chmod 600`으로
권한을 제한하세요. 다만 이 경고는 **말 그대로 경고일 뿐**이라는 점에 주의하세요.
`netplan generate`는 여전히 종료 코드 `0`을 반환하고 권한이 너무 열려 있는 파일도 그대로
적용합니다. 반면 NetworkManager의 keyfile은 권한이 열려 있으면 아예 불러오기를 거부합니다.

### 적용 없이 검증하기: `generate`, `get`, 그리고 `/run` 아래 생성 파일

`netplan generate`는 실제 네트워크를 건드리지 않고 YAML을 백엔드용 설정 파일로 변환만
수행합니다. 아무 메시지 없이 종료 코드 0으로 끝나면 검증을 통과한 것입니다.

```bash
sudo netplan generate ; echo "rc=$?"
sudo ls /run/systemd/network/ ; ip -br link show atelier0
```

```text
rc=0
10-netplan-atelier0.netdev
10-netplan-atelier0.network
10-netplan-enp1s0.link
10-netplan-enp1s0.network
Device "atelier0" does not exist.
```

이 출력에는 두 가지 교훈이 담겨 있습니다. 첫째, **netplan은 설정 생성기일 뿐입니다.**
netplan은 `.netdev`(가상 카드 생성용)와 `.network`(주소 및 경로 설정용) 파일을 만들어
낼 뿐이며, 실제 적용은 systemd-networkd가 담당합니다. 작성한 YAML이 INI 형식으로 변환된
결과는 `sudo cat /run/systemd/network/10-netplan-atelier0.network`로 직접 볼 수 있습니다.

```text
[Match]
Name=atelier0
[Network]
Address=203.0.113.10/24
DNS=9.9.9.9
[Route]
Destination=192.168.240.0/24
Gateway=203.0.113.254
Metric=200
```

둘째, **`generate`는 아무것도 적용하지 않습니다.** 출력 마지막 줄에서 보듯 인터페이스는
아직 존재하지 않습니다. 또한 이 파일들은 부팅할 때마다 새로 생성되는 `/run` 아래에
위치하므로 절대 직접 편집하지 마세요. 편집해도 곧 덮어씌워집니다. 유일한 원본 설정 위치는
`/etc/netplan/`입니다. 한편 `sudo netplan get dummy-devices.atelier0` 명령은 여러 설정
파일이 모두 **병합된** 최종 구성을 확인하는 질문에 답해 줍니다.

### `netplan try`: 120초 안전망

`netplan try`는 새 구성을 적용한 뒤 키보드 확인 입력을 기다립니다. 제한 시간 안에 `Enter`를
누르지 않으면 **스스로 원래 상태로 롤백**합니다. 설정 실수로 SSH 세션이 끊겨 확인을 누를
수 없게 되더라도 시간이 지나면 머신이 자동으로 다시 접속 가능한 상태로 돌아옵니다. 기본
제한 시간은 120초(`DEFAULT_INPUT_TIMEOUT = 120`이 명령어 코드에 정의됨)이며, `--timeout`
옵션으로 조절할 수 있습니다.

```bash
sudo netplan try --timeout 20
```

```text
Do you want to keep these settings?

Press ENTER before the timeout to accept the new configuration

Changes will revert in 20 seconds [...] Changes will revert in  1 seconds
Reverting.
```

시험 적용 시간 동안에는 구성이 실제로 활성화되며, `Reverting.` 이후에는 주소와 경로가
사라집니다. `Enter`를 누르면 `Configuration accepted.`가 출력되고 구성이 유지되며 이미
영구 설정된 상태가 됩니다. 키보드 입력을 직접 받으므로 이 명령은 실제 터미널 환경이
필요합니다.

> **이 머신에서 직접 확인한 안전망의 세 가지 한계입니다.**
>
> - `netplan try`는 `/etc/netplan`이 **아니라** 렌더링 결과인 `/run/systemd/network`를
>   백업합니다. 따라서 `Reverting.`이 출력된 뒤에도 작성한 YAML 파일은 그대로 남아 있어
>   다음 부팅 시 다시 적용됩니다. 롤백이 설정 파일 자체를 되돌려 주지는 않습니다.
> - 여기서 비롯되는 매우 위험한 연쇄 결과가 있습니다. `try`를 실행하기 **전에**
>   `netplan generate`를 먼저 실행했다면 `/run`에 이미 새 구성이 들어가 있으므로, 백업이
>   새 구성을 그대로 스냅샷으로 저장하게 되어 롤백해도 이전 상태로 돌아가지 않습니다.
>   `generate` 실행 여부만 다르게 두고 두 번 시험해 보면, `generate` 없이 실행했을 때는
>   `Reverting.` 후 주소가 깨끗이 사라지지만 `generate`를 먼저 실행했을 때는 주소가 그대로
>   남아 있습니다.
> - 한 번 생성된 가상 네트워크 카드는 롤백으로도, `netplan apply`로도 삭제되지 않습니다.
>   주소만 빠지고 빈 껍데기만 남습니다. 인터페이스 자체를 없애려면 `sudo ip link del atelier0`를
>   직접 실행해야 합니다.

원격으로 작업할 때 여기서 도출되는 실무 원칙은 명확합니다. **항상 `try`를 먼저 실행하세요.**
`try`는 내부적으로 `generate`를 스스로 수행하며, 잘못된 YAML이 있으면 네트워크를 건드리기
*전에* 구성을 거부하고 종료 코드 78(`EX_CONFIG`)을 반환합니다.

```text
Invalid YAML: inconsistent indentation:
       routes: []
       ^
rc=78
```

`netplan generate`는 콘솔 접근 권한이 있는 머신에서만 사용하거나, `try`로 구성을 수락한
**뒤에** 실행하세요. 한편 `netplan apply`에는 롤백 기능이 전혀 없으므로 로컬 콘솔
작업이나 사소한 변경에만 사용하세요.

### 알파벳 순서와 "병합"의 실제 의미

`/etc/netplan/` 아래의 모든 `.yaml` 파일은 파일명의 **알파벳 순서**대로 읽힌 뒤 하나로
병합됩니다. 파일명 앞에 숫자 접두사를 붙이는 이유가 바로 이것입니다. 이제 우리 파일보다
뒤에 읽히면서 같은 인터페이스를 다시 선언하는 두 번째 파일을 추가하고,
`sudo netplan get dummy-devices.atelier0`로 병합 결과를 확인해 보겠습니다.

```yaml title="/etc/netplan/80-atelier-suite.yaml"
network:
  version: 2
  dummy-devices:
    atelier0:
      mtu: 1300
      addresses:
        - 203.0.113.60/24
```

```text
addresses:
- "203.0.113.10/24"
- "203.0.113.60/24"
mtu: 1300
[...]
```

결과를 유심히 보세요. 키의 자료형에 따라 병합 방식이 다르게 동작합니다. 단일 스칼라 값인
`mtu`는 **교체**되어 마지막에 읽힌 파일이 이기므로 1300이 1400을 덮어씁니다. 반면 리스트인
`addresses`는 **이어 붙여져** 두 주소가 공존합니다. 적용 후 실제 상태를 확인해도 마찬가지여서
`ip -br addr show atelier0`는 `203.0.113.10/24 203.0.113.60/24`를 출력하고,
`ip -d link show atelier0`는 `mtu 1300`을 표시합니다.

이 주제에서 가장 당황스러운 장애 상황이 바로 여기서 생깁니다. 문법도 완벽하고 오류 없이
적용되었는데 아무 효과가 없을 때, 알파벳 순서가 더 뒤인 파일이 같은 키를 덮어쓰고 있을
가능성이 큽니다. `netplan get`은 내가 쓴 파일이 아니라 병합이 끝난 최종 결과를 보여 주므로
명령어 하나로 이 원인을 즉시 판별할 수 있습니다.

### 두 가지 백엔드, 그리고 반대편 세계와의 비교

netplan은 네트워크를 직접 구성하지 않고 `renderer`로 지정된 다른 서비스의 설정을
생성합니다. 서버에서는 보통 **systemd-networkd**, 워크스테이션에서는 **NetworkManager**를
사용합니다. 이 머신에서는 어느 쪽이 실행 중일까요?
`systemctl is-active systemd-networkd NetworkManager`를 실행하면 `active` 다음에 `inactive`가
출력됩니다. 두 번째 `inactive`에 속지 마세요. 이 머신에는 NetworkManager가 아예 설치되어
있지 않으며, `systemctl status NetworkManager`를 실행해 보면 `Unit NetworkManager.service
could not be found.`가 출력됩니다. `is-active`는 "설치되었지만 중지됨"과 "아예 없음"을
구분하지 못합니다. 설치되지 않은 백엔드를 `renderer`로 지정하는 것은 전형적인 함정인데,
놀랍게도 검증 단계를 그대로 통과합니다.

```bash
sudo netplan generate ; echo "rc=$?"        # renderer: NetworkManager로 설정한 경우
sudo ls /run/systemd/network/ /run/NetworkManager/system-connections/
```

```text
rc=0
/run/systemd/network/:  10-netplan-enp1s0.link  10-netplan-enp1s0.network
/run/NetworkManager/system-connections/:  netplan-atelier0.nmconnection
```

`generate`는 **실행 가능성**이 아니라 **구문**만 검증합니다. 따라서 아무 말 없이 0을
반환하고 INI 형식의 렌더링 결과를 다른 백엔드 경로로 옮겨 놓을 뿐입니다. 막상 적용할 때가
되어서야 실패가 터지며(`Failed to start NetworkManager.service: Unit NetworkManager.service
not found.`와 함께 Python 트레이스백 출력), 인터페이스는 주소를 잃고 `networkctl list`에서는
`unmanaged` 상태로 표시됩니다. `renderer`는 반드시 실제로 실행 중인 서비스에 맞추세요.

아래 표는 NetworkManager 실습에서 다룬 RHEL 방식에서 Ubuntu 방식으로 넘어올 때 달라지는
점을 정리한 것입니다. 시험장에서 반드시 머릿속에 두고 있어야 할 비교입니다.

| | netplan (Ubuntu) | NetworkManager (RHEL) |
|---|---|---|
| 작성 방식 | `/etc/netplan/*.yaml`의 선언형 YAML | `nmcli con add/mod` 명령어 |
| 실제 실행 주체 | 생성된 백엔드: networkd 또는 NetworkManager | NetworkManager 자체 |
| 영구 설정 저장 위치 | `0600` 권한의 `/etc/netplan/*.yaml` | `0600` 권한의 `/etc/NetworkManager/system-connections/*.nmconnection` |
| 권한이 너무 열려 있을 때 | 경고만 출력되고 파일은 그대로 적용됨 | 불러올 때 파일이 **거부됨** |
| 원격 작업 안전망 | `netplan try` (자동 롤백 지원) | 해당 기능 없음, `nmcli con up`은 안전장치 없이 즉시 적용 |
| 오류 복구 방식 | 제한 시간이 만료될 때까지 대기 | 여전히 접속 가능하다면 이전 프로필을 다시 활성화 |
| 여러 설정 파일 처리 | 알파벳 순서로 병합 | 연결당 프로필 1개, 병합 없음 |

무엇보다 "원격 작업 안전망" 행을 기억하세요. 이는 netplan만의 결정적인 장점이며, 주소를
잘못 입력하는 순간 즉시 접속이 끊기는 `nmcli` 쪽에는 이에 상응하는 기능이 없습니다.

### 영속성 검증, 문제 해결 (트러블슈팅) 및 초기 상태 원복

재부팅 후 유지(영속성)는 추측으로 끝내지 말고 직접 검증해야 합니다. 설정 파일만 작성한
상태에서 `sudo systemctl reboot` 후 `ip -br addr`과 `ip route show`를 확인한 결과입니다.

```text
enp1s0           UP             10.10.30.19/24 metric 100 [...]
atelier0         UNKNOWN        203.0.113.10/24 fe80::1c0a:a1ff:fe05:38b9/64
default via 10.10.30.1 dev enp1s0 proto dhcp src 10.10.30.19 metric 100
192.168.240.0/24 via 203.0.113.254 dev atelier0 proto static metric 200
203.0.113.0/24 dev atelier0 proto kernel scope link src 203.0.113.10
```

인터페이스가 지정한 주소 및 정적 경로와 함께 자동으로 복원되었고, 기본 경로도 그대로
유지되었습니다. 마지막 줄의 `203.0.113.0/24 [...] scope link`에 주목하세요. 누구도 따로
선언하지 않았지만 `/24` 넷마스크로부터 커널이 자동으로 도출한 경로이며, 바로 이 경로 덕분에
`via` 게이트웨이에 도달할 수 있습니다. 이 네트워크 범위 밖에 게이트웨이를 지정하면 경로가
누락됩니다. `sudo netplan status --diff`를 실행하면 현재 실제 상태와 설정 파일 사이의
차이를 표시해 검증을 마무리할 수 있습니다.

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `Invalid YAML: tabs are not allowed for indent` | 파일 안에 탭 문자 포함 | 단계당 공백 두 칸 사용, 탭 금지 |
| `Invalid YAML: inconsistent indentation` | 들여쓰기 수준이 불규칙함 | 오류가 가리키는 열에 맞춰 정렬 |
| `Permissions ... are too open` | 파일이 `644` 권한으로 생성됨 | `sudo chmod 600 /etc/netplan/<file>.yaml` |
| 오류 없이 적용되었으나 효과 없음 | 알파벳 순서가 더 뒤인 파일이 같은 키를 재정의 | `sudo netplan get`으로 병합 결과 확인 |
| 인터페이스가 `unmanaged`이며 주소가 없음 | `renderer`가 설치되지 않은 백엔드를 가리킴 | `systemctl is-active systemd-networkd NetworkManager`로 확인 |
| `Reverting.`이 떴는데 설정이 그대로 남아 있음 | `try` 전에 `netplan generate`를 먼저 실행함 | 사전에 `generate`를 실행하지 말고 `try`만 단독 실행 |
| 파일을 지웠는데도 테스트 인터페이스가 남아 있음 | `apply`는 가상 네트워크 카드를 삭제하지 않음 | `sudo ip link del <interface>` |
| 설정 변경 후 SSH 세션이 끊김 | `netplan try` 대신 `netplan apply` 사용 | 콘솔로 복구한 뒤 `try` 우선 원칙 준수 |

표만으로 해결되지 않을 때는 `journalctl -u systemd-networkd`와 `sudo netplan --debug apply`를
실행하면 실패한 단계를 정확히 확인할 수 있습니다. 모든 구성을 원복하려면 설정 파일을
삭제하고 적용한 뒤 가상 카드까지 제거해야 합니다. `apply`는 주소만 떼어 내므로 두 단계가
모두 필요합니다.

```bash
sudo rm -f /etc/netplan/70-atelier.yaml /etc/netplan/80-atelier-suite.yaml
sudo netplan apply
sudo ip link del atelier0
ip -br addr ; sudo ls /run/systemd/network/ ; ip route get 1.1.1.1
```

```text
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp1s0           UP             10.10.30.19/24 metric 100 fe80::5054:ff:fecd:18/64
10-netplan-enp1s0.link  10-netplan-enp1s0.network
1.1.1.1 via 10.10.30.1 dev enp1s0 src 10.10.30.19 uid 1001
```

가상 인터페이스도, 생성된 설정 파일도 모두 사라졌고 SSH 세션은 온전히 유지됩니다. 마지막으로
반드시 익혀 두어야 할 습관이 있습니다. 단 한 줄이라도 수정하기 전에
`sudo cp -a /etc/netplan /root/netplan.avant`로 디렉터리 전체를 백업하세요. 도무지 영문을
알 수 없는 상태에 빠졌을 때 원래 상태로 완벽하게 되돌릴 수 있는 유일한 방법입니다.
