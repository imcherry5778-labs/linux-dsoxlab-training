# 권한 문제가 아닌 403 오류

## 상황

`httpd`가 실행 중이고 `/var/www/html/index.html` 파일도 존재하며 모든 사용자에게 읽기 권한이
열려 있지만, 사이트는 **403 Forbidden**을 반환합니다. Unix 권한에는 문제가 없습니다.
파일에 잘못된 레이블이 지정되어 **SELinux**가 `httpd`의 접근을 차단하고 있는 것입니다.
이 거부 내역은 감사 로그(audit log)에 **AVC**로 기록됩니다. 로그를 확인한 뒤 `setenforce 0`을
사용하지 말고 올바른 방법으로 문제를 해결하세요.

핵심은 SELinux 거부가 일반 권한 오류처럼 보이지만 실제로는 그렇지 않다는 점입니다. 감사 로그에는
거부의 정확한 흔적이 남으며, 이를 읽기 쉬운 원인으로 풀어 주는 도구도 갖추어져 있습니다.
SELinux를 비활성화하는 것은 결코 올바른 해결책이 아닙니다.

자세한 절차는 연계 가이드(영문)에서 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/selinux/

## 과제 내용

### 미션

`http://localhost`가 403을 반환합니다. 이는 권한 버그가 아니라 SELinux AVC 거부입니다.
원인을 진단하고 컨텍스트를 복구하세요.

### 목표 (기대 상태)

1. `/var/www/html/index.html` 파일의 타입이 `httpd_sys_content_t`여야 합니다(`ls -Z`).
2. `curl http://localhost/index.html` 요청이 `200`을 반환해야 합니다.
3. SELinux 모드가 계속 `Enforcing`이어야 합니다.

### 제약 조건

- `setenforce 0` 또는 허용(`permissive`) 모드로 전환하면 **실패** 처리됩니다. 모드가 아니라 레이블을 수정하세요.
- `/var/www/html` 경로의 올바른 타입은 이미 정책에 정의되어 있으므로, `semanage fcontext` 규칙을
  추가할 필요 없이 `restorecon`만으로 충분합니다.
- 검증 과정에서는 `ls -Z` 결과, HTTP 상태 코드, `getenforce` 출력을 확인합니다.

### 검증

```bash
dsoxlab check l4-selinux-diagnose-avc
```
