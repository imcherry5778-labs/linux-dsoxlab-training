# AppArmor: Debian의 강제 접근 제어(MAC)

## 상황

RHEL이 SELinux를 사용하는 반면 Debian과 Ubuntu는 **AppArmor**를 사용합니다. AppArmor는
바이너리가 수행할 수 있는 동작을 제한하는 프로그램별 프로필로 동작합니다. 각 프로필은
`enforce` 모드(강제, 위반 동작 차단) 또는 `complain` 모드(경고 기록, 위반 동작을
로그로만 남기는 프로필 조정용 학습 모드)로 실행됩니다.

핵심은 AppArmor를 프로필 단위로 제어할 수 있다는 점입니다. 다른 프로필은 건드리지
않은 채 특정 프로필 하나만 학습 모드로 전환하거나, 다시 `enforce` 모드로 되돌리거나,
아예 언로드할 수 있습니다. 이는 SELinux의 enforcing/permissive 모드에 대응하지만,
시스템 전체가 아니라 프로그램 단위로 적용됩니다.

연계 가이드의 방법 안내(영문):
https://www.stephane-robert.info/en/docs/linux/secure/apparmor/

## 과제 내용

### 미션

`ping` AppArmor 프로필을 `complain` 모드(경고 기록)로 전환하세요.

### 목표 (기대 상태)

1. AppArmor가 활성화되어 있으며 프로필이 로드되어 있습니다.
2. `ping` 프로필이 `complain` 모드입니다(`aa-status`).

### 제약 조건

- SELinux가 아니라 AppArmor 도구(`aa-complain`)를 사용하세요.
- AppArmor를 전역으로 비활성화하지 말고 이 프로필 하나만 전환하세요.
- 검증 과정에서는 `aa-status --json` 출력을 확인합니다.

### 검증

```bash
dsoxlab check lfcs-apparmor
```
