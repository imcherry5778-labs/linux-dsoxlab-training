# 실습 — dnf로 패키지 관리

## 핵심 복습

[**dnf 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/maintain/packages/dnf/) (영문)

`dnf install <pkg>`는 패키지와 그 종속성을 함께 설치하고, `dnf remove <pkg>`는 패키지를 제거합니다. `dnf list installed`와 `rpm -q <pkg>`는 설치된 패키지를 조회하며, `rpm -ql <pkg>`는 해당 패키지가 소유한 파일 목록을 출력합니다.

## 개념 및 실습 강의

아래 예제에서는 `httpd-tools`, `nano`, `bc`, `apr` 패키지를 다룹니다. 실제 챌린지에서는 다른 패키지를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설치 / 검증 / 조회 / 되돌리기 흐름을 익히는 것입니다.

이 강의의 모든 출력 결과는 실습 머신과 동일한 계열인 **AlmaLinux 10.2**(`dnf` 4.20.0) 환경에서 직접 실행해 기록한 것입니다.

### 현재 머신 상태 확인하기

작업을 시작하기 전에 먼저 세 가지를 확인합니다. 현재 DNF 버전은 무엇인지, 어떤 리포지토리가 활성화되어 있는지, 그리고 설치된 패키지가 몇 개인지 확인하세요.

```bash
dnf --version | head -1
dnf repolist
rpm -qa | wc -l
```

이 문서를 작성한 머신에서의 출력 결과는 다음과 같습니다.

```text
4.20.0
repo id                          repo name
appstream                        AlmaLinux 10 - AppStream
baseos                           AlmaLinux 10 - BaseOS
crb                              AlmaLinux 10 - CRB
extras                           AlmaLinux 10 - Extras
415
```

이 초기 패키지 수는 이후 비교의 기준점이 됩니다. 패키지를 설치했다가 취소한 뒤에는 반드시 이 숫자로 되돌아와야 합니다. 작업 후 불필요한 잔여물이 남지 않았음을 입증하는 가장 확실한 근거이기 때문입니다.

`dnf repolist`는 **활성화된** 리포지토리만 표시합니다. 패키지를 찾을 수 없는 경우 열에 아홉은 리포지토리가 비활성화되어 있기 때문이며, `dnf repolist all`을 실행하면 상태(status) 열까지 함께 확인할 수 있습니다.

```bash
dnf repolist all
```

```text
repo id                      repo name                                  status
appstream                    AlmaLinux 10 - AppStream                   enabled
appstream-debuginfo          AlmaLinux 10 - AppStream - Debug           disabled
baseos                       AlmaLinux 10 - BaseOS                      enabled
crb                          AlmaLinux 10 - CRB                         enabled
highavailability             AlmaLinux 10 - HighAvailability            disabled
```

> **연계 가이드에서는 `crb`를 기본 비활성화 상태로 제공되는 리포지토리로 소개하며, `dnf config-manager --set-enabled crb` 명령으로 활성화하도록 안내합니다.** 그러나 이 실습의 AlmaLinux 10.2 환경에서는 **이미 활성화**되어 있어, 별도로 설정하지 않아도 `dnf repolist all`에서 `enabled`로 표시됩니다. 활성화 명령을 실행하기 전에 먼저 상태를 확인하세요. 이 환경에서는 추가로 활성화할 필요가 없습니다.

### 패키지 설치 및 확인하기

`dnf`는 매번 종속성을 새로 계산해 실행 계획을 먼저 보여 줍니다. `--assumeno` 옵션을 붙이면 마지막 확인 질문에 자동으로 "아니요(no)"라고 답하므로, 시스템을 전혀 변경하지 않고도 요약 내용만 미리 읽어 볼 수 있습니다.

```bash
sudo dnf install --assumeno httpd-tools
```

```text
================================================================================
 Package               Arch        Version                 Repository      Size
================================================================================
Installing:
 httpd-tools           x86_64      2.4.63-13.el10_2.4      appstream       82 k
Installing dependencies:
 apr                   x86_64      1.7.5-3.el10            appstream      127 k
 apr-util              x86_64      1.6.3-23.el10_1         appstream       97 k
Installing weak dependencies:
 apr-util-lmdb         x86_64      1.6.3-23.el10_1         appstream       13 k
 apr-util-openssl      x86_64      1.6.3-23.el10_1         appstream       15 k

Transaction Summary
================================================================================
Install  5 Packages
Operation aborted.
```

