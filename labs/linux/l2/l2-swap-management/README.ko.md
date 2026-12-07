# 실습 — 스왑 공간 추가 및 관리

## 핵심 복습

[**Linux 스왑 관리 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/swap/) (영문)

스왑(swap)은 커널이 RAM의 초과분을 처리하기 위해 사용하는 디스크 영역입니다. 메모리가 가득 차면 비활성 페이지가 스왑 영역으로 이동합니다. 순간적인 메모리 급증을 흡수하고 최대 절전 모드(hibernation)를 가능하게 하지만, 지속적으로 스왑이 발생하는 시스템은 크게 느려집니다. 스왑 파일은 가장 유연한 선택지이며, 메모리 페이지가 담기기 때문에 권한을 반드시 `0600`으로 설정해야 합니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 파일인 `/var/swap-demo`를 다룹니다. 실제 챌린지에서는 다른 위치에 다른 크기의 스왑 파일을 구성하게 됩니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 전체 절차를 익히는 것입니다.

### 현재 머신 상태 확인하기

작업을 시작하기 전에 현재 스왑 구성 상태를 먼저 확인하세요.

```bash
free -h                # "Swap" 항목: 전체, 사용 중, 여유 공간
swapon --show          # 활성화된 스왑 영역(없으면 아무것도 출력되지 않음)
```

`swapon --show`의 출력이 비어 있다면 현재 활성화된 스왑 공간이 없다는 뜻입니다. 이것이 실습 VM의 초기 상태입니다.

### 스왑 파일 생성하기

다음 네 단계를 순서대로 진행합니다. 포맷하기 **전에** 먼저 파일 권한을 잠가야 하므로 순서가 중요합니다.

```bash
sudo dd if=/dev/zero of=/var/swap-demo bs=1M count=64 status=none
sudo chmod 0600 /var/swap-demo
sudo mkswap /var/swap-demo
sudo swapon /var/swap-demo
```

- **`dd`** 명령은 파일을 블록 단위로 할당합니다. `bs=1M count=64`는 64 MiB 크기를 만들며, 최종 크기는 두 값의 곱으로 결정됩니다.
- **`chmod 0600`** 명령은 형식적인 절차가 아닙니다. 스왑 파일에는 메모리 페이지가 저장되므로 평문 비밀번호나 암호화 키가 담길 수 있습니다. 누구나 읽을 수 있는 상태라면 머신의 메모리 전체가 노출되는 셈입니다.
- **`mkswap`** 명령은 스왑 영역 서명을 기록하고 UUID를 부여합니다.
- **`swapon`** 명령은 스왑 공간을 즉시 활성화합니다.

정상적으로 활성화되었는지 확인한 뒤, 다음 단계를 깔끔하게 테스트할 수 있도록 비활성화합니다.

```bash
swapon --show          # /var/swap-demo가 "file" 유형으로 표시되어야 함
sudo swapoff /var/swap-demo
```

> **`dd`를 `fallocate`보다 권장합니다.** `swapon(8)` 매뉴얼은 이 점을 분명히 경고합니다. 일부 파일 시스템에서는 `fallocate`로 생성한 파일에 커널이 거부하는 구멍(할당되지 않은 익스텐트)이 생길 수 있어 스왑으로 사용하기에 안전하지 않습니다. 반면 `dd`는 실제 블록을 직접 기록합니다.

### 스왑 공간 영구화하기

`swapon`으로 활성화한 스왑은 재부팅하면 유지되지 않습니다. 재부팅 후에도 자동으로 다시 활성화되도록 하려면 `/etc/fstab`에 한 줄을 추가해야 합니다.

```text title="/etc/fstab"
/var/swap-demo none swap sw 0 0
```

각 필드는 순서대로 스왑 파일 경로(파티션이라면 UUID), 스왑에는 존재하지 않는 마운트 지점을 뜻하는 `none`, 파일 시스템 유형 `swap`, 마운트 옵션(`sw`로 충분함), 그리고 dump 및 fsck용 `0 0`입니다.

`fstab`에 등록된 모든 스왑 항목을 활성화하는 `swapon -a` 명령으로 **재부팅 없이** 바로 검증하세요.

```bash
sudo swapon -a
swapon --show
```

> **`fstab`의 오류는 부팅을 멈추게 할 수 있습니다.** 편집 전에 반드시 백업하고(`sudo cp -a /etc/fstab /etc/fstab.bak`) 항상 `sudo swapon -a`로 확인하세요. 명령이 오류 없이 끝나면 해당 줄이 올바르게 작성된 것입니다.

### swappiness 조정하기

`vm.swappiness`는 커널이 메모리 페이지를 스왑으로 옮기는 **적극성**을 제어합니다. 흔히 알려진 오해와 달리 남은 RAM의 백분율이 아니라, 페이지 캐시를 회수하는 작업과 메모리 페이지를 스왑으로 내보내는 작업 사이의 상대적 가중치입니다.

```bash
sysctl -n vm.swappiness         # 많은 배포판에서 60,
                                # 이 실습 VM에서는 30: 추측하지 말고 직접 확인
```

값이 **낮을수록** 데이터를 RAM에 오래 유지하고 최후의 수단으로만 스왑을 사용하므로 메모리가 충분한 서버에 적합합니다. 값이 높을수록 더 이른 시점에 스왑을 사용합니다.

실행 중에 임시로 변경한 값은 재부팅하면 사라집니다. 재부팅 후에도 유지되도록 하려면 `/etc/sysctl.d/`에 설정 파일을 추가하세요.

```bash
echo "vm.swappiness = 45" | sudo tee /etc/sysctl.d/99-demo.conf
sudo sysctl -p /etc/sysctl.d/99-demo.conf
sysctl -n vm.swappiness         # 45가 반환되어야 함
```

파일 이름은 자유롭게 지을 수 있지만 반드시 `.conf`로 끝나야 하며, 앞의 숫자 접두사가 파일 읽기 순서를 결정합니다. `99-`는 가장 마지막에 읽히므로 이전 설정을 덮어쓰고 최종 적용됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `swapon: insecure permissions 0644` | `chmod 0600`을 빠뜨렸거나 `mkswap` 이후에 실행함 |
| `swapon: read swap header failed` | `mkswap`으로 스왑 포맷을 수행하지 않음 |
| 재부팅하면 스왑이 사라짐 | `/etc/fstab`에 항목이 누락됨 |
| 재부팅하면 `vm.swappiness`가 초기값으로 돌아감 | `/etc/sysctl.d/`에 파일 없이 `sysctl -w`로 임시 설정만 수행함 |
| 설정 파일을 삭제해도 값이 원래대로 내려가지 않음 | 파일 삭제만으로는 초기화되지 않으며 재부팅 전까지 메모리 값이 유지됨. `sudo sysctl -w vm.swappiness=<value>`로 직접 복원 필요 |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo swapoff /var/swap-demo
sudo rm -f /var/swap-demo /etc/sysctl.d/99-demo.conf
sudo sysctl -w vm.swappiness=30      # 파일 삭제만으로는 부족함
```
