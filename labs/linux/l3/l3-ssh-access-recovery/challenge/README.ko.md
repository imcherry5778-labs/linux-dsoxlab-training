# sshd 설정에 숨어 있는 장애 요인

## 상황

누군가 오타가 포함된 설정 스니펫을 추가하면서 sshd 설정이 구문 검사를 통과하지 못하게 되었습니다. 현재 **실행 중인** sshd는 설정을 재로드할 때만 다시 읽기 때문에 아직 접속은 가능하지만, 다음 `systemctl reload sshd` 실행이나 재부팅 시 서버에 원격으로 접속할 수 없게 됩니다. 문제가 터지기 전에 미리 바로잡아야 합니다.

핵심은 손상된 sshd 설정이 관리자가 스스로 접속을 차단당하는 대표적인 원인이라는 점입니다. sshd 데몬은 설정을 재로드하기 전에 *오프라인*으로 구문을 검증할 수 있으며, 실제로 적용될 유효 설정값도 출력할 수 있습니다. 이번 실습은 바로 그 사전 검증 습관을 익히는 과정입니다.

자세한 방법은 연계 가이드(영문)를 참고하세요.
https://www.stephane-robert.info/en/docs/linux/troubleshoot/lost-ssh-access/

## 과제 내용

### 미션

sshd 드롭인(drop-in) 파일에 잘못된 지시문이 포함되어 있습니다(`sshd -t` 실패). 설정 재로드로 접속이 끊기기 전에 수정하세요.

### 목표 (기대 상태)

1. `sshd -t`가 종료 코드 0을 반환합니다(유효한 설정).
2. sshd가 실행 중입니다.
3. 잘못된 값(`beaucoup-trop`)이 제거되었습니다.
4. `PermitRootLogin no`가 **유효하게 적용**되어 있습니다(`sshd -T`).

### 제약 조건

- `/etc/ssh/sshd_config.d/99-lab.conf` 파일을 수정하여 `MaxAuthTries`에 숫자를 지정하고 `PermitRootLogin no`를 유지한 뒤, `sshd -t`로 검증하고 `systemctl reload sshd`를 실행하세요.
  `sshd -t`에서 거부된 설정은 절대 재로드하지 마세요.
- 파일을 삭제하는 것은 해결책이 아닙니다. 보안 설정까지 함께 사라지기 때문입니다.
- 실습 내내 **두 번째 SSH 세션을 열어 두세요**. 이 VM의 어떤 계정에도 비밀번호가 설정되어 있지 않으므로 시리얼 콘솔로는 복구할 수 없습니다.

### 검증

```bash
dsoxlab check l3-ssh-access-recovery
```
