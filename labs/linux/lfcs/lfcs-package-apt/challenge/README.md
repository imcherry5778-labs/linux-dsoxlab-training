# apt를 활용한 Debian 패키지 관리

## 상황

Debian/Ubuntu 시스템에서는 상위 수준 도구인 **apt**와 하위 수준 도구인 **dpkg**로
패키지를 관리합니다. 필요한 도구를 설치한 뒤 시스템 업그레이드 시 버전이 바뀌지
않도록 **고정**(hold)하고, 특정 파일이 어느 패키지에서 제공된 것인지 확인할 수
있어야 합니다.

핵심은 apt가 종속성과 함께 패키지를 관리하며 업그레이드에서 제외하도록 패키지 버전을
고정할 수 있고, 그 아래의 dpkg가 특정 파일의 소속 패키지를 알려 준다는 점입니다.
이는 RHEL 계열의 `dnf`와 `rpm`에 대응하는 Debian 계열 도구입니다.

연계 가이드의 방법 안내(영문):
https://www.stephane-robert.info/en/docs/linux/maintain/packages/apt/

## 과제 내용

### 미션

apt를 사용해 Debian 패키지를 설치하고 업그레이드되지 않도록 고정하세요.

### 목표 (기대 상태)

1. `tree` 패키지가 설치되어 있습니다.
2. `tree` 패키지가 보류(hold) 상태입니다(`apt-mark showhold` 목록에 표시됨).
3. `dpkg -S /usr/bin/tree` 실행 결과가 `tree`로 확인됩니다.

### 제약 조건

- `dnf`가 아니라 Debian 계열 도구인 `apt`/`dpkg`를 사용하세요.
- 검증 과정에서는 패키지 설치 상태와 보류(hold) 목록을 확인합니다.

### 검증

```bash
dsoxlab check lfcs-package-apt
```
