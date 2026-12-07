# 실습 — 논리 볼륨 영구 확장

## 핵심 복습

[**LVM 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/lvm/) (영문)

논리 볼륨(LV)은 마운트된 상태에서도 확장할 수 있습니다. 이때 작업 순서가 중요합니다. 먼저 `lvextend`로 논리 볼륨을 확장한 뒤, 그 위에 올라간 **파일 시스템**을 확장해야 합니다(XFS는 `xfs_growfs`, ext4는 `resize2fs`). 논리 볼륨만 늘리고 파일 시스템을 확장하지 않는 것이 가장 흔한 실수이며, 이 경우 추가된 공간은 보이지 않습니다. 재부팅 후 유지(영속성)는 항상 `/etc/fstab`에 **UUID** 기준으로 등록해 보장합니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 스토리지 구성을 직접 만듭니다. 볼륨 그룹(VG) `vgatelier`와 논리 볼륨(LV) `lvarchives`를 생성해 `/srv/archives`에 마운트합니다. 실제 챌린지에서는 다른 이름, 다른 마운트 지점, 다른 크기를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다.

아래의 모든 출력 결과는 `lvm2-2.03.36`, `xfsprogs-6.16.0`, `e2fsprogs-1.47.1`이 설치된 **AlmaLinux 10.2** VM에서 직접 실행해 얻은 것입니다. LVM 출력 메시지는 버전에 따라 형식이 달라지므로, 짐작하지 말고 실제 출력 내용을 직접 확인하세요.

### 가장 먼저 할 일: 작업 대상 디스크 확인하기

아무 일도 아닌 것처럼 보이지만, 정작 놓치는 날 큰 사고로 이어지는 예방 조치입니다. LVM 명령어는 시스템 디스크를 덮어쓸 때도 별도로 확인을 묻지 않습니다. 따라서 작업 대상을 지정하기 전에 먼저 **현재 어떤 디스크가 있는지** 확인하세요.

```bash
lsblk
sudo pvs
```

```text
NAME   MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
sr0     11:0    1   46K  0 rom
vda    252:0    0   10G  0 disk
├─vda1 252:1    0    1M  0 part
├─vda2 252:2    0  200M  0 part /boot/efi
├─vda3 252:3    0    1G  0 part /boot
└─vda4 252:4    0  8.8G  0 part /
vdb    252:16   0    2G  0 disk
```

`pvs`는 **아무것도** 출력하지 않습니다. 이 머신에는 아직 LVM 물리 볼륨(PV)이 하나도 없다는 뜻입니다. `lsblk` 출력을 보면 `/dev/vda`가 일반 파티션 형태로 `/boot`, `/boot/efi`, `/`를 담고 있습니다. 이 디스크는 시스템 디스크이므로 건드리지 마세요. 비어 있는 디스크는 마운트 지점이 전혀 없는 2 GiB 크기의 `/dev/vdb`입니다.

다른 설치 환경에서는 `/` 자체가 논리 볼륨 안에 들어 있을 수도 있습니다. 그런 경우에는 `pvs`가 결과를 출력하고, `lsblk`의 `vda` 아래에 `lvm` 유형의 항목이 표시됩니다. 단축 표현에 의존하지 말고 **항상 대상을 명시적으로 지정**(`/dev/vdb1`)해야 하는 이유가 바로 여기에 있습니다.

### PV / VG / LV 계층 구조

LVM은 세 개의 계층을 쌓아 올리는 구조이며, 나머지 모든 개념이 여기서 출발합니다.

| 계층 | 설명 | 생성 명령어 |
|---|---|---|
| **PV** (*Physical Volume*, 물리 볼륨) | LVM용으로 초기화한 디스크 또는 파티션 | `pvcreate` |
| **VG** (*Volume Group*, 볼륨 그룹) | 하나 이상의 PV를 하나로 묶은 저장 공간 풀 | `vgcreate` |
| **LV** (*Logical Volume*, 논리 볼륨) | VG에서 잘라내어 포맷하고 마운트하는 볼륨 | `lvcreate` |

