# 필요한 만큼만 sudo 권한 위임하기

## 상황

운영팀이 서비스를 재시작할 수 있어야 하지만, 전체 root 권한을 부여해서는 **안 됩니다**. 이것이 바로 최소 권한 원칙에 따른 권한 위임입니다. `operators` 그룹이 비밀번호 입력 없이 `systemctl` 명령만 실행할 수 있도록 허용해야 합니다.

핵심은 sudo 정책을 하나의 파일에 몰아넣지 않고 독립된 조각 파일로 나누어 관리하며, 허용된 명령어 목록을 정확히 제한해야 권한 위임의 의미가 살아난다는 점입니다. 이곳의 구문 오류는 치명적이므로, 변경 사항은 적용 후가 아니라 적용 전에 반드시 검증해야 합니다.

연계 가이드(영문)에서 절차를 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/sudo/

## 과제 내용

### 미션

`operators` 그룹(`ops` 사용자가 소속됨)에 제한된 sudo 권한을 위임하세요.

### 목표 (기대 상태)

1. `/etc/sudoers.d/operators` 드롭인(drop-in) 파일이 존재합니다.
2. `%operators` 그룹이 **`NOPASSWD` 설정으로** **`/usr/bin/systemctl` 명령만** 실행할 수 있습니다.
3. sudoers 구문이 **유효**한 상태를 유지합니다(`visudo -c` 종료 코드 0).
4. `ops` 사용자에게 전체 sudo 권한이 부여되지 않았습니다(최소 권한 원칙).

### 제약 조건

- `visudo -f /etc/sudoers.d/operators`로 편집하세요. 이 명령은 저장 시 구문을 검증해 주지만, 기대하는 파일 권한까지는 자동으로 설정하지 **않습니다**. 파일이 `0640` 권한으로 남게 되어 규칙 자체는 동작하더라도 `visudo -c`가 전체 검증을 거부합니다(`bad permissions, should be mode 0440`). 따라서 마지막에 `chmod 0440 /etc/sudoers.d/operators`를 반드시 실행하세요.
- 검증은 **실제 적용된 정책**(`sudo -l -U ops`)을 확인합니다.

### 검증

```bash
dsoxlab check l2-sudo-delegation
```
