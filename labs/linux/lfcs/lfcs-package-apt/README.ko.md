# 실습 — Debian 패키지 관리 (apt/dpkg)

## 핵심 복습

[**apt 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/maintain/packages/apt/) (영문)

`apt-get install|remove`는 패키지와 그 종속성을 함께 관리합니다. `apt-mark hold`는
`apt upgrade`가 특정 패키지를 건너뛰도록 버전을 고정하며(`apt-mark showhold`로 고정된
목록 확인), `dpkg -l <package>`는 설치 상태를 보여 주고, `dpkg -S <file>`은 특정 파일이
어느 패키지에 속해 있는지 알려 줍니다. 이들은 RHEL 계열의 `dnf` / `rpm -qf`에 대응하는
Debian 계열 도구입니다.

## 개념 및 실습 강의

아래 예제에서는 `cowsay`, `cowsay-off`, `sl`, `gzip` 패키지를 다룹니다. 실제 챌린지에서는
다른 패키지를 다루게 됩니다. 명령어 한 줄을 그대로 복사하지 말고 설치, 확인, 표시(마킹),
원복으로 이어지는 전체 흐름을 익히세요.

### 현재 머신의 상태 확인하기

무언가를 변경하기 전에 먼저 세 가지를 확인합니다. 도구 버전은 무엇인지, 설치된 패키지는
몇 개인지, 그리고 어떤 표시(마킹)가 붙어 있는지 살펴봅니다.

```bash
lsb_release -a | grep -E 'Description|Codename'
apt --version ; dpkg --version | head -1 ; dpkg -l | grep -c '^ii'
apt-mark showmanual | wc -l ; apt-mark showauto | wc -l ; apt-mark showhold
```

```text
Description:	Ubuntu 24.04.4 LTS
Codename:	noble
apt 2.8.3 (amd64)
Debian 'dpkg' package management program version 1.22.6 (amd64).
672
50
622
```

항상 사용 중인 버전을 명시하는 습관을 들이세요. 리포지토리 형식, 오류 메시지, 심지어 일부
하위 명령어의 존재 여부까지도 APT 버전에 따라 달라집니다. 이 강의의 모든 출력 결과는 바로
이 머신에서 직접 실행해 얻은 것입니다.

`showhold`는 아무것도 출력하지 않습니다. 처음에는 고정된 패키지가 하나도 없다는 뜻입니다.
위 세 숫자를 꼭 기억해 두세요. 패키지를 설치했다가 원복한 뒤 표시(마킹) 상태까지 포함해
정확히 이 숫자로 돌아와야 합니다.

### 세 가지 도구, 하나의 계층 구조: dpkg, apt-get, apt

`dpkg`는 **`.deb` 파일 하나**만 설치할 뿐 그 밖의 일은 하지 않습니다. 리포지토리의 존재를
모르며 종속성도 가져오지 않습니다. 머신에 설치되어 있지 않은 다른 패키지에 의존하는
패키지를 내려받아 확인해 보겠습니다.

```bash
cd /tmp && apt-get download cowsay-off
sudo dpkg -i /tmp/cowsay-off_3.03+dfsg2-8_all.deb
```

```text
Unpacking cowsay-off (3.03+dfsg2-8) ...
dpkg: dependency problems prevent configuration of cowsay-off:
 cowsay-off depends on cowsay (>= 3.03+dfsg2-3); however:
  Package cowsay is not installed.
dpkg: error processing package cowsay-off (--install):
 dependency problems - leaving unconfigured
```

`dpkg`는 오류(종료 코드 1)를 내며 종료하지만, 패키지는 여전히 디스크에 **압축 해제(unpacked)**
된 상태로 남고 단지 **구성(configured)** 만 완료되지 않았을 뿐입니다. `dpkg -l cowsay-off`의
상태 열에서 이를 바로 확인할 수 있습니다.

```text
Desired=Unknown/Install/Remove/Purge/Hold
| Status=Not/Inst/Conf-files/Unpacked/halF-conf/Half-inst/trig-aWait/Trig-pend
||/ Name           Version      Architecture Description
+++-==============-============-============-==========================
iU  cowsay-off     3.03+dfsg2-8 all          configurable talking cow
```

앞의 두 글자는 바로 위에 출력된 범례를 보고 읽습니다. `i`는 **희망(desired)** 상태인
*Install*, `U`는 **실제(actual)** 상태인 *Unpacked*를 뜻합니다. `iU`는 절반만 설치된
패키지 상태이며, 두 번째 열에 대문자가 뜨면 항상 문제가 있다는 신호입니다. 리포지토리를
알고 있는 `apt`가 이 상태를 복구할 수 있습니다.

