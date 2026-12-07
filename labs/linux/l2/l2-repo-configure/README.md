# 실습 — .repo 파일로 dnf 리포지토리 구성

## 핵심 복습

[**dnf 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/maintain/packages/dnf/) (영문)

리포지토리는 `/etc/yum.repos.d/` 아래의 INI 형식 `.repo` 파일에 정의합니다. 주요 항목은 `[id]`, `name`, `baseurl`(또는 `mirrorlist`), `enabled`, `gpgcheck`, `gpgkey`입니다. 패키지의 서명 검증이 수행되도록 항상 `gpgcheck=1`을 유지하세요. `dnf repolist`는 활성화된 리포지토리를, `dnf repolist --all`은 구성된 모든 리포지토리를 표시합니다.

## 개념 및 실습 강의

아래 예제에서는 `/opt/depot-demo`에서 제공하는 `demo-local`이라는 **로컬** 리포지토리를 직접 구축하고 등록합니다. 실제 챌린지에서는 다른 이름과 다른 소스를 사용해 또 다른 리포지토리를 구성하게 됩니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 아래의 모든 출력 결과는 AlmaLinux 10.2(`dnf` 4.20.0)에서 직접 실행해 얻은 것입니다.

### dnf가 이미 알고 있는 리포지토리와 설정 위치

새 리포지토리를 추가하기 전에 현재 구성을 먼저 확인하세요. `dnf repolist`는 **활성화된** 리포지토리만 표시하며, `dnf repolist all`(또는 `--all`, 두 형식 모두 동작함)은 비활성화된 리포지토리와 함께 `status` 열을 추가로 표시합니다.

```bash
dnf repolist
dnf repolist all
```

```text
repo id                repo name                            status
appstream              AlmaLinux 10 - AppStream             enabled
baseos                 AlmaLinux 10 - BaseOS                enabled
crb                    AlmaLinux 10 - CRB                   enabled
extras                 AlmaLinux 10 - Extras                enabled
highavailability       AlmaLinux 10 - HighAvailability      disabled
[...]
```

패키지를 "찾을 수 없다"는 오류가 발생할 때 열에 아홉은 패키지가 실제로 없어서가 아니라 해당 리포지토리가 `disabled` 상태이기 때문입니다. 이러한 리포지토리는 `/etc/yum.repos.d/` 아래의 INI 파일(`almalinux-baseos.repo`, `almalinux-appstream.repo` 등)에 정의되어 있습니다. 파일 하나에 리포지토리별로 **여러 섹션**을 둘 수 있으며, dnf가 리포지토리 식별자로 사용하는 것은 파일 이름이 아니라 대괄호 안의 이름입니다.

```ini
[appstream]
name=AlmaLinux $releasever - AppStream
mirrorlist=https://mirrors.almalinux.org/mirrorlist/$releasever/appstream
enabled=1
gpgcheck=1
metadata_expire=86400
[...]
```

dnf는 `$releasever`(배포판 주 버전)와 `$basearch`(아키텍처) 두 변수를 자동으로 치환합니다. 소스는 직접 URL(`https://`, `http://`, `file://`)을 지정하는 `baseurl`이나, 조회할 미러 목록을 반환하는 URL을 지정하는 `mirrorlist`로 선언합니다. AlmaLinux가 기본 제공하는 리포지토리는 두 번째 방식을 사용합니다.

### 로컬 리포지토리 만들기

리포지토리는 RPM 패키지가 들어 있는 디렉터리와 그 내용을 설명하는 `repodata/` 하위 디렉터리로 이루어집니다. 이 `repodata/`를 생성하는 도구가 `createrepo_c`입니다. 먼저 `download` 플러그인을 사용해 패키지를 설치하지 않고 RPM 파일만 내려받습니다.

```bash
sudo dnf install -y createrepo_c
sudo mkdir -p /opt/depot-demo
cd /opt/depot-demo && sudo dnf download bc
sudo createrepo_c /opt/depot-demo
```

```text
Directory walk started
Directory walk done - 1 packages
Pool started (with 5 workers)
Pool finished
```

이제 디렉터리 안에 RPM 파일과 `repodata/` 하위 디렉터리가 생성되었습니다.

```bash
ls /opt/depot-demo /opt/depot-demo/repodata
```

