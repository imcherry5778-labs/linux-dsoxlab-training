# 재부팅 후에도 되살아나는 컨테이너

## 상황

`podman run`으로 실행한 컨테이너는 머신이 종료되면 함께 사라지고 다시 시작되지 않습니다.
RHEL에서 컨테이너를 부팅 후에도 유지되는 정식 서비스로 운영하는 현대적인 방식은
**Quadlet**입니다. `.container` 유닛 파일을 작성하면 systemd가 이를 실제 서비스로
변환해 줍니다.

핵심은 Quadlet이 선언형 유닛 파일로 컨테이너를 정의하면, systemd가 이를 일반 서비스로
변환해 다른 서비스와 마찬가지로 부팅 시 자동 시작하도록 연결할 수 있다는 점입니다.
오늘날 RHCSA 시험 목표인 "부팅 시 컨테이너 시작"은 rc.local에 `podman run`을
임시로 끼워 넣는 것이 아니라 바로 이 방식을 뜻합니다.

자세한 절차는 연계 가이드(프랑스어)에서 확인할 수 있습니다:
https://www.stephane-robert.info/docs/conteneurs/moteurs-conteneurs/podman/quadlet/

## 과제 내용

### 미션

Quadlet을 사용해 `weblab` 컨테이너를 부팅 시에도 유지되는 systemd 서비스로 구성하세요.

### 목표 (기대 상태)

1. `/etc/containers/systemd/weblab.container` 파일이 존재하고 `[Install] WantedBy` 설정이 포함되어 있어야 합니다.
2. `weblab.service`가 활성(active) 상태여야 합니다.
3. `weblab` 컨테이너가 실행 중이어야 합니다.

### 제약 조건

- 수동 `podman run`이 아니라 반드시 Quadlet 유닛으로 구성해야 합니다. 재부팅 후에도 유지되는 것은 `[Install]` 섹션이 포함된 디스크 상의 `.container` 파일입니다.
- 검증 과정에서는 명령 이력이 아니라 systemd와 Podman의 실제 상태를 확인합니다.

### 검증

```bash
dsoxlab check l4-podman-systemd-persist
```
