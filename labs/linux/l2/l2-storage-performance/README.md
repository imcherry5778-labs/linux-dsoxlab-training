# 실습 — noatime 옵션으로 마운트 성능 최적화

## 핵심 복습

[**디스크 성능 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/disk-performance/) (영문)

마운트 옵션은 파일 시스템의 동작 방식을 바꿉니다. `noatime`은 접근 시간(atime) 갱신을 비활성화하므로 읽기 비중이 높거나 작은 파일이 많은 워크로드에서 흔히 성능 개선 효과를 얻을 수 있습니다. 재부팅 후에도 유지되도록 `/etc/fstab`의 4번째 필드에 추가하고, 실행 중인 시스템에 즉시 반영하려면 `mount -o remount <mnt>`를 사용합니다. 활성화된 옵션은 `findmnt <mnt>`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 2 GiB 크기의 `/dev/vdb` 디스크를 `/mnt/perf`에 마운트한 시연용 XFS 파일 시스템과 자체 옵션을 다룹니다. 실제 챌린지에서는 다른 위치에서 다른 설정을 요구합니다. 여기서 중요한 것은 명령어 한 줄을 그대로 복사하는 것이 아니라 측정하고 최적화하는 방법론입니다.

이 강의의 모든 출력 결과는 **공유 하이퍼바이저 위의 게스트**로 동작하는 AlmaLinux 10 머신(커널 6.12, RAM 948 MiB, virtio 디스크)에서 수집했습니다. 수치는 실제 측정값이지만 **다른 환경에 그대로 대입할 수는 없습니다**. 그 이유는 "가상 머신 안에서 측정하기" 절에서 자세히 살펴보겠습니다.

### 하나의 "속도"가 아닌 세 가지 지표

디스크의 "속도"를 숫자 하나로 표현하려는 것이 가장 흔한 첫 번째 실수입니다. 스토리지 장치는 서로 다른 세 가지 지표로 설명되며, 느린 서비스가 이 세 가지 모두에서 동시에 병목을 겪는 경우는 거의 없습니다.

| 지표 | 측정 대상 | 중요한 상황 |
|---|---|---|
| **처리량(Throughput)** (MB/s) | 초당 전송되는 데이터 양 | 대용량 파일, 백업, 동영상 |
| **IOPS** | 초당 I/O 작업 횟수 | 데이터베이스, 수많은 소규모 파일 |
| **지연 시간(Latency)** (`await`, ms) | 작업 1건의 응답 시간 | 체감 반응 속도, 대화형 애플리케이션 |

데이터베이스가 느린 원인은 거의 대부분 처리량이 아니라 IOPS나 지연 시간 문제입니다. 디스크 유형에 따라 규모 자체가 달라집니다. 하드 디스크(HDD)는 최대 100~200 IOPS 수준에서 한계에 달하지만, SATA SSD는 수만 IOPS에 이르고 NVMe는 100만 IOPS를 넘깁니다.

### 캐시의 함정: 같은 읽기, 두 가지 결과

Linux는 읽고 쓴 블록을 메모리(페이지 캐시)에 유지합니다. 따라서 쓰기 직후에 수행한 읽기는 디스크가 아니라 **RAM** 성능을 측정하게 됩니다. 200 MiB 파일로 이를 직접 증명해 보겠습니다.

```bash
sudo dd if=/dev/urandom of=/mnt/perf/demo.bin bs=1M count=200 status=none
sync
sudo dd if=/mnt/perf/demo.bin of=/dev/null bs=1M          # 1번째 읽기
sudo dd if=/mnt/perf/demo.bin of=/dev/null bs=1M          # 2번째 읽기
sudo sh -c 'sync; echo 3 > /proc/sys/vm/drop_caches'      # 캐시 비우기
sudo dd if=/mnt/perf/demo.bin of=/dev/null bs=1M          # 3번째 읽기
```

화면에 출력된 처리량만 믿지 말고 장치가 실제로 처리한 데이터 양을 확인해야 합니다. 커널은 이러한 카운터를 `/sys/block/<dev>/stat`에 기록하며, 그중 3번째 필드가 부팅 이후 **읽은 섹터 수**(섹터당 512바이트)입니다.

```bash
awk '{print $3}' /sys/block/vdb/stat
```

각 `dd` 실행 전후에 이 값을 측정해 비교하면 다음과 같은 결과가 나옵니다.

