# 프로그램을 관리형 systemd 서비스로 전환

## 상황

작은 프로그램(`/usr/local/bin/labapp.sh`)을 정식 **systemd 서비스**로 운영해야 합니다. 지금 바로 실행되고, 장애 발생 시 재시작되며, 부팅 시에도 자동으로 올라와야 하지만 현재는 유닛 파일이 전혀 없는 상태입니다.

핵심은 유닛 파일이 프로그램을 *어떻게* 실행할지 정의한다는 점입니다. 이후에는 systemd가 이 설정을 인식하도록 반영해야 하며, "지금 실행 중인지"와 "다음 부팅 시 자동으로 실행되는지"를 구분해야 합니다. 이 두 가지는 서로 다른 작업입니다.

자세한 방법은 연계 가이드(영문)를 참고하세요.
https://www.stephane-robert.info/en/docs/linux/operate/systemd/services/

## 과제 내용

### 미션

`/usr/local/bin/labapp.sh` 스크립트를 관리형 systemd 서비스로 전환하세요.

### 목표 (기대 상태)

1. `ExecStart=/usr/local/bin/labapp.sh`가 지정된 `/etc/systemd/system/labapp.service` 유닛 파일이 존재합니다.
2. 서비스가 **실행 중(active)** 상태입니다(`is-active`).
3. 서비스가 부팅 시 **활성화(enabled)** 상태입니다(`is-enabled`).
4. 프로그램이 실제로 실행되었습니다(`/run/labapp.status` = `running`).

### 제약 조건

- 유닛 파일을 작성한 뒤 `daemon-reload`를 실행하고, 이어서 `systemctl enable --now labapp`을 실행하세요.
  검증 과정에서는 입력한 명령이 아니라 서비스의 **실제 상태**를 확인합니다.

### 검증

```bash
dsoxlab check l3-service-create-unit
```
