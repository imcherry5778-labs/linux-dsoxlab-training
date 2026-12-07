# 처리량(Throughput) 최적화를 위한 tuned 프로파일 적용

## 상황

이 머신은 데이터 집약적인 배치 작업을 수행하지만 기본 **`balanced`** tuned 프로파일로 설정되어 있습니다. 지속적인 부하에 맞춰 커널 설정(CPU 거버너, I/O, 가상 메모리)이 최적화되도록 **처리량(throughput)** 중심 프로파일로 전환하고, 재부팅 후에도 유지되도록 구성해야 합니다.

핵심은 `tuned`가 수십 개의 커널 및 sysfs 설정을 주요 워크로드 유형별 프로파일로 묶어 관리한다는 점입니다. 선택한 프로파일은 디스크에 기록되므로 재부팅 후에도 그대로 유지됩니다. 이제 적절한 프로파일을 선택해 전환하기만 하면 됩니다.

자세한 방법은 연계 가이드(영문)를 참고하세요.
https://www.stephane-robert.info/en/docs/linux/operate/tuned/

## 과제 내용

### 미션

활성 tuned 프로파일을 `throughput-performance`로 영구 전환하세요.

### 목표 (기대 상태)

1. `tuned` 서비스가 실행 중입니다.
2. `tuned-adm active` → **`throughput-performance`**.
3. `/etc/tuned/active_profile` 파일에 `throughput-performance`가 기록되어 있습니다(영속성).

### 제약 조건

- `tuned-adm profile throughput-performance` 명령으로 전환하세요. 검증 과정에서는 입력한 명령이 아니라 **실제로 활성화된 프로파일**을 확인합니다.

### 검증

```bash
dsoxlab check l3-tuned-profile
```