| 읽기 회차 | 표시된 처리량 | `vdb`가 실제 제공한 양 |
|---|---|---|
| 1번째, 캐시 유지 상태 | 11.3 GB/s | 0 MiB |
| 2번째, 캐시 유지 상태 | 12.5 GB/s | 0 MiB |
| 3번째, `drop_caches` 이후 | 6.2 GB/s | 200 MiB |

처음 두 번의 측정은 **디스크를 단 한 번도 건드리지 않았습니다**. 표시된 처리량은 메모리 복사 속도일 뿐입니다.

`drop_caches`는 읽기 측정을 정직하게 만들어 주는 수단입니다. 데이터를 파괴하지는 않지만(이미 기록이 끝난 clean 데이터만 해제함) 반드시 `sync`를 먼저 실행해야 하며, 운영 서버에서 습관적으로 사용해서는 안 됩니다. 서버가 활용하던 캐시를 통째로 비워 버리기 때문입니다.

쓰기 측에서는 세 가지 명령 형식이 각기 다른 대상을 측정합니다. 512 MiB 파일로 각 방식을 세 번씩 반복해 보겠습니다.

```bash
F=/mnt/perf/testfile
dd if=/dev/zero of=$F bs=1M count=512               # 옵션 없음
dd if=/dev/zero of=$F bs=1M count=512 conv=fsync    # 마지막에 fsync 실행
dd if=/dev/zero of=$F bs=1M count=512 oflag=direct  # 캐시 우회
```

```text
no option    : 2.8 GB/s | 752 MB/s | 1.1 GB/s
conv=fsync   : 758 MB/s | 1.0 GB/s | 901 MB/s
oflag=direct : 1.2 GB/s | 1.4 GB/s | 980 MB/s
```

- **옵션 없음**: 데이터가 캐시에 올라가자마자 `dd`가 즉시 종료됩니다. 첫 시도에서 나온 2.8 GB/s는 커널이 데이터를 받아들이는 속도일 뿐이며, 절대 근거 수치로 인용해서는 안 됩니다.
- **`conv=fsync`** 옵션: 작업 끝에 `fsync()`를 추가하므로 캐시를 디스크로 비우는 시간까지 포함됩니다. 데이터를 쓴 뒤 기록 완료를 기다리는 실제 애플리케이션의 체감 성능에 가장 가까운 측정 방식입니다.
- **`oflag=direct`** 옵션: 모든 블록에서 페이지 캐시를 우회합니다(`O_DIRECT`). `fio`에서 `--direct=1`을 지정할 때와 동일한 동작입니다.

### 가상 머신 안에서 측정하기: `direct`가 우회하지 못하는 것

`oflag=direct`는 **이 머신(게스트)의 캐시**만 우회합니다. 디스크 이미지 파일을 메모리에 캐싱하고 있는 하이퍼바이저의 캐시까지는 우회하지 못합니다. `fio`로 4 kB 무작위 읽기를 실행해 보면 이 사실이 분명하게 드러납니다.

```bash
sudo fio --name=randread --directory=/mnt/perf --rw=randread --bs=4k \
    --size=256M --runtime=15 --time_based --ioengine=libaio \
    --direct=1 --group_reporting
```

```text
read: IOPS=51.1k, BW=200MiB/s (209MB/s)(2995MiB/15001msec)
  lat (usec): min=12, max=3473, avg=19.28, stdev=14.48
```

큐 깊이 1(`iodepth=1` 기본값) 상태에서 평균 지연 시간 **19 µs**로 51,100 IOPS가 나왔습니다. 어떤 물리 디스크도 이 속도로 19 µs 만에 응답할 수 없습니다. 이 수치는 디스크가 아니라 호스트의 메모리 성능을 보여 주는 것입니다.

세 번 반복 실행한 결과 51.1k, 54.1k, 54.2k IOPS(지연 시간 19.3 / 18.2 / 18.2 µs)가 측정되어 최솟값과 최댓값 사이에 약 6%의 편차가 있었습니다. **단발성 수치 하나로는 아무것도 증명할 수 없습니다.** 최소 세 번 이상 반복하고, 대략적인 규모와 편차, 그리고 측정 환경을 함께 제시하세요. 여기서는 호스트를 다른 가상 머신과 공유하고 있으므로 내일 같은 명령을 다시 실행하면 또 다른 수치가 나옵니다.

