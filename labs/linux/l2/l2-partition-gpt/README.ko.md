# 실습 — parted로 GPT 파티션 분할

## 핵심 복습

[**파티션 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/partitions/) (영문)

새 디스크에는 파티션 테이블이 없으므로 가장 먼저 파티션 테이블을 작성해야 합니다. `parted -s <disk> mklabel gpt`는 GPT 테이블을 기록하고, `mkpart`는 지정한 두 오프셋 사이에 파티션을 분할합니다. GPT는 기존 MBR의 한계를 해소합니다. 파티션을 편집한 뒤에는 `<disk>1`, `<disk>2` 장치 파일이 나타나도록 커널이 테이블을 다시 읽어야 하며(`partprobe <disk>`), 그 결과는 `lsblk`로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 `demo1`과 `demo2`라는 시연용 파티션을 분할합니다. 실제 챌린지에서는 다른 이름, 다른 크기, 다른 오프셋의 파티션을 요구합니다. 숫자를 그대로 복사하지 말고, 다른 조건에도 그대로 적용할 수 있는 절차를 익히세요.

이 페이지의 모든 출력 결과는 2 GiB 크기의 추가 디스크가 연결된 **AlmaLinux 10** VM(`parted` 3.6, `util-linux` 2.40.2)에서 직접 실행해 얻은 것입니다.

### 대상 디스크 식별하기: 장치 문자를 혼동하지 않기

이 실습에서 단 한 번의 실수도 용납되지 않는 단계입니다. 데이터를 덮어쓰는 명령어를 실행하기 전에 반드시 시스템이 올라가 있는 디스크가 무엇인지 확인하세요.

```bash
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
```

```text
NAME    SIZE TYPE MOUNTPOINTS
vda      10G disk
├─vda1    1M part
├─vda2  200M part /boot/efi
├─vda3    1G part /boot
└─vda4  8.8G part /
vdb       2G disk
```

`vda`에는 `/`, `/boot`, `/boot/efi`가 올라가 있으므로 절대 건드리지 마세요. 파티션과 마운트 지점이 전혀 없는 `vdb`가 비어 있는 추가 디스크입니다. 사용 중인 VM에 따라 장치 문자가 다를 수 있으므로 **짐작하지 말고 반드시 확인**한 뒤, 모든 명령어에서 작업 대상을 명시적으로 지정하세요.

비어 있는 디스크는 두 가지 출력 결과로 알아볼 수 있습니다. `blkid`는 아무 출력 없이 오류 코드로 종료하며, `parted`는 디스크 레이블을 인식하지 못한다고 알립니다.

```bash
sudo blkid /dev/vdb          # 출력 없음, 종료 코드 2
sudo parted -s /dev/vdb print
```

```text
Error: /dev/vdb: unrecognised disk label
Model: Virtio Block Device (virtblk)
Disk /dev/vdb: 2147MB
Sector size (logical/physical): 512B/512B
Partition Table: unknown
```

이 실습 내내 주시해야 할 항목은 **`Partition Table:`** 줄입니다. 처음에는 `unknown`으로 나타나고, 이후 `msdos` 또는 `gpt`로 바뀝니다.

### MBR과 GPT 비교: 두 가지 한계 직접 확인하기

연계 가이드에서는 두 방식의 차이를 다음과 같이 요약합니다.

| 항목 | MBR (`msdos`) | GPT |
|---|---|---|
| 주(primary) 파티션 | 최대 **4개** | 일반적으로 **128개** |
| 지원 디스크 크기 | **2 TiB** | 훨씬 큰 용량 지원 |
| 펌웨어 | 레거시 BIOS | **UEFI** (및 BIOS) |
| 백업 테이블 | 없음 | **있음** |

이 두 가지 한계는 이론상의 제약이 아니라 직접 확인해 볼 수 있습니다. `msdos` 테이블에서는 다섯 번째 주 파티션 생성이 거부됩니다.

```bash
sudo parted -s /dev/vdb mklabel msdos
sudo parted -s /dev/vdb mkpart primary 1MiB   101MiB
sudo parted -s /dev/vdb mkpart primary 101MiB 201MiB
sudo parted -s /dev/vdb mkpart primary 201MiB 301MiB
sudo parted -s /dev/vdb mkpart primary 301MiB 401MiB
sudo parted -s /dev/vdb mkpart primary 401MiB 501MiB    # 다섯 번째 파티션
```

```text
Error: Can't create any more partitions.
```