패키지 하나를 요청했는데 다섯 개가 설치됩니다. 이것이 바로 패키지 관리자를 사용하는 핵심 이유입니다. 요약 화면은 반드시 구분해서 읽어야 할 세 영역으로 나뉩니다. 사용자가 직접 요청한 패키지(`Installing:`), 동작에 **필수적인** 종속성(`Installing dependencies:`), 그리고 **필수는 아니지만 권장되는** 약한 종속성(`Installing weak dependencies:`)입니다.

이제 실제로 설치해 보겠습니다.

```bash
sudo dnf install -y httpd-tools
```

```text
Installed:
  apr-1.7.5-3.el10.x86_64               apr-util-1.6.3-23.el10_1.x86_64
  apr-util-lmdb-1.6.3-23.el10_1.x86_64  apr-util-openssl-1.6.3-23.el10_1.x86_64
  httpd-tools-2.4.63-13.el10_2.4.x86_64

Complete!
```

> **`-y`에는 대가가 따릅니다.** 연계 가이드에서도 분명히 경고하듯, 이 옵션은 스크립트와 CI 환경에서는 필수적이지만 대화형 작업에서는 위험합니다. 요약을 읽지 않고 곧바로 진행하기 때문에 작업 도중 다른 패키지가 **제거**되는 상황을 놓칠 수 있기 때문입니다. 운영 서버에서는 먼저 `-y` 없이(또는 `--assumeno`와 함께) 실행해 `Removing` 항목이 있는지 반드시 확인하세요.

`Complete!` 메시지는 아무것도 증명하지 못합니다. 트랜잭션이 끝났다는 뜻일 뿐, 원하는 상태가 되었는지 보장하지 않기 때문입니다. 설치 여부를 확인하는 두 가지 검증 명령어는 다음과 같습니다.

```bash
rpm -q httpd-tools
dnf list installed httpd-tools
```

```text
httpd-tools-2.4.63-13.el10_2.4.x86_64
Installed Packages
httpd-tools.x86_64                 2.4.63-13.el10_2.4                 @appstream
```

`rpm -q`는 로컬 RPM 데이터베이스를 조회해 전체 **NEVRA**(이름, 버전, 릴리스, 아키텍처)를 반환합니다. `dnf list installed`는 여기에 오른쪽 열로 **원본 리포지토리**(여기서는 `@appstream`)를 함께 표시합니다. 앞의 `@` 기호는 아직 설치되지 않고 사용 가능하기만 한 패키지의 단순 리포지토리 이름과 달리 이미 설치된 패키지임을 나타냅니다.

패키지가 설치되어 있지 않으면 `rpm -q`는 이를 명확히 알리고 오류 코드로 종료합니다.

```bash
rpm -q httpd-tools
```

```text
package httpd-tools is not installed
```

### 알맞은 패키지 찾기

작업의 절반은 패키지의 **정확한 이름**을 찾는 데 있습니다. 연계 가이드에서도 강조하고 실무에서도 확인되는 핵심은 `search`와 `provides`가 탐색하는 대상이 서로 다르다는 점입니다.

`dnf search`는 패키지의 **이름과 요약**(summary)에서 검색합니다.

```bash
dnf search apache
```

```text
======================== Name & Summary Matched: apache ========================
ant-apache-bcel.noarch : Optional apache bcel tasks for ant
apache-commons-cli-javadoc.noarch : API documentation for apache-commons-cli
```

이 명령어의 한계를 직접 한 번 체감해 보는 것이 좋습니다. `search`로 **명령어** 이름을 찾아보겠습니다.

```bash
dnf search htpasswd
```

```text
No matches found.
```

하지만 `htpasswd`는 실제로 존재하며 이를 제공하는 패키지도 있습니다. `search`는 패키지의 **내부 파일 목록**을 보지 못합니다. 파일 목록을 인덱싱해 검색하는 명령어는 `provides`이며, `command not found` 오류 앞에서 문제를 해결해 주는 도구가 바로 이것입니다.

```bash
command -v htpasswd          # 출력 없음, 종료 코드 1
dnf provides "*/bin/htpasswd"
```

