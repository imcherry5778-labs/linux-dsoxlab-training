# 재부팅 후에도 로그 유지하기

## 상황

이 머신의 저널은 현재 **휘발성**(volatile) 상태입니다. `journalctl`로 보이는 모든 로그가 재부팅 시 사라지므로, 서버 장애 원인을 조사해야 할 때 큰 문제가 됩니다. systemd 저널을 **영구적**으로 저장되도록 구성해야 합니다.

핵심은 이렇습니다. 기본적으로 journald는 부팅할 때마다 초기화되는 휘발성 위치에 로그를 기록합니다. 재부팅 후에도 로그가 유지되는 저장소로 전환하려면 설정 하나만 바꾸는 것으로는 부족합니다. 설정에서 영구 저장을 허용해야 하고, 저널을 보관할 대상 디렉터리도 준비되어 있어야 합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/operate/systemd/journald/

## 과제 내용

### 미션

systemd 저널이 휘발성 상태여서 재부팅 시 로그가 사라집니다. 영구적으로 저장되도록 구성하세요.

### 목표 (기대 상태)

1. `/var/log/journal` 디렉터리가 존재합니다.
2. journald 설정에 **`Storage=persistent`** 항목이 선언되어 있습니다.
3. `/var/log/journal` 아래에 `.journal` 파일이 기록되어 있습니다(journald가 디스크 저장으로 전환됨).

### 제약 조건

- `Storage=persistent` 설정(journald.conf 또는 드롭인(drop-in)), `mkdir /var/log/journal`, 이후 `systemctl restart systemd-journald`와 `journalctl --flush`를 적용하세요. 검증은 입력한 명령어가 아니라 설정, 디렉터리, 저널 파일 등 **실제 시스템 상태**를 확인합니다.

### 검증

```bash
dsoxlab check l3-journald-persist
```