가상 머신 내부 측정으로 주장할 수 있는 것은 같은 세션에서 비교 측정한 두 구성 간의 **상대적 비율**(캐시 사용 대 캐시 미사용, `atime` 대 `noatime`)뿐입니다. 물리 하드웨어의 절대 성능을 결론 내릴 수는 없습니다.

> `fio`는 기본으로 설치되어 있지 않습니다. AlmaLinux 10에서는 EPEL이 아니라 **appstream** 리포지토리에서 제공되므로(`sudo dnf install fio`), 속단하기 전에 `dnf info fio`로 먼저 확인하세요. 앞서 다룬 테스트는 모두 `dd`만으로도 충분합니다.

### iostat으로 실제 부하 관찰하기

`fio`가 부하를 **생성**하는 도구라면, `iostat`(`sysstat` 패키지)은 현재 발생하는 부하를 **관찰**하는 도구입니다. 두 가지 핵심 주의 사항을 기억하세요. 첫 번째 샘플은 **부팅 이후 누적 평균**이므로 무시해야 하며, `-z` 옵션은 활동이 없는 장치를 숨겨 줍니다.

```bash
sudo dnf install sysstat
iostat -xz 3 2          # 두 번째 블록만 의미가 있음
```

`/mnt/perf`에 64 kiB 블록 단위로 지속적인 쓰기를 수행하는 동안 측정한 결과입니다.

```text
Device      w/s      wkB/s  w_await  wareq-sz   f/s  f_await  aqu-sz  %util
vdb    10270.00  657135.33     0.08     63.99  4.67    95.00    1.28  83.20
```

이 테스트 동안 읽기 열은 모두 0이므로 생략했습니다. 이 한 줄이 알려 주는 정보는 다음과 같습니다.

- **`w/s` = 10,270**: 실제 초당 쓰기 IOPS입니다.
- **`wkB/s` = 657,135**: 약 640 MiB/s에 해당하며, `dd`에 지정한 블록 크기인 `wareq-sz` = 64 kiB와 일치합니다.
- **`w_await` = 0.08 ms**: 쓰기 지연 시간으로, 병목 여부를 가장 명확하게 드러내는 지표입니다.
- **`aqu-sz` = 1.28**: 평균 대기 큐 깊이입니다. 단일 순차 `dd` 프로세스는 큐 깊이를 1보다 크게 높이기 어렵습니다.
- **`f/s`** 및 **`f_await`**: 플러시(flush) 요청 횟수와 지연 시간으로, 일반 쓰기보다 훨씬 느립니다(95 ms).

**`%util` = 83%는 "포화 상태"를 뜻하지 않습니다.** 이 열은 요청이 최소 1개 이상 처리 중이었던 시간의 비율을 나타낼 뿐입니다. 여러 요청을 병렬로 처리할 수 있는 장치(SSD, NVMe, virtio 디스크)에서는 디스크가 열 배 더 많은 부하를 감당할 수 있는 상황에서도 `%util`이 100%에 도달할 수 있습니다. 여기서 지연 시간 0.08 ms와 큐 깊이 1.28은 포화와는 정반대 상태임을 말해 줍니다. 판단 기준은 `await`와 `aqu-sz`입니다. 오래된 가이드에 여전히 언급되는 `svctm` 열은 오해를 불러일으킨다는 이유로 sysstat 12부터 삭제되었습니다(실습 환경은 12.7.6 버전).

**어떤 프로세스**가 I/O를 발생시키는지 확인하기 위해 연계 가이드에서는 `iotop -oP`를 소개합니다. 주의할 점은 AlmaLinux 10의 기본 리포지토리에 `iotop`이 없다는 것입니다(`dnf info iotop`이 아무 결과도 반환하지 않음). 대신 `sysstat`과 함께 설치되는 `pidstat`으로 핵심 정보를 확인할 수 있으며, root 권한이 필요합니다.

```bash
sudo pidstat -d 3 1
```

```text
15:14:38  UID   PID   kB_rd/s   kB_wr/s  kB_ccwr/s  iodelay  Command
15:14:38    0  37288      0.00  261273.09     0.00        0  sh
```

### 장치를 탓하기 전에 먼저 파악하기