```text
/opt/depot-demo:
bc-1.07.1-23.el10.x86_64.rpm  repodata

/opt/depot-demo/repodata:
5099fc6b...-filelists.xml.zst  e63494b7...-other.xml.zst
cd8a8c61...-primary.xml.zst    repomd.xml
```

`repomd.xml`은 dnf가 가장 먼저 읽는 인덱스 파일로, 패키지 목록이 담긴 `primary`를 포함해 나머지 세 파일을 가리킵니다.

> **왜 로컬 리포지토리를 사용할까요?** 내용을 직접 제어할 수 있고 시연이 네트워크에 의존하지 않기 때문입니다. 원격 리포지토리도 `file://` 대신 `http(s)://` 형식의 `baseurl`을 지정한다는 점만 다를 뿐 등록 방식은 완전히 동일합니다. 연계 가이드에서도 원격 리포지토리 예제를 확인할 수 있습니다.

### 리포지토리 등록 및 dnf 인식 여부 확인하기

`/etc/yum.repos.d/` 안에 설정 파일을 생성합니다. `.repo` 확장자는 필수이며(실제로 `.conf`로 이름을 바꾸면 `repolist`에서 사라짐을 확인했습니다), 파일 이름의 나머지 부분은 자유롭게 정할 수 있습니다.

```ini title="/etc/yum.repos.d/demo-local.repo"
[demo-local]
name=Depot local de demonstration
baseurl=file:///opt/depot-demo
enabled=1
gpgcheck=1
```

`file://` 구문에 주의하세요. `file://`이 스킴이고 `/opt/depot-demo`가 절대 경로이므로 슬래시가 총 세 개 들어갑니다. 이제 `dnf repolist`에 새 리포지토리가 표시되지만, 목록에 보인다고 해서 dnf가 실제로 사용할 수 있다는 뜻은 아닙니다. `-v` 옵션으로 실제 인식된 **패키지 개수**를 확인해야 진짜 검증이 됩니다.

```bash
dnf repolist
dnf repolist -v --repo demo-local
```

```text
Repo-id            : demo-local
Repo-pkgs          : 1
Repo-baseurl       : file:///opt/depot-demo
Repo-filename      : /etc/yum.repos.d/demo-local.repo
```

`Repo-pkgs : 1`은 dnf가 메타데이터를 정상적으로 읽고 패키지 1개를 찾았음을 뜻합니다. 머신에서 직접 검증한 중요한 차이가 있습니다. `baseurl`이 `repodata/`가 없는 디렉터리를 가리키더라도 해당 리포지토리는 `dnf repolist` 목록에 **여전히 나타나며**, dnf가 실제로 메타데이터를 읽으려 할 때 비로소 오류가 발생합니다.

### 메타데이터 캐시와 캐시가 실제와 다른 이유

dnf는 매 명령마다 메타데이터를 다시 읽지 않고 캐시에 저장해 둡니다. 리포지토리에 두 번째 패키지를 추가하고 인덱스를 갱신해 보겠습니다.

```bash
cd /opt/depot-demo && sudo dnf download dos2unix
sudo createrepo_c --update /opt/depot-demo
dnf repolist -v --repo demo-local | grep Repo-pkgs
```

```text
Repo-pkgs          : 1
```

디렉터리에는 패키지가 2개 들어 있는데 출력에는 여전히 1개로 표시됩니다. 캐시를 무효화한 뒤 다시 불러와야 합니다.

```bash
dnf clean metadata
dnf repolist -v --repo demo-local | grep Repo-pkgs
```

```text
Cache was expired
29 files removed
Repo-pkgs          : 2
```

> **`root`의 캐시와 일반 사용자 계정의 캐시는 서로 별개입니다.** 머신에서 직접 확인한 바에 따르면, `sudo dnf clean metadata`를 실행한 뒤 `sudo dnf repolist`는 패키지 2개를 표시했지만 비특권 계정의 `dnf repolist`는 여전히 1개를 표시했습니다. `root`의 캐시는 `/var/cache/dnf`에, 일반 사용자의 캐시는 `/var/tmp/dnf-<user>-<random>`에 저장됩니다. 따라서 **문제를 확인한 계정과 같은 계정으로** 캐시를 정리하세요.

`dnf makecache`는 다음 명령을 기다리지 않고 즉시 캐시를 다시 구축하며, `dnf clean all`은 한 걸음 더 나아가 다운로드한 RPM 파일까지 함께 삭제합니다.

