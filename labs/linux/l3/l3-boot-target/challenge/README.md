# 서버는 그래픽 인터페이스 없이 부팅해야 합니다

## 상황

누군가 이 머신의 기본 부팅 타깃을 **그래픽** 모드로 설정해 두었습니다. 서버에서는 불필요할 뿐만 아니라 리소스 낭비입니다. 텍스트 기반의 다중 사용자 부팅 상태로 되돌려 놓아야 합니다.

핵심은 이렇습니다. systemd **타깃**은 부팅 상태를 나타냅니다. `multi-user.target`은 GUI 없이 네트워크와 서비스만 실행하는 표준 서버 상태이며, `graphical.target`은 여기에 디스플레이 관리자를 추가합니다. 시스템은 이 중 하나를 기본 타깃으로 지정하며, 오직 이 지정만이 재부팅 후에도 유지됩니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/operate/reboot-shutdown/

## 과제 내용

### 미션

기본 부팅 타깃이 `graphical.target`으로 설정되어 있습니다. 서버용 타깃으로 되돌리세요.

### 목표 (기대 상태)

1. `systemctl get-default` → **`multi-user.target`**.

### 제약 조건

- `systemctl set-default` 명령을 사용하세요. 검증은 입력한 명령어가 아니라 **실제 기본 타깃**을 확인합니다.

### 검증

```bash
dsoxlab check l3-boot-target
```