```bash
lsblk -t -o NAME,PHY-SEC,LOG-SEC,ROTA,SCHED,RQ-SIZE,RA /dev/vdb
cat /sys/block/vdb/queue/scheduler
```

```text
NAME PHY-SEC LOG-SEC ROTA SCHED       RQ-SIZE   RA
vdb      512     512    1 mq-deadline     256 4096

none [mq-deadline] kyber bfq
```

- **`PHY-SEC` / `LOG-SEC`** — 물리 섹터 크기와 논리 섹터 크기로, 여기서는 둘 다 512바이트입니다. `RA`는 미리 읽기(readahead) 크기를 kiB 단위로 표시합니다.
- **`SCHED`** — 현재 활성화된 I/O 스케줄러로, `/sys` 출력에서 대괄호로 감싸져 표시됩니다. 여기서는 `mq-deadline`입니다. `none`은 요청 순서를 재정렬하지 않고 그대로 전달한다는 뜻으로, 하이퍼바이저나 NVMe 컨트롤러 같은 하위 계층에서 이미 정렬을 수행할 때 주로 사용합니다. 두 계층에서 중복 정렬하면 지연 시간만 늘어나기 때문입니다.
- **`ROTA` = 1** — 회전식 디스크(HDD)임을 알리는 값이지만, 여기서는 사실이 아닙니다. virtio는 하부 물리 매체의 종류를 알지 못합니다. **가상 머신 내부 정보만으로 물리 매체의 종류를 단정 짓지 마세요.**

`hdparm`은 파일 시스템을 거치지 않고 원시(raw) 읽기 성능의 대략적인 수준을 측정합니다.

```bash
sudo hdparm -tT /dev/vdb
```

```text
 Timing cached reads:   31420 MB in  2.00 seconds = 15744.18 MB/sec
 Timing buffered disk reads: 2048 MB in  0.45 seconds =  4531.27 MB/sec
```

첫 번째 줄은 의도적으로 **메모리** 속도를 측정합니다. 장치 자체를 다루는 것은 두 번째 줄뿐이며, 이마저도 앞 절에서 설명한 가상 머신 환경의 한계를 감안해야 합니다. 세 번 실행한 결과 4531, 4605, 4566 MB/s가 측정되었습니다.

### 측정 후 튜닝하기: `atime`, `relatime`, `noatime`

파일을 읽을 때마다 **접근 시간**(atime)을 갱신하면 단순 읽기가 쓰기 작업으로 이어집니다. Linux는 오래전부터 **`relatime`** 옵션을 기본값으로 사용해, atime이 수정 시간(mtime)보다 이전이거나 마지막 갱신 후 24시간이 지났을 때만 기록합니다. 추측하지 말고 직접 확인하세요.

```bash
findmnt -no OPTIONS /mnt/perf
```

```text
rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

atime을 출력하는 `stat -c %x` 명령으로 세 단계에 걸쳐 동작 방식을 확인할 수 있습니다.

```text
after write   : 15:14:56.228
after 1 read  : 15:14:57.242   <- updated, because atime equalled mtime
after 2 reads : 15:14:57.242   <- unchanged
```

즉 `relatime`은 부담을 줄여 줄 뿐 완전히 없애지는 못하며, 첫 번째 접근마다 쓰기가 한 번씩 발생합니다. 이 비용도 커널 카운터(`/sys/block/vdb/stat`의 7번째 필드: **기록된** 섹터 수)로 직접 측정할 수 있습니다. 새로 만든 작은 파일 3,000개를 `sync`하고 `drop_caches`로 캐시를 비운 뒤 전체 읽기를 수행해 보겠습니다.

```bash
sudo sh -c 'for i in $(seq 1 3000); do echo x > /mnt/perf/many/f$i; done'
sudo sh -c 'sync; echo 3 > /proc/sys/vm/drop_caches'
awk '{print $7}' /sys/block/vdb/stat
sudo sh -c 'cat /mnt/perf/many/* > /dev/null'; sync
awk '{print $7}' /sys/block/vdb/stat
```

| 마운트 옵션 | 순수 읽기 동안 기록된 섹터 수 |
|---|---|
| `relatime` (기본값) | 4,533 (약 2.2 MiB) |
| `noatime` | 0 |

이것이 실제 측정으로 입증된 개선 효과입니다. 읽기 워크로드에서 `noatime`은 불필요한 부수적 쓰기를 **완전히** 제거합니다. 파일 3,000개에서는 소소한 차이지만, 시간당 수백만 개의 파일을 읽는 서버에서는 끊임없이 발생하던 쓰기 스트림 자체가 사라집니다.

마운트 해제 없이 실행 중인 시스템에 즉시 적용하는 방법은 다음과 같습니다.

```bash
sudo mount -o remount,noatime /mnt/perf
findmnt -no OPTIONS /mnt/perf
```

```text
rw,noatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