2 TiB 한계는 3 TiB 크기의 스파스(sparse) 파일(데이터를 쓰기 전까지는 실제 디스크 공간을 차지하지 않음)을 블록 장치로 연결해 확인할 수 있습니다.

```bash
sudo truncate -s 3T /var/tmp/gros.img     # "du" 결과는 0: 실제 할당된 공간 없음
LOOP=$(sudo losetup --find --show /var/tmp/gros.img)
sudo parted -s $LOOP mklabel msdos
sudo parted -s $LOOP mkpart primary 1MiB 100%
```

```text
Error: partition length of 6442448896 sectors exceeds the
msdos-partition-table-imposed maximum of 4294967295
```

오류 메시지가 정확한 수치를 보여 줍니다. 512바이트 섹터 4,294,967,295개는 정확히 2 TiB입니다. 같은 디스크에 GPT를 적용하면 전체 영역을 하나의 파티션으로 문제없이 생성합니다.

```bash
sudo parted -s $LOOP mklabel gpt
sudo parted -s $LOOP mkpart data 1MiB 100%
sudo parted -s $LOOP print
```

```text
Partition Table: gpt

Number  Start   End     Size    File system  Name  Flags
 1      1049kB  3299GB  3299GB               data
```

테스트 구성을 그대로 방치하지 마세요. `sudo losetup -d $LOOP`를 실행한 뒤 `sudo rm -f /var/tmp/gros.img`로 정리하세요.

### 파티션 테이블 작성: 아무 경고 없이 모든 것을 지우는 `mklabel`

이제 앞서 `msdos` 파티션 네 개를 만들어 둔 추가 디스크로 돌아가 보겠습니다. 경고도, 확인 질문도 없이 명령어 한 줄이면 끝납니다.

```bash
sudo parted -s /dev/vdb mklabel gpt      # 종료 코드 0
sudo parted -s /dev/vdb print
```

```text
Partition Table: gpt

Number  Start  End  Size  File system  Name  Flags
```

파티션 네 개가 모두 사라졌습니다. `mklabel`은 기존 테이블을 변환하는 명령어가 아니라 그 위에 새 테이블을 덮어씁니다. 즉, **기존 테이블에 정의되어 있던 모든 정보가 사라집니다**.

> `-s`(스크립트) 모드는 확인 프롬프트를 생략하므로 플레이북에서 자동화할 때 유용합니다. 그렇다고 무조건 "예(yes)"라고 답하는 것은 아닙니다. `parted`가 위험하다고 판단하는 작업에서는 "아니요(no)"를 선택하고 작업을 중단합니다(아래 문제 해결 표 참고). 다만 `mklabel`에서는 아예 확인 질문 자체가 나오지 않습니다.

### `mkpart`로 파티션 분할하기

`mkpart`는 파티션 이름, 선택적으로 파일 시스템 유형(단순 참고 정보일 뿐 실제 포맷은 수행하지 않음), 그리고 시작 경계와 끝 경계를 인자로 받습니다.

```bash
sudo parted -s /dev/vdb mkpart demo1 1MiB 257MiB     # 256 MiB
sudo parted -s /dev/vdb mkpart demo2 257MiB 897MiB   # 640 MiB
```

파티션 크기는 두 번째 경계값이 아니라 두 경계의 **차이**로 결정됩니다. `1MiB 257MiB`는 256 MiB 크기가 되며, 빈 공간이 생기지 않도록 다음 파티션은 이전 파티션이 끝난 지점에서 정확히 이어서 시작합니다. 첫 오프셋이 `0`이 아니라 `1MiB`인 이유는 1 MiB 정렬이 좋은 성능을 보장하는 표준 관례이기 때문이며, `parted`도 이를 기본 적용합니다.

`parted print`는 십진 메가바이트 단위로 표시하고, `lsblk`는 반올림된 이진 단위로 표시합니다. 따라서 268 MB와 256 MiB는 같은 크기를 가리킵니다.

```bash
sudo parted -s /dev/vdb print
```

```text
Number  Start   End    Size   File system  Name   Flags
 1      1049kB  269MB  268MB               demo1
 2      269MB   941MB  671MB               demo2
```

**File system** 열이 비어 있는 것은 정상입니다. 파티션은 생성되었지만 아직 포맷되지 않은 상태입니다. 포맷은 다음 단계에서 `mkfs.ext4`나 `mkfs.xfs`로 수행합니다.

### 커널, `/dev`, `partprobe`, 그리고 `udevadm settle`

파티션 정보는 세 계층에 걸쳐 존재하며, 세 곳이 동시에 갱신되지는 않습니다. 위에서 `mkpart` 두 번을 실행한 직후의 상태를 확인해 보겠습니다.