이 구조의 장점은 논리 볼륨이 특정 디스크 하나에 묶이지 않는다는 점입니다. LV가 가득 차면 VG에서 공간을 더 끌어와 확장하고, VG의 여유 공간이 부족해지면 디스크를 하나 더 추가하면 됩니다. 다시 포맷할 필요도, 마운트 해제할 필요도 없습니다.

계층별로 반드시 외워 두어야 할 조회 명령어 세 가지는 `pvs`, `vgs`, `lvs`입니다. 더 자세한 정보가 필요할 때는 각각 `pvdisplay`, `vgdisplay`, `lvdisplay`를 사용합니다.

### 시연용 LVM 스택 구성하기

먼저 비어 있는 디스크를 LVM 플래그가 설정된 두 개의 파티션으로 나눕니다. 하나가 아니라 두 개로 나누는 이유는, 뒤에서 이미 가득 찬 볼륨 그룹을 확장하는 방법을 보여 주기 위해서입니다.

```bash
sudo parted -s /dev/vdb mklabel gpt
sudo parted -s /dev/vdb mkpart lvm1 1MiB 1300MiB
sudo parted -s /dev/vdb mkpart lvm2 1300MiB 100%
sudo parted -s /dev/vdb set 1 lvm on
sudo parted -s /dev/vdb set 2 lvm on
sudo partprobe /dev/vdb
lsblk /dev/vdb
```

```text
NAME   MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
vdb    252:16   0    2G  0 disk
├─vdb1 252:17   0  1.3G  0 part
└─vdb2 252:18   0  747M  0 part
```

이제 LVM 계층 자체를 구성합니다.

```bash
sudo pvcreate /dev/vdb1
sudo vgcreate vgatelier /dev/vdb1
sudo lvcreate -L 512M -n lvarchives vgatelier
```

```text
  Physical volume "/dev/vdb1" successfully created.
  Creating devices file /etc/lvm/devices/system.devices
  Volume group "vgatelier" successfully created
  Logical volume "lvarchives" created.
```

`Creating devices file` 줄은 이 머신에서 `pvcreate`를 처음 실행할 때 나타납니다. LVM 2.03은 자신이 사용하도록 허용한 장치 목록을 `/etc/lvm/devices/system.devices` 파일에 기록해 둡니다. 오류가 아니라 안내 메시지입니다.

생성된 논리 볼륨은 `/dev/vgatelier/lvarchives`와 `/dev/mapper/vgatelier-lvarchives`라는 두 개의 동일한 경로로 접근할 수 있습니다. 이제 계층별로 상태를 확인합니다.

```bash
sudo pvs
sudo vgs
sudo lvs
```

```text
  PV         VG        Fmt  Attr PSize  PFree
  /dev/vdb1  vgatelier lvm2 a--  <1.27g 784.00m

  VG        #PV #LV #SN Attr   VSize  VFree
  vgatelier   1   1   0 wz--n- <1.27g 784.00m

  LV         VG        Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  lvarchives vgatelier -wi-a----- 512.00m
```

모든 판단의 기준이 되는 열은 `VFree`입니다. 풀에 784 MiB가 남아 있으며, 바로 이 크기가 확장 가능한 여유 공간입니다.

남은 작업은 일반 파티션과 마찬가지로 포맷하고 마운트하는 것입니다.

```bash
sudo mkfs.xfs /dev/vgatelier/lvarchives
sudo mkdir -p /srv/archives
sudo mount /dev/vgatelier/lvarchives /srv/archives
findmnt /srv/archives
df -h /srv/archives
```

