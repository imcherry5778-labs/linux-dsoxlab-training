# systemd 방식의 반복 작업 예약

## 상황

정기적으로 실행해야 하는 유지보수 작업이 있습니다. systemd 기반 호스트에서 사용하는 현대적인 방식은 **타이머 유닛**입니다. `.timer` 유닛이 `.service` 유닛을 트리거하며, 로그 기록, 종속성 관리, `systemctl` 제어는 물론 재부팅 후 자동 복구까지 지원합니다.

핵심은 수행할 작업과 실행 시점을 두 개의 별도 유닛으로 분리해 정의하고, 두 번째 유닛에 일정을 지정하는 것입니다. 또한 다른 모든 systemd 유닛과 마찬가지로 타이머도 재부팅 후 다시 동작하려면 활성화(enabled)되어 있어야 합니다.

자세한 방법은 연계 가이드(영문)를 참고하세요.
https://www.stephane-robert.info/en/docs/linux/operate/scheduling/timers/

## 과제 내용

### 미션

systemd 타이머(`labbackup`)로 반복 작업을 예약하세요.

### 목표 (기대 상태)

1. `/etc/systemd/system/labbackup.service` 및 `labbackup.timer` 파일이 존재합니다.
2. 타이머에 `OnCalendar=` 일정이 설정되어 있습니다.
3. `labbackup.timer`가 활성화(enabled)되어 있고 실행 중(active)입니다(`systemctl is-enabled/is-active`).

### 제약 조건

- cron이나 at 대신 systemd 타이머를 사용하세요. 유닛을 생성한 뒤에는 `daemon-reload`를 실행해야 합니다.
- 검증 과정에서는 유닛 파일과 타이머의 활성화(enabled)·실행(active) 상태를 확인합니다.

### 검증

```bash
dsoxlab check l3-scheduling-timers
```
