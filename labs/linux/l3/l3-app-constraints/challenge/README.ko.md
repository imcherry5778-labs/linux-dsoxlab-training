# 애플리케이션의 리소스 상한 높이기

## 상황

**`appuser`** 계정으로 실행되는 서비스가 수천 개의 파일을 열면서 기본 열린 파일 수 제한에 계속 부딪히고 있습니다. 이 계정의 `nofile` 제한을 높여야 하며, 현재 셸에서만 임시로 적용되는 것이 아니라 새로 열리는 모든 세션에서도 영구적으로 유지되도록 설정해야 합니다.

핵심은 이렇습니다. 셸 내부에서 직접 조정한 제한은 해당 셸에서만 유지됩니다. 영구적인 정책은 별도의 설정 위치에 선언해야 하며, 각 세션이 열릴 때 적용됩니다. 또한 두 가지 값이 함께 존재합니다. 기본적으로 적용되는 소프트 제한(soft limit)과 사용자가 스스로 올릴 수 있는 최대 상한인 하드 제한(hard limit)입니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/operate/processes/resource-limits/

## 과제 내용

### 미션

`appuser` 계정의 열린 파일 수 제한을 영구적으로 높이세요.

### 목표 (기대 상태)

1. `/etc/security/limits.d/`의 드롭인(drop-in) 파일에 `appuser` 계정의 `nofile` 제한이 설정되어 있습니다.
2. 실제 적용 값: `su - appuser -c 'ulimit -Sn'` → **4096** (소프트 제한).
3. 실제 적용 값: `su - appuser -c 'ulimit -Hn'` → **8192** (하드 제한).

### 제약 조건

- `/etc/security/limits.d/appuser.conf` 파일을 편집하세요. 검증은 입력한 명령어가 아니라 로그인 세션에서 pam_limits를 통해 **실제로 적용된** 제한 값을 확인합니다.

### 검증

```bash
dsoxlab check l3-app-constraints
```