```bash
sudo apt-get install -f -y
```

```text
Correcting dependencies... Done
The following additional packages will be installed:
  cowsay
0 upgraded, 1 newly installed, 0 to remove and 44 not upgraded.
1 not fully installed or removed.
[...]
```

이제 세 번째 명령어를 살펴보겠습니다. **`apt`와 `apt-get`은 같은 도구가 아닙니다.**
`apt`는 대화형 사용자 인터페이스이고 `apt-get`은 스크립트용 안정 인터페이스입니다.
실제로 APT는 출력 대상이 터미널이 아니게 되는 순간 이를 경고합니다.

```bash
apt policy bash              # 터미널에서 실행: 경고 없음
apt policy bash | cat        # 출력을 리다이렉션한 경우
```

```text
WARNING: apt does not have a stable CLI interface. Use with caution in scripts.
[...]
```

경고는 두 번째 경우에만 나타납니다. APT가 자신의 출력을 다른 프로그램이 읽고 있음을
감지하고, 출력 형식이 예고 없이 바뀔 수 있다고 알려 주는 것입니다. 스크립트에서는 이러한
경고를 절대 출력하지 않는 `apt-get install -y`와 `apt-cache policy`를 사용하세요.

### 캐시와 리포지토리

`apt update`는 **어떤 소프트웨어도 업그레이드하지 않습니다.** 단지 리포지토리의
**인덱스**만 내려받을 뿐입니다. 인덱스가 오래되었거나 비어 있는 머신에서는 분명히 존재하는
패키지도 찾지 못하게 됩니다.

```bash
ls -l --time-style=+%F /var/lib/apt/lists/*noble_main*Packages
sudo apt-get install -y sl
apt policy sl
```

```text
-rw-r--r-- 1 root root 7165069 2024-04-24 [...]noble_main_binary-amd64_Packages
E: Unable to locate package sl
```

`apt policy sl`은 아무것도 출력하지 않습니다. APT가 해당 패키지를 전혀 알지 못한다는
뜻입니다. 두 경우 모두 해결의 첫 단계는 동일합니다. 인덱스를 새로 고치세요.

```bash
sudo apt-get update
```

```text
Hit:1 http://archive.ubuntu.com/ubuntu noble InRelease
Get:3 http://archive.ubuntu.com/ubuntu noble-updates InRelease [126 kB]
Get:12 http://archive.ubuntu.com/ubuntu noble-updates/universe amd64 Packages [1676 kB]
[...]
Fetched 7740 kB in 1s (6620 kB/s)
```