```text
httpd-tools-2.4.63-13.el10.x86_64 : Tools for use with the Apache HTTP Server
Repo        : appstream
Matched from:
Filename    : /usr/bin/htpasswd

httpd-tools-2.4.63-13.el10_2.1.x86_64 : Tools for use with the Apache HTTP Server
Repo        : appstream
Matched from:
Filename    : /usr/bin/htpasswd
```

출력 결과에서 두 가지 세부 사항에 주목해야 합니다. 첫째, 같은 패키지의 **여러 버전**이 함께 나열됩니다. 리포지토리가 이전 버전 이력을 보관하기 때문이며, 실제 설치 시에는 가장 높은 버전이 선택됩니다. 둘째, 해당 패키지가 이미 설치되어 있다면 항목 중 하나에 `Repo : @System`이 표시되는데, 이는 원격 리포지토리가 아니라 로컬 RPM 데이터베이스를 뜻합니다.

`*/bin/htpasswd` 패턴은 단순한 장식이 아닙니다. 불완전하거나 부정확한 경로를 입력하면 `dnf`가 검색에 실패하면서 스스로 해결 방법까지 안내해 줍니다.

```text
Error: No matches found. If searching for a file, try specifying the full path
or using a wildcard prefix ("*/") at the beginning.
```

패키지 이름을 찾았다면 설치하기 **전에** `dnf info`로 버전, 크기, 리포지토리, 라이선스, 설명 등의 상세 정보를 확인합니다.

```bash
dnf info bc
```

```text
Size         : 125 k
Source       : bc-1.07.1-23.el10.src.rpm
Repository   : baseos
Summary      : GNU's bc (a numeric processing language) and dc (a calculator)
License      : GPL-3.0-or-later
```

세 가지 질문의 구분을 기억하세요. 키워드로 찾을 때는 `search`, 파일이나 명령어로 찾을 때는 `provides`, 이미 이름을 알고 있는 패키지의 상세 정보를 볼 때는 `info`를 사용합니다.

### 설치하지 않고 메타데이터 조회하기

`dnf repoquery`는 **리포지토리 메타데이터**를 대상으로 동작합니다. 시스템에는 전혀 손을 대지 않으므로 위험한 작업을 수행하기 전에 사전 조사 도구로 활용하기에 가장 적합합니다.

```bash
dnf repoquery --requires httpd-tools
```

```text
libapr-1.so.0()(64bit)
libaprutil-1.so.0()(64bit)
libcrypt.so.2()(64bit)
libssl.so.3(OPENSSL_3.0.0)(64bit)
rtld(GNU_HASH)
```

종속성은 패키지 이름이 아니라 **기능(capability)** 단위(여기서는 공유 라이브러리)로 기록되며, DNF가 각 기능을 제공하는 패키지로 변환해 연결합니다. 입력한 명령어에는 전혀 등장하지 않았던 `apr`과 `apr-util`이 설치 요약에 나타난 이유가 바로 여기에 있습니다.

반대 방향의 질문은 라이브러리를 제거하기 **전에** 반드시 확인해야 합니다.

```bash
dnf repoquery --whatrequires apr-util
```

```text
apr-util-devel-0:1.6.3-23.el10_1.x86_64
apr-util-ldap-0:1.6.3-23.el10_1.x86_64
apr-util-openssl-0:1.6.3-23.el10_1.x86_64
```

마지막으로 `dnf repoquery --userinstalled`는 **사용자가 직접 요청해 설치한 패키지**와 종속성으로 함께 들어온 패키지를 구분해 줍니다. 이 구분은 단순한 표시상의 차이가 아니라, 곧 살펴볼 `remove`의 동작 방식에 직접적인 영향을 미칩니다.

### 패키지 구성 파일과 파일의 소속 패키지 확인하기

`rpm`은 이미 설치된 항목에 대한 로컬 질의에 답합니다. 일상적인 운영에서는 두 가지 옵션만으로도 충분합니다.

`rpm -ql`은 패키지가 **제공하는 파일 목록**을 출력합니다.

```bash
rpm -ql httpd-tools
```

```text
/usr/bin/ab
/usr/bin/htdbm
/usr/bin/htdigest
/usr/bin/htpasswd
/usr/bin/httxt2dbm
/usr/bin/logresolve
/usr/share/doc/httpd-tools/LICENSE
/usr/share/man/man1/htpasswd.1.gz
```

`rpm -qf`는 반대로 동작합니다. 디스크에 존재하는 파일 경로를 기준으로 그 파일을 **소유한 패키지** 이름을 알려 줍니다.