```text
TARGET        SOURCE                           FSTYPE OPTIONS
/srv/archives /dev/mapper/vgatelier-lvarchives xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

```text
Filesystem                        Size  Used Avail Use% Mounted on
/dev/mapper/vgatelier-lvarchives  448M   35M  414M   8% /srv/archives
```

버그로 오해하기 쉬운 첫 번째 차이가 여기 나타납니다. LV 크기는 **512 MiB**인데 `df` 출력에는 **448 MiB**로 표시됩니다. 이 차이는 내부 저널(4 KiB 블록 16,384개, 즉 64 MiB로 `mkfs.xfs` 출력에서 확인 가능)을 비롯한 XFS 메타데이터가 차지하는 공간 때문입니다. `lvs`는 그릇(볼륨)의 크기를 측정하고, `df`는 실제 파일을 저장할 수 있는 남은 공간을 측정하므로 두 수치는 결코 일치하지 않습니다.

### UUID로 마운트를 영구 등록하기

수동으로 실행한 `mount`는 재부팅하면 사라집니다. 재부팅 후에도 자동으로 다시 마운트되게 하려면 `/etc/fstab`에 한 줄을 추가해야 하며, 이때 장치 이름 대신 반드시 파일 시스템의 **UUID**로 지정해야 합니다.

```bash
sudo blkid /dev/vgatelier/lvarchives
```

```text
/dev/vgatelier/lvarchives: UUID="2b81f1ac-3778-4231-abe1-6c853d55ee33" BLOCK_SIZE="512" TYPE="xfs"
```

```text title="/etc/fstab"
UUID=2b81f1ac-3778-4231-abe1-6c853d55ee33  /srv/archives  xfs  defaults  0 0
```

여섯 개의 열은 순서대로 소스(UUID), 마운트 지점, 파일 시스템 유형, 마운트 옵션, `dump`(레거시 기능으로 `0` 지정), 부팅 시 `fsck` 검사 순서입니다. XFS는 부팅 시 `fsck`를 사용하지 않으므로 검사 순서를 `0`으로 둡니다.

> **편집하기 전에 반드시 백업하세요.** `/etc/fstab`에 잘못된 줄이 하나라도 있으면 머신이 복구 모드(rescue mode)로 부팅될 수 있습니다. `sudo cp -a /etc/fstab /root/fstab.bak` 명령은 1초면 충분합니다.

설정이 올바른지 확인하는 작업은 **재부팅 없이** 서로 보완하는 두 가지 명령어로 수행합니다.

```bash
sudo mount -a           # 마운트되지 않은 항목을 실제로 모두 마운트 시도
sudo findmnt --verify   # 아무것도 마운트하지 않고 파일 구문과 유효성만 검증
```

`mount -a`가 아무 출력도 없이 끝나면 성공입니다. 반면 `findmnt --verify`는 문제가 없을 때도 메시지를 출력합니다.

```text

0 parse errors, 0 errors, 1 warning
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload
```

이 경고는 결코 가볍게 넘길 내용이 아니므로 원리를 짚고 넘어가야 합니다. systemd는 부팅 시 `/etc/fstab`의 내용을 **기반으로** 마운트 유닛을 생성해 메모리에 올려 두고 사용합니다. 따라서 구성을 다시 불러오지 않으면 실제 마운트는 활성화되어 있더라도 systemd는 새로 추가된 항목을 알지 못합니다. AlmaLinux의 `/etc/fstab` 파일 상단 주석에서도 안내하듯 다음 명령을 실행해야 합니다.

```bash
sudo systemctl daemon-reload
sudo findmnt --verify
```

```text
Success, no errors or warnings detected
```

이제 잘못된 줄이 들어갔을 때 어떤 일이 벌어지는지 살펴봅니다. 다시 읽어 봐도 쉽게 놓치는 오타처럼 UUID에서 딱 한 글자만 바꿔 보겠습니다(`...ee33`을 `...ee34`로 변경).

```bash
sudo umount /srv/archives
# /etc/fstab에서 UUID의 마지막 글자를 수정한 상태
sudo mount -a
```

```text
mount: /srv/archives: can't find UUID=2b81f1ac-3778-4231-abe1-6c853d55ee34.
```

`findmnt --verify`는 훨씬 더 명확하게 알려 주며, 문제를 감지하기 위해 마운트를 해제할 필요조차 없습니다.

```text
/srv/archives
   [E] unreachable on boot required source: UUID=2b81f1ac-3778-4231-abe1-6c853d55ee34
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload

