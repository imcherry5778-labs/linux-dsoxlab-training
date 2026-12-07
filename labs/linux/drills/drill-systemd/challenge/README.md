# 시간과의 싸움, systemd 제어

## 상황

Linux 관리자의 일상은 대부분 `systemd` 위에서 이루어집니다. 장애 시 복구되어야 하는
서비스, 정해진 시각에 실행되어야 하는 작업, 다시는 켜져서는 안 되는 유닛까지 모두
`systemd`가 다룹니다. 시험에서 이런 조작은 문제 자체라기보다 답을 구현하기 위한 기본
**도구**에 가깝습니다.

이 드릴은 **시간 제한 실전 훈련**입니다. 5개 과제, 25분, 힌트는 제공되지 않습니다.
RHEL과 Debian 모두 동일한 `systemd`를 사용하므로 RHCSA와 LFCS 어느 쪽이든 똑같은
역량이 요구됩니다.

`dsoxlab challenge drill-systemd` 명령으로 과제 내용을 확인하세요.

## 드릴 — systemd, 타이머, 스케줄링

**형식**: 5개 과제, 100점, 25분. **힌트 없음.**

```bash
dsoxlab check drill-systemd                  # AlmaLinux (기본값)
dsoxlab check drill-systemd --target ubuntu  # Ubuntu
```

---

### 과제 1 — 자동 복구 서비스 생성 (20 pts)

`/usr/local/bin/labapi.sh`를 실행하는 **`labapi.service`** 유닛을 생성하세요. 이 서비스는
**활성화(enabled)** 및 **실행 중** 상태여야 하며, **실패 시 자동 재시작**되도록 설정해야
합니다.

### 과제 2 — 주간 타이머 구성 (20 pts)

매주 **월요일 04:00에** **`labclean.service`** 유닛을 실행하는 **`labclean.timer`**
유닛을 생성하세요. `labclean.service`는 `/usr/local/bin/labclean.sh`를 실행해야 하며,
타이머는 활성화(enabled) 및 활성 상태여야 합니다.

### 과제 3 — cron 작업 예약 (20 pts)

**`opsuser`** 사용자에 대해 **cron**으로 `/usr/local/bin/labclean.sh`를 **15분마다**
실행하도록 예약하세요.

### 과제 4 — 기본 부팅 타깃 변경 (20 pts)

화면이 없는 서버인데 현재 **`graphical.target`** 모드로 부팅되고 있습니다. 기본적으로
**`multi-user.target`** 타깃으로 부팅되도록 변경하세요.

### 과제 5 — 서비스 완전 차단 (20 pts)

**`labdanger.service`** 유닛은 수동 실행이든 종속성에 의한 호출이든 절대 다시 시작되지
않아야 합니다. 단순 비활성화(disable)만으로는 부족합니다.

---

## 검증

```bash
dsoxlab check drill-systemd
```
