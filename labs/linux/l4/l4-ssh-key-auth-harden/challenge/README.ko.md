# 조용히 거부되는 SSH 키 인증

## 상황

서비스 사용자 `deploy`가 SSH 키로 로그인해야 하며, 공개 키는 이미
`~deploy/.ssh/authorized_keys`에 들어 있습니다. 하지만 `sshd`가 이 키를 거부하고 로그인에
실패합니다. 키 자체에는 문제가 없으며, 원인은 **권한**에 있습니다. `sshd`는 그룹이나 기타
사용자에게 쓰기 권한이 열려 있거나 해당 사용자가 소유하지 않은 `authorized_keys` 파일을
무시합니다.

핵심은 SSH 키 인증이 키 자체만큼이나 **소유권과 권한**에 크게 좌우된다는 점입니다. 주변 경로의
권한이 지나치게 열려 있거나 소유자가 잘못되어 있으면 `sshd`는 클라이언트 쪽에 아무런 설명 없이
`authorized_keys`를 조용히 거부하므로, 원인을 모른 채 몇 시간을 허비하기 쉽습니다.

자세한 절차는 연계 가이드(영문)에서 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/operate/ssh/ssh-keys/

## 과제 내용

### 미션

`deploy` 사용자의 키가 `authorized_keys`에 등록되어 있지만 `sshd`가 이를 거부하고 있습니다.
소유권과 권한을 올바르게 수정하세요.

### 목표 (기대 상태)

1. `deploy` 사용자가 존재해야 합니다.
2. `~deploy/.ssh` → 디렉터리, 권한 `0700`, 소유권 `deploy:deploy`여야 합니다.
3. `~deploy/.ssh/authorized_keys` → 권한 `0600`, 소유권 `deploy:deploy`여야 하며, 기존 키가 유지되어야 합니다.

### 제약 조건

- 키 내용은 변경하지 마세요. 소유권과 권한만 잘못되어 있습니다.
- 검증 과정에서는 명령 이력이 아니라 파일 시스템 상태(`stat`)를 직접 확인합니다.

### 검증

```bash
dsoxlab check l4-ssh-key-auth-harden
```