0 parse errors, 1 error, 1 warning
```

`unreachable on boot` 메시지는 다음 재부팅 시 정확히 어떤 장애가 발생할지 그대로 보여 줍니다. `fstab` 항목을 테스트할 때 **절대** 재부팅으로 확인해서는 안 되는 이유가 바로 이것입니다. 머신을 아직 복구할 수 있는 상태에서 운영 중에 바로 검증하세요.

### 두 단계 확장: `lvs`가 보는 크기와 `df`가 보는 크기

이제 핵심 내용이자 시험에서 점수를 잃기 가장 쉬운 실수를 다룹니다. 볼륨에는 이미 데이터가 들어 있으며(`/srv/archives`에 50 MiB 파일을 생성해 둔 상태), 마운트 해제하지 **않습니다**. 모든 작업은 온라인으로 진행합니다.

```bash
sudo lvextend -L 768M /dev/vgatelier/lvarchives
```

```text
  Size of logical volume vgatelier/lvarchives changed from 512.00 MiB (128 extents) to 768.00 MiB (192 extents).
  Logical volume vgatelier/lvarchives successfully resized.
```

LVM은 분명히 성공했다고 알립니다. 하지만 결과를 확인해 보면 다음과 같습니다.

```bash
sudo lvs vgatelier/lvarchives
df -h /srv/archives
```

```text
  LV         VG        Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  lvarchives vgatelier -wi-ao---- 768.00m

Filesystem                        Size  Used Avail Use% Mounted on
/dev/mapper/vgatelier-lvarchives  448M   85M  364M  19% /srv/archives
```

반드시 알아볼 수 있어야 하는 중간 상태입니다. **`lvs`는 768 MiB라고 표시하지만 `df`는 여전히 448 MiB를 표시합니다**. 그릇(논리 볼륨)은 커졌지만 파일 시스템은 그 사실을 아직 모릅니다. 새로 추가한 256 MiB는 분명히 존재하지만 어떤 파일도 그 공간을 사용할 수 없습니다. 여기서 멈춘 응시자는 작업의 절반만 끝내 놓고 다 했다고 착각하게 됩니다.

두 번째 단계에서 파일 시스템에 변경된 크기를 반영합니다. XFS에서는 `xfs_growfs` 명령을 사용합니다.

```bash
sudo xfs_growfs /srv/archives
df -h /srv/archives
```

```text
data blocks changed from 131072 to 196608
```

```text
Filesystem                        Size  Used Avail Use% Mounted on
/dev/mapper/vgatelier-lvarchives  704M   90M  615M  13% /srv/archives
```

이제서야 `df`도 늘어난 크기를 반영합니다. 여기서 `xfs_growfs`에는 크기 인자를 **지정하지 않는다**는 점에 주목하세요. 장치가 제공하는 가용 공간을 자동으로 전부 사용합니다. 인자로는 **마운트 지점**을 전달하며, 파일 시스템은 반드시 **마운트된 상태**여야 합니다.

```bash
sudo xfs_growfs /dev/vgatelier/lvtest    # 마운트되지 않은 볼륨
```

```text
xfs_growfs: /dev/vgatelier/lvtest is not a mounted XFS filesystem
```

참고로 마운트된 볼륨이라면 `xfs_growfs`는 마운트 지점뿐 아니라 장치 경로도 허용하며, 이곳의 `xfsprogs-6.16.0` 환경에서도 두 방식 모두 동작했습니다. 그럼에도 매뉴얼에서 공식적으로 안내하는 방식인 마운트 지점을 사용하는 습관을 들이세요.

### `lvextend -r`: 두 단계를 명령어 하나로 처리하기

`-r`(`--resizefs`) 옵션은 논리 볼륨 확장 **및** 파일 시스템 확장을 한 번에 이어서 실행합니다. 파일 시스템 확장을 잊어버릴 가능성을 없애 주므로 반드시 익혀 두어야 할 습관입니다.

```bash
sudo lvextend -r -L +128M /dev/vgatelier/lvarchives
```

```text
  File system xfs found on vgatelier/lvarchives mounted at /srv/archives.
  Size of logical volume vgatelier/lvarchives changed from 768.00 MiB (192 extents) to 896.00 MiB (224 extents).
  Extending file system xfs to 896.00 MiB (939524096 bytes) on vgatelier/lvarchives...