`Hit`은 인덱스에 변경 사항이 없음을, `Get`은 실제 다운로드가 이루어졌음을 나타냅니다.
조회 대상 리포지토리는 `/etc/apt/sources.list.d/` 아래에 선언되어 있습니다. Ubuntu 24.04에서
기존 `/etc/apt/sources.list` 파일에는 안내 문구만 남아 있습니다("*Ubuntu sources have
moved to the /etc/apt/sources.list.d/ubuntu.sources file, which uses the deb822 format*").
이 deb822 형식은 전통적인 한 줄짜리 항목 대신 `.sources` 파일 안에 이름이 지정된 필드
블록으로 리포지토리를 정의합니다.

```text
Types: deb
URIs: http://archive.ubuntu.com/ubuntu
Suites: noble noble-updates noble-backports
Components: main universe restricted multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
```

`Signed-By`는 보안 필드입니다. 리포지토리를 해당 서명 키에 명시적으로 연결하며,
Debian 12부터 제거된 구형 `apt-key`를 대체합니다.

인덱스가 최신 상태가 되면 `apt-cache policy`로 "이 패키지가 어디서 오는지" 확인할 수
있습니다.

```bash
apt-cache policy cowsay
```

```text
cowsay:
  Installed: 3.03+dfsg2-8
  Candidate: 3.03+dfsg2-8
  Version table:
 *** 3.03+dfsg2-8 500
        500 http://archive.ubuntu.com/ubuntu noble/universe amd64 Packages
        100 /var/lib/dpkg/status
```

`Installed`는 현재 설치된 버전, `Candidate`는 설치 대상 버전을 뜻하며, 버전 표는 출처와
함께 **우선순위**(리포지토리는 500, 로컬 `dpkg` 데이터베이스는 100)를 보여 줍니다.
이 패키지는 `universe` 컴포넌트에서 제공되며, 앞서 패키지를 찾지 못했던 이유도 `universe`
인덱스를 한 번도 내려받지 않았기 때문입니다.

아무것도 적용하지 않고 대기 중인 업그레이드만 미리 확인하려면 다음과 같이 실행합니다.

```bash
apt list --upgradable 2>/dev/null | tail -n +2 | wc -l
sudo apt-get -s upgrade | grep -E '^[0-9]+ upgraded'
sudo apt-get -s full-upgrade | grep -E '^[0-9]+ upgraded'
```

```text
44
40 upgraded, 0 newly installed, 0 to remove and 4 not upgraded.
44 upgraded, 6 newly installed, 0 to remove and 0 not upgraded.
```

`-s`는 시뮬레이션 옵션이므로 시스템을 전혀 변경하지 않습니다. `upgrade`는 4개 패키지를
`The following packages have been kept back`으로 보류합니다. 새 패키지를 **추가 설치**해야
하는 업그레이드이며 `upgrade`는 이를 거부하기 때문입니다. 반면 `full-upgrade`는 이를
허용하여 6개 패키지를 추가로 설치합니다.

### dpkg 조회: 구성 파일, 소유 패키지, 상태

`dpkg`는 **로컬** 시스템에 관한 질문에 답합니다. 아래 세 가지 옵션이 일상 업무의 대부분을
다룹니다.

```bash
dpkg -s cowsay | head -2        # 상태 및 메타데이터
dpkg -L cowsay | sed -n '3,4p'  # 패키지가 제공하는 파일 목록
dpkg -S /usr/games/cowsay       # 이 파일이 속한 패키지 조회
```

```text
Package: cowsay
Status: install ok installed
/usr/games
/usr/games/cowsay
cowsay: /usr/games/cowsay
```

`dpkg -S`는 "이 바이너리가 어느 패키지에서 왔는지" 알려 줍니다. 다만 한계가 있으니 주의하세요.
이 명령은 **패키지가 배포한 파일**만 알고 있습니다. 시스템이나 사용자가 직접 만든 파일에는
소속 패키지가 없으므로 오류를 반환합니다. 예를 들어 `dpkg -S /etc/hostname`을 실행하면
`dpkg-query: no path found matching pattern /etc/hostname`이 출력됩니다.

### 수동, 자동, 고정(hold): APT의 패키지 표시(마킹)

APT는 각 패키지가 **왜** 설치되어 있는지 기억합니다. 앞서 수행한 설치를 예로 들면,
`apt-mark showmanual cowsay cowsay-off`는 직접 설치한 `cowsay-off`만 반환하고,
`apt-mark showauto cowsay cowsay-off`는 종속성으로 함께 설치된 `cowsay`만 반환합니다.

이 구분은 패키지 삭제 시의 동작을 결정하며, `dnf`와 비교할 때 **가장 중요하게 알아야 할**
차이점입니다.

```bash
sudo apt-get remove -y cowsay-off && dpkg -l cowsay | tail -1
```

```text
The following package was automatically installed and is no longer required:
  cowsay
Use 'sudo apt autoremove' to remove it.
[...]
Removing cowsay-off (3.03+dfsg2-8) ...
ii  cowsay         3.03+dfsg2-8 all          configurable talking cow
```

`cowsay`가 그대로 남아 있습니다. `dnf remove`와 달리 **`apt remove`는 고아 상태가 된
종속성을 자동으로 정리하지 않습니다.** 단지 더 이상 필요 없다는 안내만 출력하고 다음 명령을
기다립니다. 이때 `sudo apt-get autoremove --dry-run | grep '^Remv'`를 실행하면
`Remv cowsay [3.03+dfsg2-8]`이 출력됩니다.

세 번째 표시(마킹)는 **고정(hold)** 입니다. `apt-mark hold`는 업그레이드가 특정 패키지를
건드리지 못하도록 막습니다.

```bash
sudo apt-mark hold sl && apt-mark showhold && dpkg -l sl | tail -1
```

```text
sl set on hold.
sl
hi  sl             5.02-1       amd64        Correct you if you type `sl' by mistake
```

`ii`가 `hi`로 바뀌었습니다. 희망 상태가 *Install*에서 *Hold*로 바뀐 것입니다. 고정 상태는
`dpkg --get-selections sl`에서도 확인할 수 있으며, 이 명령은 `sl hold`를 반환합니다.

연계 가이드에 명시되어 있지 않은 중요한 사실이 하나 있습니다. **고정(hold)은 자동 업그레이드만
막을 뿐, 명시적인 설치 요청까지 막지는 않습니다.** 업데이트가 대기 중인 고정 패키지에 대해
두 시뮬레이션을 비교해 보세요.

```bash
sudo apt-get -s upgrade | grep -A1 'kept back'
sudo apt-get -s install gzip | grep -A1 'held packages'
```

```text
The following packages have been kept back:
  gzip [...]
The following held packages will be changed:
  gzip
```

`upgrade`는 해당 패키지를 건너뛰지만, `install <package>`는 경고를 띄운 뒤 그대로 진행합니다.
즉 보류(hold)는 일괄 업그레이드로부터 패키지를 보호할 뿐, 관리자가 직접 내리는 명령까지
막아 주지는 않습니다. 고정을 해제하려면 `sudo apt-mark unhold <package>`를 실행하세요.

### APT가 기록하는 내용과 되돌릴 수 없는 작업

RHEL 계열과 가장 두드러지는 차이점은 **`dnf history undo`에 해당하는 기능이 없다는 것**입니다.
해당 하위 명령어 자체가 존재하지 않아서 `apt history`를 실행하면 `E: Invalid operation history`가
출력됩니다. 대신 두 개의 평문 로그 파일이 존재합니다. `/var/log/apt/history.log`는 입력한
명령어와 실행 주체를 포함한 APT 트랜잭션을 기록하고, `/var/log/dpkg.log`는 한 단계 아래로
내려가 모든 **상태 변화**를 기록합니다.

```bash
sudo tail -5 /var/log/apt/history.log
sudo grep cowsay-off /var/log/dpkg.log | head -3
```

```text
Start-Date: 2026-07-22  17:37:29
Commandline: apt-get remove -y cowsay-off
Requested-By: ansible (1001)
Remove: cowsay-off:amd64 (3.03+dfsg2-8)
End-Date: 2026-07-22  17:37:29
2026-07-22 17:36:57 install cowsay-off:all <none> 3.03+dfsg2-8
2026-07-22 17:36:57 status half-installed cowsay-off:all 3.03+dfsg2-8
2026-07-22 17:36:57 status unpacked cowsay-off:all 3.03+dfsg2-8
```

타임스탬프를 비교해 보세요. 17:36:57에 실행한 `dpkg -i`는 `dpkg.log`에는 기록되어 있지만
`history.log`에는 **없으며**, `history.log`에 처음 등장하는 항목은 17:37:05의
`apt-get install -f`입니다. 따라서 APT 로그만 보고 감사(audit)를 수행하면 수동으로 설치된
패키지를 모두 놓치게 됩니다. `undo` 기능이 없으므로 원상 복구는 마킹 정보를 활용해
진행합니다. `apt-mark showmanual`로 직접 요청한 패키지를 확인하고, 나머지는 `apt autoremove`로
정리합니다.

### 문제 해결 (트러블슈팅) 및 초기 상태 원복

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `E: Unable to locate package <p>`, 또는 `apt policy <p>`가 아무 출력도 없음 | 인덱스가 없거나 오래됨 | `sudo apt-get update` 후 `apt-cache policy <p>` 실행 |
| `dependency problems - leaving unconfigured` | 종속성 없이 `dpkg -i` 실행 | `sudo apt-get install -f` |
| `dpkg -l`에서 상태가 `iU`로 표시됨 | 패키지가 압축 해제만 되고 구성되지 않음 | `sudo apt-get install -f` |
| `WARNING: apt does not have a stable CLI interface` | 스크립트에서 `apt` 사용 | `apt-get` / `apt-cache` 사용 |
| `apt remove` 후에도 패키지가 남아 있음 | *auto* 표시가 되어 있고 직접 삭제 요청하지 않음 | `sudo apt autoremove` |
| 패키지가 업그레이드되지 않음 | 보류(hold)로 고정되어 있음 | `apt-mark showhold` 확인 후 `unhold` 실행 |
| `dpkg was interrupted` (연계 가이드 참고) | 설치 작업이 도중에 중단됨 | `sudo dpkg --configure -a` |

실습을 모두 원복하려면 시작 **전에** 앞서 확인한 세 숫자를 기록해 두고 다음 명령을
실행하세요.

```bash
sudo apt-mark unhold <package>         # 먼저 고정(hold) 해제
sudo apt-get purge -y <package>        # purge = 패키지 + 설정 파일 함께 삭제
sudo apt-get autoremove --purge -y     # 더 이상 필요 없는 종속성 정리
dpkg -l | grep -c '^ii' ; apt-mark showhold   # 초기 패키지 수와 일치, 보류(hold) 목록은 비어 있어야 함
```

더 안전하게 검증하려면 단순 개수 대신 전체 목록을 비교하세요. 작업 전후에
`dpkg -l | grep '^ii' | awk '{print $2}' | sort` 출력을 저장해 두고 `diff`로 비교하면
됩니다. 패키지 한 개가 추가되고 다른 한 개가 삭제되어도 총 개수는 동일하게 보일 수 있기
때문입니다.
