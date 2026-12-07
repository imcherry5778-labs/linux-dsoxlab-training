# 강제(enforcing) 모드의 SELinux가 접근을 차단할 때

## 상황

SELinux가 강제(`enforcing`) 모드로 동작하고 있습니다. 웹 애플리케이션에는 정책상 기본으로
차단되는 두 가지 권한이 필요합니다. 아웃바운드 네트워크 연결을 여는 것과 비표준 **8404/tcp**
포트에서 수신 대기하는 것입니다. SELinux를 비활성화하는 대신, 필요한 권한만 정확하게
영구적으로 허용하세요.

핵심은 SELinux 불리언(boolean)이 정책 스위치라는 점입니다. 실행 중에 켠 스위치는 영구
적용을 명시하지 않으면 재부팅 시 자동으로 원복됩니다. 한편 비표준 포트에는 반드시
**레이블**을 지정해야 합니다. 레이블이 없으면 제한된(confined) 서비스가 해당 포트에
바인딩할 수 없습니다.

자세한 절차는 연계 가이드(영문)에서 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/selinux/

## 과제 내용

### 미션

강제(`enforcing`) 모드의 SELinux 환경에서 애플리케이션이 동작할 수 있도록 불리언을 영구적으로
활성화하고 비표준 포트에 레이블을 지정하세요.

### 목표 (기대 상태)

1. `getsebool httpd_can_network_connect` → `on` 상태여야 하며, 재부팅 후에도 유지되어야 합니다(`-P`).
2. `8404/tcp` 포트에 `http_port_t` 레이블이 지정되어야 합니다(`semanage port -l`).

### 제약 조건

- SELinux를 **비활성화하지 마세요**(`setenforce 0` 또는 허용(`permissive`) 모드 전환 시 실패 처리됩니다).
- 검증 과정에서는 명령 이력이 아니라 `getsebool`과 `semanage port`의 실제 출력을 확인합니다.

### 검증

```bash
dsoxlab check l4-selinux-boolean-port
```