xfs_growfs /dev/vgatelier/lvarchives
[...]
data blocks changed from 196608 to 229376
xfs_growfs done
  Extended file system xfs on vgatelier/lvarchives.
  Logical volume vgatelier/lvarchives successfully resized.
```

LVM은 내부 동작을 숨기지 않습니다. 파일 시스템을 식별하고 마운트 지점을 알려 준 다음, **대신 실행하는 명령어**(`xfs_growfs /dev/vgatelier/lvarchives`)와 그 결과까지 화면에 그대로 출력합니다. `df`로도 확인할 수 있습니다.

```text
Filesystem                        Size  Used Avail Use% Mounted on
/dev/mapper/vgatelier-lvarchives  832M   93M  740M  12% /srv/archives
```

크기 표기 방식은 크게 두 가지가 함께 쓰여 자주 혼동됩니다.

| 표기 형식 | 의미 | 예시 |
|---|---|---|
| `-L 768M` | 목표 **절대** 크기 | 볼륨 크기가 768 MiB가 됨 |
| `-L +128M` | 현재 크기에 **추가** | 기존보다 128 MiB 증가 |
| `-l +100%FREE` | **익스텐트**(extent) 단위로 VG의 남은 공간 전부 사용 | 아래 내용 참고 |

대문자 `-L`은 사람이 읽기 쉬운 용량 단위를 사용하고, 소문자 `-l`은 볼륨 그룹의 할당 단위인 **익스텐트**(extent) 단위를 사용합니다.

### LVM이 거부하는 작업들

실제로 막혔을 때 화면에서 마주하게 될 세 가지 거부 메시지를 직접 확인하는 편이 긴 설명보다 훨씬 효과적입니다.

**여유 공간을 초과하는 확장.** 현재 볼륨 크기는 896 MiB이고 VG에는 400 MiB만 남아 있는데 4 GiB로 확장을 요청해 보겠습니다.

```bash
sudo lvextend -r -L 4G /dev/vgatelier/lvarchives
```

```text
  File system xfs found on vgatelier/lvarchives mounted at /srv/archives.
  Insufficient free space: 800 extents needed, but only 100 available
```

메시지가 기가바이트가 아니라 **익스텐트**(extent) 개수로 계산해 표시하므로 처음 보면 당황할 수 있습니다. 앞서 확인한 출력의 `512.00 MiB (128 extents)`에서 환산 기준을 알 수 있는데, 기본 익스텐트 크기는 4 MiB입니다. 즉 800 extents는 부족한 약 3.1 GiB를 뜻하고, 100 extents는 `vgs`의 `VFree`에 표시되던 400 MiB의 여유 공간을 뜻합니다. 명령어가 실제 작업을 시작하기 전에 실패하므로 시스템에는 아무런 변경도 일어나지 않습니다.

**XFS 축소 시도.** 가이드에 적혀 있듯 머신에서도 이를 그대로 거부합니다.

```bash
sudo lvreduce -r -L 512M /dev/vgatelier/lvarchives
```

```text
  File system xfs found on vgatelier/lvarchives mounted at /srv/archives.
  File system size (896.00 MiB) is larger than the requested size (512.00 MiB).
  File system reduce is required and not supported (xfs).
```

`not supported (xfs)`는 LVM의 제약이 아니라 XFS 자체의 한계입니다. XFS 파일 시스템은 어떤 환경에서도 크기를 줄일 수 없습니다. 크기를 줄이는 유일한 방법은 데이터를 백업한 뒤 볼륨을 더 작게 다시 만들고 복원하는 것뿐입니다. 실무적으로 중요한 교훈은 **XFS 확장은 되돌릴 수 없는 일방통행**이라는 점입니다. 따라서 충분한 고민 없이 VG의 100%를 한꺼번에 할당하지 마세요.

또한 `-r` 없이 `lvreduce`만 실행하면 파일 시스템은 그대로 둔 채 아래쪽 논리 볼륨만 잘라 버립니다. 이는 데이터를 손실하는 가장 빠른 지름길입니다. 축소할 때는 확장과 반대의 순서(파일 시스템 먼저, 볼륨 나중)로 진행해야 하며, `-r` 옵션이 바로 이 순서를 안전하게 처리합니다.

**마운트되지 않은 XFS 확장.** 불가능한 작업은 아니지만, LVM이 중간에 볼륨을 마운트해도 되는지 확인을 요청합니다.

```bash
sudo lvextend -r -L +100M /dev/vgatelier/lvtest
```

```text
  File system xfs found on vgatelier/lvtest.
  File system mount is needed for extend.