```bash
rpm -qf /usr/bin/htpasswd
```

```text
httpd-tools-2.4.63-13.el10_2.4.x86_64
```

`dnf provides`와 혼동하지 마세요. `rpm -qf`는 로컬 머신만 확인하며 해당 파일이 실제로 존재해야 합니다. 반면 `dnf provides`는 리포지토리를 조회하므로 한 번도 설치한 적 없는 패키지에 대해서도 답을 찾을 수 있습니다. 전자는 시스템 감사에, 후자는 설치 준비에 사용합니다.

`rpm -qi`는 패키지의 출처를 증명하는 **서명**(signature)을 포함해 전체 메타데이터를 보여 줍니다.

```bash
rpm -qi httpd-tools | head -12
```

```text
Name        : httpd-tools
Version     : 2.4.63
Release     : 13.el10_2.4
Architecture: x86_64
Install Date: Wed 22 Jul 2026 02:37:49 PM UTC
Signature   :
              RSA/SHA256, Wed 01 Jul 2026 11:37:13 AM UTC, Key ID dee5c11cc2a1e572
Source RPM  : httpd-2.4.63-13.el10_2.4.src.rpm
```

`Source RPM` 줄은 유용한 단서를 제공합니다. `httpd-tools`가 `httpd` 소스 패키지로부터 빌드되었다는 뜻입니다. 하나의 소스 패키지에서 여러 개의 바이너리 패키지가 만들어지는 경우가 흔합니다.

### `dnf list installed`와 `rpm -qa`의 차이

두 명령어 모두 설치된 패키지를 나열하므로 서로 완전히 같은 것처럼 여겨지곤 하지만 그렇지 않습니다. 개수를 비교해 보겠습니다.

```bash
dnf list installed | tail -n +2 | wc -l
rpm -qa | wc -l
```

```text
415
416
```

패키지 하나만큼 차이가 납니다. 그 정체는 다음 명령으로 찾을 수 있습니다.

```bash
rpm -qa | grep gpg-pubkey
```

```text
gpg-pubkey-c2a1e572-668fe8ef
```

`gpg-pubkey`는 **가상 패키지**(pseudo-package)입니다. RPM 데이터베이스가 가져온 GPG 키를 이 형태로 보관하며, 어떤 리포지토리에도 속하지 않고 실제 파일도 포함하지 않습니다. `rpm -qa`는 데이터베이스를 있는 그대로 읽기 때문에 이를 표시하지만, `dnf list installed`는 리포지토리 패키지 단위로 다루므로 표시하지 않습니다.

핵심을 정리하면 `rpm -qa`는 RPM 데이터베이스의 원시(raw) 목록이고, `dnf list installed`는 원본 리포지토리 정보가 덧붙여진 목록입니다. 빠짐없는 전체 감사를 위해서는 `rpm -qa`를, 패키지가 어느 리포지토리에서 왔는지 확인하려면 `dnf list installed`를 사용하세요.

### 제거: `dnf remove`가 지우는 것과 남기는 것

RHEL 및 파생 배포판에서는 `clean_requirements_on_remove` 옵션이 기본으로 활성화되어 있어 `dnf remove`가 **고아 상태가 된 종속성까지 자동으로 정리**합니다. 설정 파일에서 이를 직접 확인할 수 있습니다.

```bash
cat /etc/dnf/dnf.conf
```

```text
[main]
gpgcheck=1
installonly_limit=3
clean_requirements_on_remove=True
best=True
skip_if_unavailable=False
```

앞서 설치했던 패키지 다섯 개를 대상으로 직접 확인해 보겠습니다.

```bash
sudo dnf remove -y httpd-tools
rpm -qa | wc -l
```

```text
Removed:
  apr-1.7.5-3.el10.x86_64                 apr-util-1.6.3-23.el10_1.x86_64
  apr-util-lmdb-1.6.3-23.el10_1.x86_64    apr-util-openssl-1.6.3-23.el10_1.x86_64
  httpd-tools-2.4.63-13.el10_2.4.x86_64

Complete!
415
```

패키지 하나만 지정했는데 다섯 개가 모두 제거되어 초기 패키지 수로 정확히 돌아왔습니다.

