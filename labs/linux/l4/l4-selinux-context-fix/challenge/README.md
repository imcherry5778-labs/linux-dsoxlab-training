# 올바른 콘텐츠, 잘못된 레이블

## 상황

사용자 정의 디렉터리 `/srv/labweb`에 웹 콘텐츠가 배치되어 있지만, 강제(`enforcing`) 모드의
SELinux 환경에서는 제한된 웹 서버가 이 파일을 읽을 수 없습니다. 파일이 `/srv`에서 상속받은
잘못된 타입을 가지고 있기 때문입니다. 컨텍스트를 재레이블링(relabel)하되, 일회성 임시 조치에
그치지 않고 전체 재레이블링이나 재부팅 후에도 수정 사항이 **유지되도록** 구성하세요.

핵심은 파일에 수동으로 부여한 레이블이 시스템의 다음 재레이블링 시 모두 초기화된다는 점입니다.
RHCSA에서 요구하는 영구적인 해결 방법은 해당 경로가 가져야 할 타입을 **규칙으로 선언**한 뒤,
정책이 이를 적용하도록 하는 것입니다.

자세한 절차는 연계 가이드(영문)에서 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/selinux/

## 과제 내용

### 미션

`/srv/labweb` 경로의 SELinux 타입을 영구적으로 `httpd_sys_content_t`로 재레이블링하세요.

### 목표 (기대 상태)

1. `/srv/labweb` 하위 파일의 SELinux 타입이 `httpd_sys_content_t`여야 합니다(`ls -Z`).
2. `/srv/labweb` 경로를 해당 타입으로 매핑하는 영구적인 `semanage fcontext` 규칙이 등록되어 있어야 합니다.

### 제약 조건

- `chcon`만 사용하면 재레이블링 후 유지되지 않으므로 실패합니다. 반드시 `semanage fcontext`와
  `restorecon`을 함께 사용하세요.
- SELinux를 비활성화하지 마세요. 검증 과정에서는 `ls -Z`와 `semanage fcontext -l`의 결과를 확인합니다.

### 검증

```bash
dsoxlab check l4-selinux-context-fix
```