```bash
ls -l /dev/vdb*                 # brw-rw----. 1 root disk 252, 16 /dev/vdb
grep vdb /proc/partitions
```

```text
 252       16    2097152 vdb
 252       17     262144 vdb1
 252       18     655360 vdb2
```

커널(`/proc/partitions` 및 sysfs를 읽는 `lsblk`)은 이미 새 파티션을 인식하고 있지만, `/dev/vdb1`과 `/dev/vdb2` 장치 파일은 아직 생성되지 않았습니다. 이 파일들은 **udev**가 비동기적으로 생성하기 때문입니다. 장치 파일이 아직 없는 상태에서 해당 경로를 대상으로 실행하는 모든 명령어(`mkfs`, `pvcreate`, `mount`)는 실패합니다.

이 시간 차는 매우 짧고 불규칙합니다. 동일한 `mkpart` 직후에 `test -e`를 세 번 연속 실행했을 때 다음과 같은 결과가 나왔습니다.

```text
run 1: node ABSENT immediatement
run 2: node present immediatement
run 3: node present immediatement
```

따라서 스크립트에서든 수동 작업에서든 `mkfs`나 `pvcreate`로 넘어가기 전에 다음 두 명령을 습관적으로 실행해야 합니다.

```bash
sudo partprobe /dev/vdb        # 커널에 파티션 테이블을 다시 읽도록 요청
sudo udevadm settle            # udev가 /dev 장치 노드 생성을 마칠 때까지 대기
```

두 명령은 역할이 다릅니다. `partprobe`는 **커널**에 요청을 보내고, `udevadm settle`은 **udev**의 처리가 끝날 때까지 기다립니다. 위에서 본 문제는 두 번째 명령이 해결하며, 첫 번째 명령은 커널 자체가 새 테이블을 아직 읽어 들이지 않았을 때 필요합니다.

### 파티션 유형: `parted` 플래그와 `sgdisk` 코드

파티션 유형은 해당 파티션의 용도(LVM, RAID, 스왑, EFI 등)를 나타냅니다. 파티션 내부 데이터를 바꾸지는 않지만 `pvcreate`, `mdadm`, OS 설치 프로그램 등이 이 값을 참조합니다. 두 가지 도구가 디스크의 동일한 바이트를 설정합니다. `parted`에서는 플래그(flag)를 사용합니다.

```bash
sudo parted -s /dev/vdb set 1 lvm on
```

`sgdisk`에서는 16진수 네 자리 코드를 사용합니다(`8300` Linux 파일 시스템, `8e00` LVM, `fd00` RAID, `ef00` EFI).

```bash
sudo sgdisk -t 2:8e00 /dev/vdb
```

`sgdisk -p`를 실행하면 두 명령의 결과가 `Code` 열에 동일하게 반영된 것을 볼 수 있습니다.

```text
Number  Start (sector)    End (sector)  Size       Code  Name
   1            2048          526335   256.0 MiB   8E00  demo1
   2          526336         1837055   640.0 MiB   8E00  demo2
```

`parted print` 역시 두 파티션 모두에 `lvm` 플래그가 설정된 상태로 표시합니다. 네 자리 코드는 `sgdisk`가 제공하는 축약 표기일 뿐이며, 테이블에 실제로 기록되는 값은 128비트 GUID입니다. 이는 `sgdisk -i`로 확인할 수 있습니다.

```bash
sudo sgdisk -i 1 /dev/vdb
```

```text
Partition GUID code: E6D6D379-F507-44C2-A23C-238F2A3DF928 (Linux LVM)
Partition unique GUID: 8679E621-F137-4C28-87D7-31EB3BC8B89B
First sector: 2048 (at 1024.0 KiB)
Partition size: 524288 sectors (256.0 MiB)
Partition name: 'demo1'
```

여기에는 서로 다른 두 가지 GUID가 있습니다. **유형** GUID는 전 세계의 모든 LVM 파티션에서 동일한 값이며, 파티션 고유 GUID는 파티션마다 유일한 값으로 `/etc/fstab`의 `PARTUUID`로 사용됩니다.

> AlmaLinux 10에는 `sgdisk`와 `gdisk`가 **기본 설치되어 있지 않으며**, `gdisk` 패키지는 기본 리포지토리가 아닌 EPEL에서 제공됩니다(`sudo dnf install epel-release && sudo dnf install gdisk`). 반면 `parted`와 `fdisk`는 기본으로 설치되어 있습니다. 직접 제어할 수 없는 머신에서는 `sgdisk`가 있을 것이라고 가정하지 마세요.