이제 실제로 자주 마주치는 함정을 살펴보겠습니다. 같은 설치 과정을 반복하되, 이번에는 사전에 `apr`을 **명시적으로** 먼저 설치해 보겠습니다.

```bash
sudo dnf install -y apr
sudo dnf install -y httpd-tools     # 이제 패키지 4개만 설치됨
sudo dnf remove -y httpd-tools
rpm -q apr
rpm -qa | wc -l
```

```text
Removed:
  apr-util-1.6.3-23.el10_1.x86_64          apr-util-lmdb-1.6.3-23.el10_1.x86_64
  apr-util-openssl-1.6.3-23.el10_1.x86_64  httpd-tools-2.4.63-13.el10_2.4.x86_64

apr-1.7.5-3.el10.x86_64
416
```

`apr`이 그대로 남아 머신의 패키지 수가 415개가 아니라 416개가 되었습니다. DNF가 `apr`을 지우지 않고 남겨 둔 이유는 **사용자의 요청으로 설치된 패키지**로 표시되어 있기 때문입니다.

```bash
dnf repoquery --userinstalled | grep '^apr'
```

```text
apr-0:1.7.5-3.el10.x86_64
```

이 섹션의 핵심 교훈은 **`dnf remove`가 머신을 반드시 이전 상태로 되돌려 주지는 않는다**는 점입니다. 지정한 패키지와 고아 종속성은 지우지만, 사용자가 직접 요청했던 패키지는 결코 제거하지 않습니다. 같은 이유로 `dnf autoremove`를 실행해도 결과는 달라지지 않습니다.

```bash
sudo dnf autoremove --assumeno
```

```text
Dependencies resolved.
Nothing to do.
Complete!
```

### 트랜잭션 이력: 확인 후 되돌리기

DNF는 **모든 트랜잭션**을 기록하며 이를 역순으로 되돌릴 수 있습니다. 단순한 설치 도구와 DNF를 가르는 핵심 차이점이자, 작업을 깔끔하게 취소할 때 사용해야 하는 올바른 도구입니다.

```bash
sudo dnf history list
```

```text
ID     | Command line             | Date and time    | Action(s)      | Altered
-------------------------------------------------------------------------------
    13 | remove -y httpd-tools    | 2026-07-22 14:38 | Removed        |    4
    12 | install -y httpd-tools   | 2026-07-22 14:38 | Install        |    4
    11 | install -y apr           | 2026-07-22 14:38 | Install        |    1
    10 | history undo -y 8        | 2026-07-22 14:38 | Removed        |    1
     9 | remove -y nano           | 2026-07-22 14:38 | Removed        |    1
     8 | install -y nano bc       | 2026-07-22 14:38 | Install        |    2
```

각 행에는 식별자(ID), 실제 입력된 **명령줄**, 실행 일시, 변경된 패키지 수가 기록됩니다. 되돌리기 작업 자체도 이력에 남는다는 점(ID 10)에 주목하세요. 이력은 덮어쓰지 않고 계속 누적됩니다.

되돌리기를 실행하기 전에 먼저 **상세 내역을 확인**하세요.

```bash
sudo dnf history info 8
```

```text
Transaction ID : 8
Begin time     : Wed 22 Jul 2026 02:38:34 PM UTC
User           :  <ansible>
Return-Code    : Success
Command Line   : install -y nano bc
Packages Altered:
    Install bc-1.07.1-23.el10.x86_64 @baseos
    Install nano-8.1-3.el10.x86_64   @baseos
```

이제 **누가**, **언제**, 어떤 종료 코드로, 정확히 어떤 패키지를 변경했는지 한눈에 알 수 있습니다. `dnf remove`만으로는 결코 얻을 수 없는 정보입니다.

두 접근 방식의 차이는 이 트랜잭션에서 분명하게 드러납니다. `remove`는 사용자가 이름을 적은 패키지만 되돌립니다.

```bash
sudo dnf remove -y nano
rpm -q nano bc
```

```text
package nano is not installed
bc-1.07.1-23.el10.x86_64
```

`bc`가 여전히 남아 있어 트랜잭션 8의 절반만 취소된 상태입니다. 반면 `undo`는 트랜잭션 전체를 되돌립니다.

```bash
sudo dnf history undo -y 8
```

```text
Removed:
  bc-1.07.1-23.el10.x86_64

Complete!
Warning, the following problems occurred while running a transaction:
  Package nevra "nano-8.1-3.el10.x86_64" not installed for action "Removed".
```