### 핵심 주제: GPG 서명 검증

`gpgcheck=1`은 모든 RPM 패키지가 **RPM 데이터베이스에 등록된** 키로 서명되어 있어야 함을 강제합니다. 해당 키가 없으면 설치가 중단됩니다. 아래는 RPM 데이터베이스에서 AlmaLinux 키를 임시로 제거한 뒤 확인한 실제 오류 메시지입니다.

```bash
sudo dnf install -y --repo demo-local bc
```

```text
Downloading Packages:
Public key for bc-1.07.1-23.el10.x86_64.rpm is not installed
Error: GPG check FAILED
```

패키지는 정상적으로 다운로드되었으나 서명 검증 단계에서 dnf가 설치를 거부합니다. 아무것도 설치하지 않고 RPM 파일의 서명 상태를 확인하는 `rpm -K`는 반드시 알아 두어야 할 진단 도구입니다.

```bash
rpm -K /opt/depot-demo/bc-1.07.1-23.el10.x86_64.rpm
```

```text
bc-1.07.1-23.el10.x86_64.rpm: digests SIGNATURES NOT OK
```

키를 가져오는 방법은 두 가지입니다. 첫 번째는 `rpm --import`로 직접 수동 가져오기하는 방식입니다.

```bash
sudo rpm --import /etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux-10
rpm -qa gpg-pubkey --qf '%{NAME}-%{VERSION}-%{RELEASE} : %{SUMMARY}\n'
```

```text
gpg-pubkey-e37ed158-65785fa9 : Fedora (epel10) <epel@fedora...> key
gpg-pubkey-c2a1e572-668fe8ef : AlmaLinux OS 10 <packager@alma...> key
```

가져온 키는 RPM 데이터베이스에 `gpg-pubkey-*`라는 가상 패키지 형태로 저장되며, 이 명령으로 머신이 신뢰하는 키 목록을 조회할 수 있습니다. 키를 가져온 뒤에는 `rpm -K`가 `digests signatures OK`를 반환하고 설치도 정상적으로 진행됩니다.

두 번째 방법은 `.repo` 파일에 `gpgkey=` 항목을 추가해 dnf가 키를 자동으로 처리하도록 맡기는 것입니다. 이 지시문에는 URL을 지정하며, 서드파티 벤더가 공개한 키라면 `https://…`, 이미 디스크에 있는 키라면 `file://…` 형식을 사용합니다. 시스템에 기본 포함된 키는 `/etc/pki/rpm-gpg/` 아래에 있습니다(아래 예시의 `gpgkey=` 값에는 리포지토리 공개 키의 URL 또는 `file://` 경로를 넣습니다).

```ini
gpgkey=<URL ou file:// de la clé publique du dépôt>
```

이렇게 설정하면 dnf가 키를 가져와 정보를 표시하고 데이터베이스에 등록합니다.

```text
Importing GPG key 0xC2A1E572:
 Userid     : "AlmaLinux OS 10 <packager@almalinux.org>"
 Fingerprint: EE6D B7B9 8F5B F5ED D9DA 0DE5 DEE5 C11C C2A1 E572
 From       : /etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux-10
Key imported successfully
```

`-y` 옵션 없이 실행하면 dnf가 지문(fingerprint)을 표시한 뒤 **확인을 요청합니다**(`Is this ok [y/N]`). 이때 벤더가 공식 게시한 지문과 대조해야 합니다. 거부하면 `Didn't install any keys`에 이어 `Error: GPG check FAILED`가 출력됩니다. 터미널이 없는 비대화형 스크립트에서는 dnf가 자동으로 키를 가져오지 않고 아예 거부하며 `Refusing to automatically import keys when running unattended. Use "-y" to override.` 메시지를 표시합니다.

마지막으로, 당장은 동작하지만 절대 써서는 안 되는 잘못된 해결책이 있습니다. `gpgcheck=0`으로 설정하면 키가 없는 상태에서도 같은 패키지 설치가 성공합니다.

```text
Installed:
  bc-1.07.1-23.el10.x86_64
Complete!
```

하지만 아무런 검증도 이루어지지 않았습니다. 연계 가이드에서 강조하듯 `gpgcheck`가 꺼진 리포지토리는 전송 중 변조된 어떤 RPM이든 그대로 받아들입니다. `gpgcheck=0`은 문제를 고치는 것이 아니라 문제를 알려 줄 안전장치 자체를 없애 버리는 것입니다. 올바른 해결책은 언제나 적절한 공개 키를 가져오는 것입니다.