### 파티션 테이블 백업, 문제 해결, 디스크 완전 초기화

GPT 테이블은 크기가 수십 킬로바이트에 불과해 명령어 한 줄로 백업할 수 있습니다. 장황한 주의 문구보다 훨씬 실용적인 안전장치입니다.

```bash
sudo sgdisk --backup=/root/vdb-gpt.bak /dev/vdb   # 여기서는 17920바이트 크기
sudo sgdisk --zap-all /dev/vdb                    # 모든 파티션 정보 삭제
sudo sgdisk --load-backup=/root/vdb-gpt.bak /dev/vdb
sudo partprobe /dev/vdb && sudo udevadm settle
```

복원 후 `parted print`를 실행하면 파티션과 이름, 플래그가 이전과 똑같이 돌아와 있습니다. 주의할 점은 백업되는 대상이 데이터가 아니라 **파티션 테이블**이라는 사실입니다. 다만 잘못된 `mklabel` 실행으로 보이지 않게 된 데이터는 테이블만 복원해도 다시 찾을 수 있습니다.

또한 GPT는 디스크 끝에 **백업 복사본**을 하나 더 보관합니다. 기본 헤더(섹터 1~33)를 덮어쓴 뒤 다시 읽어 보면 `sgdisk`가 자동으로 백업 헤더로 전환합니다.

```text
Caution: invalid main GPT header, but valid backup; regenerating main header
from backup!
Main header: ERROR
Backup header: OK
```

앞선 MBR/GPT 비교표에서 설명한 이중화 기능이 실제로 동작하는 모습입니다. `sgdisk --verify /dev/vdb`로 상태를 진단하고, `--load-backup`으로 복구하면 오류 없음("No problems found") 상태로 되돌릴 수 있습니다.

| 증상 | 추정 원인 |
|---|---|
| `Error: unrecognised disk label` | 디스크에 파티션 테이블이 없음: 먼저 `mklabel`로 테이블 작성 필요 |
| `Error: Can't create any more partitions.` | `msdos` 테이블에서 주 파티션 4개 한도에 도달: `gpt`로 테이블 재생성 필요 |
| `mkpart` 직후 `/dev/<disk>N` 장치를 찾을 수 없음 | udev가 아직 `/dev` 장치 노드 생성을 마치지 않음: `sudo udevadm settle` 실행 |
| `Warning: Partition /dev/... is being used.` 및 종료 코드 1 | 디스크의 파티션이 마운트되어 있어 `parted -s`가 작업을 거부하고 중단함. 먼저 마운트 해제 필요 |
| 새로 만든 파티션에 생성하지 않은 `FSTYPE` 표시 | 이전 파일 시스템의 서명이 남아 있음: 해당 파티션에 `wipefs -a` 실행 |

마지막 항목은 조금 더 짚고 넘어갈 필요가 있습니다. **디스크 전체**에 `wipefs -a`를 실행하면 디스크 앞부분에 있는 서명만 지워집니다. 디스크 뒤쪽 영역에 남아 있던 XFS나 ext4 서명은 그대로 살아남아, 새 파티션이 해당 위치를 덮는 순간 다시 나타납니다. 따라서 디스크를 완전히 초기화하려면 반드시 파티션을 먼저 지우는 2단계로 작업해야 합니다.

```bash
for p in /dev/vdb[0-9]*; do sudo wipefs -a "$p"; done
sudo wipefs -a /dev/vdb
```

```text
/dev/vdb2: 4 bytes were erased at offset 0x00000000 (xfs): 58 46 53 42
/dev/vdb: 8 bytes were erased at offset 0x00000200 (gpt): 45 46 49 20 50 41 52 54
/dev/vdb: 8 bytes were erased at offset 0x7ffffe00 (gpt): 45 46 49 20 50 41 52 54
/dev/vdb: 2 bytes were erased at offset 0x000001fe (PMBR): 55 aa
/dev/vdb: calling ioctl to re-read partition table: Success
```

`wipefs`는 디스크 시작과 끝에 있는 **두** GPT 복사본과 보호용 MBR(protective MBR)을 모두 제거합니다. 완전히 초기화되었는지는 다음 명령으로 확인합니다.

```bash
sudo lsblk -f /dev/vdb
```

```text
NAME FSTYPE FSVER LABEL UUID FSAVAIL FSUSE% MOUNTPOINTS
vdb
```

파티션도, 파일 시스템 서명도 모두 사라져 디스크가 새로 파티션을 분할할 수 있는 깨끗한 상태가 되었습니다.