이 짧은 출력 하나에 두 가지 교훈이 담겨 있습니다. 첫째, `undo`는 미처 지우지 못했던 `bc`를 정확히 제거했습니다. 둘째, 트랜잭션의 일부가 이미 취소된 상태라도 **실패하지 않고 경고만 출력**합니다. 즉, 일부만 정리된 상태에서도 안전하게 실행할 수 있습니다.

`undo`는 설치 작업에만 국한되지 않습니다. 연계 가이드에 따르면 **업그레이드된 패키지는 이전 버전으로 다운그레이드**되므로, 업데이트 이후 서비스에 장애가 발생했을 때 훌륭한 안전망 역할을 합니다. (이 강의에서는 실제 업데이트를 수행하지 않으며, 해당 내용은 연계 가이드를 참고한 것입니다.)

> **습관으로 익히기: 작업 전 `dnf history list`, 작업 후 `dnf history undo <ID>`.** 첫 명령을 실행하기 전에 가장 높은 트랜잭션 ID를 적어 두면, 무엇을 어디까지 되돌려야 하는지 정확히 알 수 있습니다.

### 적용하지 않고 업데이트 확인하기

전체 업데이트는 서비스 재시작을 수반하므로 별도로 계획을 세워 진행해야 하는 작업입니다. 따라서 실행하기 전에 항상 먼저 **조회**부터 시작합니다. 시스템을 전혀 변경하지 않고 업데이트를 확인하는 두 가지 명령어는 다음과 같습니다.

```bash
dnf check-update
```

```text
almalinux-gpg-keys.x86_64              10.2-21.el10                    baseos
c-ares.x86_64                          1.34.6-2.el10_2                 baseos
cloud-init.noarch                      24.4-7.el10_2.1                 appstream
coreutils.x86_64                       9.5-8.el10_2                    baseos
dracut.x86_64                          107-8.el10_2                    baseos
```

```bash
dnf updateinfo summary
```

```text
Updates Information Summary: available
    31 Security notice(s)
         2 Critical Security notice(s)
        20 Important Security notice(s)
         6 Moderate Security notice(s)
         3 Low Security notice(s)
Security: kernel-core-6.12.0-211.34.1.el10_2.x86_64 is an installed security update
Security: kernel-core-6.12.0-211.7.3.el10_2.x86_64 is the currently running version
```

마지막 두 줄은 매우 중요한 사실을 알려 줍니다. 보안 패치가 적용된 새 커널이 **설치**되어 있지만, 머신은 여전히 이전 커널로 실행 중입니다. 디스크에 설치된 보안 패치는 재부팅을 마치기 전까지 실제로 적용된 것이 아닙니다.

연계 가이드에 따르면 이후 단계는 이 강의에서는 **실행하지 않는**(시스템 전체를 변경하기 때문) 세 가지 명령어로 이어집니다. `sudo dnf upgrade`는 전체 패키지를 업데이트하고, `sudo dnf upgrade --security`는 보안 패치만 선별 적용하며, `dnf needs-restarting -r`은 "재부팅이 필요한지" 여부를 알려 줍니다. 또한 연계 가이드에서는 APT 사용 경험과 달리 DNF에서는 **`update`와 `upgrade`가 동일한 명령어의 두 가지 이름**이라는 점도 짚어 줍니다.

### DNF 로그 저장 위치

매우 흔한 실수 중 하나는 `journalctl`에서 DNF 실행 기록을 찾는 것입니다. `journalctl`에는 DNF 로그가 없으며, 명령어 자체도 그 이유를 명확히 알려 주지 않습니다.

```bash
journalctl -u dnf
```

```text
-- No entries --
```

이 메시지는 "아무 일도 일어나지 않았다"가 아니라 "해당 유닛이 존재하지 않는다"는 뜻입니다. 다음 명령으로 확인할 수 있습니다.

```bash
systemctl list-unit-files | grep -i dnf
```

```text
dnf-makecache.service                        static          -
dnf-system-upgrade-cleanup.service           static          -
dnf-system-upgrade.service                   disabled        disabled
dnf-makecache.timer                          enabled         enabled
```

`dnf.service`는 존재하지 않으며, 등록된 유닛은 메타데이터 캐시와 버전 업그레이드 관련 유닛뿐입니다. DNF는 로그를 **일반 텍스트 파일**(flat file)에 기록합니다.

