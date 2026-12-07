# 정해진 일정에 따라 작업 자동 실행하기

## 상황

리포트 생성 스크립트(`/usr/local/bin/report.sh`)가 사람의 개입 없이 **매일 02:30에** 자동으로 실행되어야 합니다. 매번 수동으로 실행할 수는 없으므로, 이럴 때 **cron**을 사용합니다.

핵심은 이렇습니다. cron 설정 한 줄은 먼저 여러 개의 시간 필드로 *언제* 실행할지 정의하고, 그 뒤에 *무엇을* 실행할지 적습니다. 이때 정확한 필드 형식은 사용자별 crontab에 작성하는지, 시스템 cron 파일에 작성하는지에 따라 달라집니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/operate/scheduling/cron/

## 과제 내용

### 미션

`/usr/local/bin/report.sh`가 매일 02:30에 실행되도록 예약하세요.

### 목표 (기대 상태)

1. `report.sh`를 실행하는 cron 항목이 등록되어 있습니다.
2. 실행 일정이 **매일 02:30**(`30 2 * * *`)으로 설정되어 있습니다.

### 제약 조건

- 유효한 cron 설정 방식(`/etc/cron.d/`, `/etc/crontab`, `crontab -e`) 중 어떤 것을 사용해도 됩니다. 검증은 입력한 명령어가 아니라 **실제 등록된 일정**을 확인합니다.

### 검증

```bash
dsoxlab check l3-scheduling-cron
```