이 설정은 메모리에만 존재하므로 재부팅하면 사라집니다. 재부팅 후에도 유지하려면 `/etc/fstab`의 **4번째 필드**에 마운트 옵션을 기록해야 합니다.

```text title="/etc/fstab"
UUID=12b52e83-a599-4e61-8cad-9de570f2a33c /mnt/perf xfs rw,noatime,nofail 0 0
```

UUID는 `sudo blkid -s UUID -o value /dev/vdb`로 조회할 수 있으며, 부팅 시 인식 순서가 바뀔 수 있는 장치 이름보다 훨씬 안전합니다. `/etc/fstab`에 오류가 있으면 부팅이 멈출 수 있으므로 편집 전에 백업하고 검증하세요.

```bash
sudo cp -a /etc/fstab /etc/fstab.bak   # 편집 전 백업
sudo findmnt --verify                  # 0 parse errors, 0 errors가 나와야 정상
sudo systemctl daemon-reload           # systemd가 새 fstab을 다시 읽음
```

**다른 옵션을 붙이지 않고** `mount -o remount`만 실행하면 `/etc/fstab`에 적힌 옵션을 다시 읽어 반영합니다. 활성 마운트 상태와 설정 파일을 일치시키는 핵심 절차입니다.

```bash
sudo mount -o remount /mnt/perf
findmnt -no SOURCE,TARGET,OPTIONS /mnt/perf
```

```text
/dev/vdb /mnt/perf rw,noatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

머신을 실제로 재부팅한 뒤에도 `findmnt`가 여전히 `noatime`을 표시한다면 영구 적용이 검증된 것입니다. `remount`만으로는 재부팅 후 유지(영속성)를 완전히 증명할 수 없습니다.

> **`noatime` 제거는 대칭적으로 동작하지 않습니다.** util-linux 2.40.2에서 직접 확인한 결과, `mount -o remount,relatime /mnt/perf`를 실행해도 `noatime`이 그대로 남아 있는 반면 `mount -o remount,atime /mnt/perf`를 실행해야 `noatime`이 해제되고 `relatime`으로 복원됩니다. `noatime`을 취소하는 옵션은 `relatime` 단독이 아니라 `atime`입니다. 추측하지 말고 항상 `findmnt`로 확인하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 해결 단서 |
|---|---|---|
| 비현실적으로 높은 `dd` 처리량(수 GB/s) | 페이지 캐시를 우회하지 않음 | 쓰기 시 `oflag=direct` 또는 `conv=fsync` 사용, 읽기 전 `drop_caches` 실행 |
| 동일한 측정 두 번의 수치가 크게 다름 | 1회 측정, 공유 호스트, 너무 짧은 테스트 시간 | 최소 3회 이상 반복하고 측정 시간 연장(`--runtime=30 --time_based`) |
| `%util`이 100%인데 애플리케이션은 쾌적함 | 병렬 처리 장치에서의 오탐 | `%util`이 아니라 `r_await` / `w_await`와 `aqu-sz` 확인 |
| `iostat`이 이상할 정도로 변함없는 값을 출력함 | 첫 번째 샘플(부팅 이후 누적 평균)을 읽음 | 첫 번째 블록은 무시하고 두 번째 블록부터 판독 |
| `/etc/fstab`에 추가한 옵션이 `findmnt`에 표시되지 않음 | fstab만 수정하고 현재 마운트는 갱신하지 않음 | `sudo mount -o remount <mount-point>` 실행 |
| 옵션이 활성화되었으나 재부팅하면 사라짐 | `mount -o remount,<option>`으로만 임시 적용함 | `/etc/fstab`의 4번째 필드에 영구 기록 |
| `iotop` 명령을 찾을 수 없음 | AlmaLinux 10 기본 리포지토리에 미포함 | `sudo pidstat -d 3 1` 사용 |