```bash
sudo ls -l /var/log/dnf*.log
```

```text
-rw-r--r--. 1 root root  25082 Jul 22 14:39 /var/log/dnf.librepo.log
-rw-r--r--. 1 root root 108238 Jul 22 14:39 /var/log/dnf.log
-rw-r--r--. 1 root root   8432 Jul 22 14:39 /var/log/dnf.rpm.log
```

| 파일 | 기록 내용 | 확인 시점 |
|---|---|---|
| `/var/log/dnf.log` | DNF 실행 흐름, 종속성 해결, 플러그인 동작 | 명령이 실패하거나 예상과 다르게 동작할 때 |
| `/var/log/dnf.rpm.log` | 실제 RPM 작업: `Install`, `Upgrade`, `Erase` | 디스크에서 **실제로** 변경된 내역을 확인할 때 |
| `/var/log/dnf.librepo.log` | 다운로드, 미러 서버, 네트워크 오류 | 리포지토리에 연결할 수 없거나 속도가 느릴 때 |

감사를 진행할 때 가장 읽기 쉬운 파일은 `dnf.rpm.log`입니다. 변경된 패키지마다 타임스탬프가 찍힌 한 줄씩 기록됩니다.

```bash
sudo tail -4 /var/log/dnf.rpm.log
```

```text
2026-07-22T14:38:59+0000 SUBDEBUG Erase: httpd-tools-2.4.63-13.el10_2.4.x86_64
2026-07-22T14:38:59+0000 SUBDEBUG Erase: apr-util-1.6.3-23.el10_1.x86_64
2026-07-22T14:38:59+0000 SUBDEBUG Erase: apr-util-lmdb-1.6.3-23.el10_1.x86_64
2026-07-22T14:38:59+0000 SUBDEBUG Erase: apr-util-openssl-1.6.3-23.el10_1.x86_64
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| 패키지가 존재하는데도 `No match for argument: <package>` 발생 | 오래된 메타데이터 또는 비활성화된 리포지토리 | `sudo dnf clean all && sudo dnf makecache` 실행 후 `dnf repolist all` 확인 |
| `dnf search <command>` 결과가 없음 | `search`는 패키지 내부 파일 목록을 조회하지 않음 | `dnf provides "*/bin/<command>"` 사용 |
| `Error: No matches found. ... using a wildcard prefix` 발생 | `provides`에 불완전한 경로 전달 | 전체 경로를 지정하거나 `*/` 접두사 패턴 사용 |
| `No such command: config-manager` 발생 | 플러그인 누락(최소 설치 환경) | `sudo dnf install dnf-plugins-core` 설치 |
| `journalctl -u dnf` 결과가 비어 있음 | `dnf.service` 유닛이 존재하지 않음 | `/var/log/dnf.log`와 `/var/log/dnf.rpm.log` 확인 |
| 상위 패키지를 `dnf remove`해도 함께 설치된 패키지가 남음 | 해당 패키지가 *userinstalled* 상태로 표시되어 있음 | `dnf repoquery --userinstalled`로 확인한 뒤 `dnf history undo <ID>` 실행 |
| `rpm -qa`와 `dnf list installed`의 패키지 수가 다름 | `gpg-pubkey` 가상 패키지 때문 | 정상 동작: `rpm -qa \| grep gpg-pubkey`로 확인 |
| 트랜잭션으로 시스템에 문제가 발생함 | | `dnf history info <ID>`로 내역 확인 후 `sudo dnf history undo <ID>`로 되돌리기 |

### 실습 환경 원복

작업을 시작하기 **전에** 현재 트랜잭션 ID를 기록해 두고, `remove`를 여러 번 실행하는 대신 트랜잭션을 역순으로 되돌리세요.

```bash
sudo dnf history list | head -5      # 작업 전: 가장 높은 ID 기록
# ... 실습 작업 수행 ...
sudo dnf history undo -y <ID>        # 트랜잭션 하나당 undo 한 번 실행
rpm -qa | wc -l                      # 초기 패키지 수로 돌아와야 함
```

최종 검증 기준은 설치된 패키지 수입니다. 초기 값으로 돌아오지 않았다면 아직 취소되지 않은 트랜잭션이 남아 있거나, 사용자가 명시적으로 요청해 설치한 패키지가 그대로 남아 있는 것입니다.