Continue with xfs file system extend steps: mount, xfs_growfs? [y/n]:[n]
  File system not extended.
```

`n`(기본값)을 입력하면 작업 **전체**가 취소됩니다. 볼륨과 파일 시스템 모두 변경되지 않으며 `lvs`로 이를 확인할 수 있습니다. 무엇보다 이런 확인 프롬프트가 뜬다는 사실을 기억해야 합니다. 비대화형 스크립트에서는 이 프롬프트 때문에 작업이 멈추거나 조용히 실패할 수 있습니다.

### 볼륨 그룹이 가득 찼을 때: `vgextend`

`Insufficient free space`가 나왔다고 해서 "더 큰 디스크를 새로 사야 한다"는 뜻은 아닙니다. VG는 저장 공간 풀이므로, 여기에 두 번째 물리 볼륨을 추가하면 됩니다.

```bash
sudo pvcreate /dev/vdb2
sudo vgextend vgatelier /dev/vdb2
sudo pvs
sudo vgs vgatelier
```

```text
  Physical volume "/dev/vdb2" successfully created.
  Volume group "vgatelier" successfully extended
```

```text
  PV         VG        Fmt  Attr PSize   PFree
  /dev/vdb1  vgatelier lvm2 a--   <1.27g 400.00m
  /dev/vdb2  vgatelier lvm2 a--  744.00m 744.00m

  VG        #PV #LV #SN Attr   VSize VFree
  vgatelier   2   1   0 wz--n- 1.99g <1.12g
```

이제 VG는 물리 볼륨 2개(`#PV`)와 1.12 GiB의 여유 공간을 갖게 되었습니다. 데이터 마이그레이션이나 서비스 중단 없이 단일 디스크의 용량 한계를 넘어서는 방법이 바로 이것입니다.

### 파일 시스템에 맞는 도구를 자동으로 선택하는 `-r`

`-r`은 `xfs_growfs`의 동의어가 아닙니다. LVM이 파일 시스템 유형을 자동으로 감지해 그에 맞는 도구를 호출합니다. 이번에는 **ext4**로 두 번째 볼륨을 만들어 확인해 보겠습니다.

```bash
sudo lvcreate -L 200M -n lvjournal vgatelier
sudo mkfs.ext4 -q /dev/vgatelier/lvjournal
sudo mkdir -p /srv/journal
sudo mount /dev/vgatelier/lvjournal /srv/journal
sudo lvextend -r -L +200M /dev/vgatelier/lvjournal
```

```text
  File system ext4 found on vgatelier/lvjournal mounted at /srv/journal.
  Size of logical volume vgatelier/lvjournal changed from 200.00 MiB (50 extents) to 400.00 MiB (100 extents).
  Extending file system ext4 to 400.00 MiB (419430400 bytes) on vgatelier/lvjournal...
resize2fs /dev/vgatelier/lvjournal
resize2fs 1.47.1 (20-May-2024)
Filesystem at /dev/vgatelier/lvjournal is mounted on /srv/journal; on-line resizing required
old_desc_blocks = 2, new_desc_blocks = 4
The filesystem on /dev/vgatelier/lvjournal is now 409600 (1k) blocks long.

resize2fs done
  Extended file system ext4 on vgatelier/lvjournal.
  Logical volume vgatelier/lvjournal successfully resized.
```

첫 번째 줄을 XFS 볼륨의 출력과 비교해 보세요. `File system xfs found` 대신 `File system ext4 found`가 출력되었고, `xfs_growfs` 대신 `resize2fs`가 호출되었습니다. 사용자가 입력한 명령어는 완전히 동일합니다. 대상 파일 시스템에 어떤 전용 도구를 써야 하는지 일일이 신경 쓰지 않아도 된다는 점이 바로 `-r`의 핵심 장점입니다.

