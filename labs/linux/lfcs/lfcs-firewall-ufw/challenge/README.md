# Debian 계열의 방화벽: ufw

## 상황

Debian과 Ubuntu에서 방화벽을 간편하게 다루는 프런트엔드 도구는 `ufw`(Uncomplicated
FireWall)입니다. 웹 서비스에 외부에서 접속할 수 있어야 하므로 SSH 접속 경로는 그대로
유지한 채 `http`를 개방하고 방화벽을 활성화해야 합니다.

핵심은 `ufw`가 `firewall-cmd`에 대응하는 Debian 계열 도구라는 점입니다. 원리는 같지만
문법이 의도적으로 매우 간결합니다. 방화벽은 등록된 규칙과 별개로 자체적인 활성/비활성
상태를 가지므로 두 가지가 모두 중요하며, 어떤 순서로 작업하느냐에 따라 현재 SSH 세션이
유지될지 끊길지가 결정됩니다.

연계 가이드의 방법 안내(영문):
https://www.stephane-robert.info/en/docs/linux/secure/ufw/

## 과제 내용

### 미션

SSH 접속을 유지한 상태에서 `http`를 허용하고 ufw 방화벽을 활성화하세요.

### 목표 (기대 상태)

1. ufw가 `active` 상태입니다(`ufw status`).
2. `http` / `80/tcp`가 허용되어 있습니다.
3. `OpenSSH`가 계속 허용되어 있습니다.

### 제약 조건

- `OpenSSH` 규칙은 **절대 삭제하지 마세요**. 관리 접속 경로이며 이미 허용되어 있습니다.
- `firewall-cmd`가 아니라 `ufw`(Debian)를 사용하세요.
- 검증 과정에서는 `ufw status` 출력을 확인합니다.

### 검증

```bash
dsoxlab check lfcs-firewall-ufw
```
