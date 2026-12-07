# 디렉터리 사용자 로그인 허용하기

## 상황

중앙 **389 Directory Server** (기준 DN `dc=lab,dc=local`)에 POSIX 사용자 `alice`를 비롯한 계정이 저장되어 있습니다. 이 클라이언트 머신은 아직 해당 디렉터리를 알지 못하므로 `alice`를 전혀 조회할 수 없습니다. 로컬 계정을 생성하지 않고 **SSSD**로 연동해 디렉터리 사용자가 조회되고 인증할 수 있도록 구성하세요.

핵심 원리는 다음과 같습니다. RHEL 계열에서는 `nsswitch`나 `pam` 설정을 수동으로 편집하지 않고, 전용 도구를 통해 시스템을 SSSD 플러그인으로 전환합니다. 이후 SSSD가 디렉터리에 질의해 사용자 신원 조회에 응답합니다. 단, SSSD는 자체 설정 파일의 권한을 엄격하게 검사하므로 권한이 지나치게 열려 있으면 시작을 거부합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/ldap-sssd/

## 과제 내용

### 미션

이 클라이언트를 SSSD로 389 Directory Server에 연동해 디렉터리 사용자가 정상 조회되도록 구성하세요.

### 목표 (기대 상태)

1. `getent passwd alice`가 디렉터리 사용자(uid `10001`)를 반환합니다.
2. `id alice`가 정상 동작합니다.
3. 활성 authselect 프로필이 `sssd`입니다.

### 제약 조건

- 로컬 계정을 만들지 마세요. `alice`는 `/etc/passwd`가 아니라 LDAP에서 조회되어야 합니다.
- `sssd.conf`의 권한은 반드시 `0600`이어야 하며, 그렇지 않으면 sssd가 시작되지 않습니다.
- 서버 IP는 `/root/ldap-server.env`에 기록되어 있습니다. 이 환경에서는 TLS를 사용하지 않으므로 비암호화 LDAP을 명시적으로 허용해야 합니다.
- 검증 과정에서는 `getent`, `id`, `authselect current` 결과를 확인합니다.

### 검증

```bash
dsoxlab check l4-ldap-integration
```