그리고 ext4는 XFS와 달리 **축소**도 지원합니다.

```bash
sudo lvreduce -r -L 250M /dev/vgatelier/lvjournal
```

```text
  Rounding size to boundary between physical extents: 252.00 MiB.
  File system ext4 found on vgatelier/lvjournal mounted at /srv/journal.
  File system size (400.00 MiB) is larger than the requested size (252.00 MiB).
  File system reduce is required using resize2fs.
  File system unmount is needed for reduce.
  File system fsck will be run before reduce.
  Reducing file system ext4 to 252.00 MiB (264241152 bytes) on vgatelier/lvjournal...
unmount /srv/journal
unmount done
e2fsck /dev/vgatelier/lvjournal
/dev/vgatelier/lvjournal: 11/102400 files (0.0% non-contiguous), 32142/409600 blocks
e2fsck done
resize2fs /dev/vgatelier/lvjournal 258048k
[...]
remount /dev/vgatelier/lvjournal /srv/journal
remount done
  Reduced file system ext4 on vgatelier/lvjournal.
  Size of logical volume vgatelier/lvjournal changed from 400.00 MiB (100 extents) to 252.00 MiB (63 extents).
```

이 출력 하나에 세 가지 교훈이 담겨 있습니다. 첫째, `250M`이 `252.00 MiB`로 조정되었습니다. 요청한 크기는 항상 익스텐트 크기(여기서는 4 MiB)의 배수로 올림 처리되며 LVM이 이를 명시적으로 알려 줍니다. 둘째, 축소는 온라인 작업이 **아닙니다**. LVM이 먼저 마운트 해제한 뒤 `e2fsck`로 검사하고 크기를 줄인 다음 다시 마운트합니다. 셋째, 파일 시스템을 먼저 줄이고 논리 볼륨을 나중에 줄이는 등 확장과 정확히 반대 순서로 진행됩니다.

### 남은 공간 전부 할당하기: `-l +100%FREE`

볼륨에 남은 여유 공간을 전부 할당하고 싶다면 `-l +100%FREE`를 사용하면 직접 계산할 필요가 없습니다.

```bash
sudo lvextend -r -l +100%FREE /dev/vgatelier/lvarchives
```

```text
  File system xfs found on vgatelier/lvarchives mounted at /srv/archives.
  Size of logical volume vgatelier/lvarchives changed from 896.00 MiB (224 extents) to <1.75 GiB (447 extents).
  Extending file system xfs to <1.75 GiB (1874853888 bytes) on vgatelier/lvarchives...
xfs_growfs /dev/vgatelier/lvarchives
data blocks changed from 229376 to 457728
xfs_growfs done
  Extended file system xfs on vgatelier/lvarchives.
  Logical volume vgatelier/lvarchives successfully resized.
```

```bash
sudo vgs -o vg_name,vg_extent_size,vg_extent_count,vg_free_count vgatelier
df -h /srv/archives
```

```text
  VG        Ext   #Ext Free
  vgatelier 4.00m  510    0
```

```text
Filesystem                        Size  Used Avail Use% Mounted on
/dev/mapper/vgatelier-lvarchives  1.7G  116M  1.6G   7% /srv/archives
```

`Free`가 0으로 떨어져 남은 익스텐트가 하나도 없습니다. 이 출력으로 익스텐트 크기가 4 MiB이고 두 물리 볼륨의 전체 익스텐트 수가 510개라는 점도 함께 확인할 수 있습니다.

`1.75 GiB` 앞의 `<` 기호는 화면 표시용 반올림으로 인해 실제 크기가 1.75 GiB보다 약간 작다는 뜻입니다. 이 표기는 `pvs`(`<1.27g`)와 `vgs` 출력에서도 동일하게 나타납니다.