### 리포지토리 활성화, 비활성화 및 우선순위 조정

설정 파일을 직접 편집해도 되지만 `dnf config-manager`를 사용하면 오타 위험 없이 같은 작업을 처리할 수 있습니다. 이 도구는 `.repo` 파일을 직접 **다시 작성**합니다.

```bash
sudo dnf config-manager --set-disabled demo-local
dnf repolist all | grep demo-local
sudo dnf config-manager --set-enabled demo-local
```

```text
demo-local             Depot local de demonstration         disabled
```

그 밖의 지시문은 `--setopt`로 설정합니다. `--save`를 붙이면 변경 값이 파일에 영구 저장되고, `--save`를 생략하면 해당 명령 한 번에만 적용됩니다. 영구 변경과 일회성 적용이라는 서로 다른 목적에 맞게 선택하세요.

```bash
sudo dnf config-manager --setopt=demo-local.priority=10 --save
dnf config-manager --dump demo-local | grep -E '^(priority|enabled) '
```

```text
enabled = 1
priority = 10
```

`priority`는 **같은 패키지**를 제공하는 두 리포지토리 사이에서 우선순위를 결정합니다. **숫자가 작을수록** 우선순위가 높으며 기본값은 99입니다. `bc` 패키지는 `baseos`와 시연용 리포지토리 양쪽에 모두 존재하므로 두 방향을 모두 검증해 볼 수 있습니다.

```bash
sudo dnf info bc | grep -E '^(Name|Repository)'      # priority=10인 상태
sudo dnf config-manager --setopt=demo-local.priority=100 --save
sudo dnf info bc | grep -E '^(Name|Repository)'      # priority=100인 상태
```

```text
Name         : bc
Repository   : demo-local
[...]
Name         : bc
Repository   : baseos
```

디스크의 설정 파일을 건드리지 않고 명령 한 번에만 특정 리포지토리를 제외하거나 활성화하려면 `--disablerepo`와 `--enablerepo`를 사용하세요.

```bash
sudo dnf info bc --disablerepo=demo-local | grep Repository
```

```text
Repository   : baseos
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `Warning: failed loading '/etc/.../x.repo', skipping.` 출력 후 `repolist`에서 리포지토리가 사라짐 | INI 구문 오류(첫 `[section]` 이전의 줄, 닫히지 않은 대괄호 등). dnf는 **파일 전체**를 무시하면서도 종료 코드 0을 반환함 |
| `repolist`에는 표시되지만 모든 명령이 `Curl error (37)` / `Cannot download repomd.xml`로 실패함 | 잘못된 `baseurl`, 연결 불가 소스, 또는 `repodata/`가 없는 디렉터리(`createrepo_c` 실행 필요). 메시지에 실제 시도한 경로가 표시되므로 반드시 확인 |
| `Public key for <package>.rpm is not installed` / `Error: GPG check FAILED` | RPM 데이터베이스에 공개 키 누락: `rpm --import` 실행 또는 `.repo` 파일에 `gpgkey=` 추가 필요 |
| 리포지토리에 추가한 패키지가 보이지 않음 | 메타데이터 캐시 미갱신: `createrepo_c --update` 후 문제를 확인한 **동일한 계정**으로 `dnf clean metadata` 실행 필요 |
| `No such command: config-manager` | 플러그인 미설치: `sudo dnf install dnf-plugins-core` 실행 필요(AlmaLinux 10에는 기본 설치됨) |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo dnf remove -y bc
sudo rm -f /etc/yum.repos.d/demo-local.repo
sudo rm -rf /opt/depot-demo
sudo dnf clean all
```

`.repo` 파일을 삭제하면 리포지토리 목록에서는 사라지지만, 그 리포지토리에서 이미 설치한 패키지나 가져온 GPG 키까지 제거되지는 **않습니다**. 키는 앞서 조회한 이름을 사용해 일반 패키지처럼 `sudo rpm -e gpg-pubkey-c2a1e572-668fe8ef` 명령으로 삭제합니다. 단, 직접 추가한 키에만 이 작업을 수행하세요. 배포판 기본 키를 삭제하면 이후 모든 패키지 설치가 실패합니다.