마지막으로 LVM이 일반 파티션보다 뛰어난 이유를 보여 주는 세부 정보를 확인합니다. 파일 시스템 쪽에서는 아무런 변화도 보이지 않지만, 실제로는 볼륨이 **두 디스크에 걸쳐** 확장되어 있습니다.

```bash
sudo lvs -o lv_name,seg_pe_ranges vgatelier/lvarchives
```

```text
  LV         PE Ranges
  lvarchives /dev/vdb1:0-223
  lvarchives /dev/vdb1:287-323
  lvarchives /dev/vdb2:0-185
```

세 개의 세그먼트, 두 개의 물리 볼륨, 그리고 단 하나의 마운트 지점입니다. `vdb1`의 224번부터 286번 익스텐트 사이의 빈 구간은 다른 논리 볼륨이 차지하고 있는 영역입니다.

### 볼륨을 확장해도 변하지 않는 것

재부팅 후 유지(영속성)를 확인할 때 안심할 수 있는 중요한 사실이 있습니다. `lvextend`나 `xfs_growfs`를 실행해도 **파일 시스템의 UUID는 바뀌지 않습니다**. 세 차례에 걸쳐 연속으로 확장한 뒤에도 `blkid`는 최초 포맷 시점과 동일한 값을 반환합니다.

```text
2b81f1ac-3778-4231-abe1-6c853d55ee33
```

따라서 처음에 작성해 둔 `/etc/fstab` 항목은 그대로 유효하며, 확장 전에 저장해 둔 데이터도 온전히 남아 있습니다. 즉, 볼륨을 확장할 때는 `fstab`을 **전혀** 수정할 필요가 없습니다. 영구 마운트 설정은 최초 생성 시 한 번만 완료하면 됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `lvextend` 실행 후에도 `df` 크기가 변하지 않음 | 가장 흔한 누락: `-r` 옵션을 빼먹었거나 `xfs_growfs` / `resize2fs`를 실행하지 않음 |
| `Insufficient free space: N extents needed, but only M available` | VG가 가득 참: `vgs`로 `VFree`를 확인한 뒤 새 PV를 추가해 `vgextend` 실행 |
| `File system reduce is required and not supported (xfs)` | XFS는 축소 불가: 백업 후 볼륨을 새로 생성하고 복원 필요 |
| `xfs_growfs: … is not a mounted XFS filesystem` | XFS는 온라인 상태에서만 확장 가능하므로 먼저 마운트 필요 |
| `Continue with xfs file system extend steps: mount, xfs_growfs? [y/n]` | 마운트되지 않은 볼륨에 `lvextend -r` 실행됨. 스크립트에서는 미리 마운트 필요 |
| `mount -a` 실행 시 `mount: … can't find UUID=…` 발생 | `/etc/fstab`의 UUID 오기입. `blkid`로 실제 UUID를 다시 확인 |
| `[W] your fstab has been modified, but systemd still uses the old version` | `/etc/fstab` 편집 후 `sudo systemctl daemon-reload` 미실행 |
| `Rounding size to boundary between physical extents` | 요청한 크기가 익스텐트 크기의 배수가 아니어서 자동 조정됨(단순 정보 메시지) |
| `lvs`를 찾을 수 없음(`command not found`) | `lvm2` 패키지 미설치(`sudo dnf install lvm2`) |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면, 먼저 마운트를 해제한 뒤 생성했던 순서의 역순(LV, VG, PV)으로 삭제합니다.

```bash
sudo umount /srv/archives /srv/journal
# /etc/fstab에 추가했던 항목을 삭제한 뒤 실행:
sudo systemctl daemon-reload
sudo lvremove -y vgatelier/lvarchives vgatelier/lvjournal
sudo vgremove vgatelier
sudo pvremove /dev/vdb1 /dev/vdb2
sudo wipefs -a /dev/vdb
sudo rmdir /srv/archives /srv/journal
```

정리 과정에서 자주 빼먹는 두 가지 작업이 있습니다. `/etc/fstab`에서 해당 줄을 지우는 것(남겨 두면 다음 부팅 시 반드시 오류 발생)과, systemd가 해당 마운트 유닛을 잊도록 `systemctl daemon-reload`를 다시 실행하는 것입니다.
