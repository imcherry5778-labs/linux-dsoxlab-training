# 실습 — XFS 파일 시스템 생성, 레이블 지정 및 마운트

## 핵심 복습

[**XFS 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/xfs/) (영문)

`mkfs.xfs <device>`는 XFS 파일 시스템을 생성하며, `-L <label>` 옵션으로 레이블을 지정합니다(기존 서명을 덮어쓸 때는 `-f` 옵션 사용). `blkid`와 `lsblk -f`는 파일 시스템의 유형, 레이블, UUID를 보여 줍니다. 파일 시스템을 실제로 사용하려면 디렉터리에 **마운트**해야 합니다.

## 개념 및 실습 강의

아래 예제에서는 테스트용 파티션 `/dev/vdb2`에 레이블을 `archives`로 지정했다가 `depot`으로 변경하고 `/mnt/labo-xfs`에 마운트하는 과정을 다룹니다. 실제 챌린지에서는 다른 파티션, 다른 레이블, 다른 마운트 지점을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 절차를 익히는 것입니다. 아래의 모든 출력 결과는 `xfsprogs-6.16.0`과 커널 `6.12.0`이 설치된 AlmaLinux 10에서 직접 수집한 것입니다.

### 파괴적 명령 실행 전에 대상 디스크 확인하기

`mkfs.xfs`는 실행 전 확인을 묻지 않고 바로 디스크에 기록합니다. 글자 하나만 잘못 입력해도 시스템 디스크가 날아갑니다. 따라서 첫 번째 단계는 항상 루트 파일 시스템이 어디에 있는지 확인하고 전체 디스크 구조를 살펴보는 것입니다.

```bash
findmnt -no SOURCE /
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
```

```text
/dev/vda4
NAME    SIZE TYPE FSTYPE  MOUNTPOINTS
sr0      46K rom  iso9660
vda      10G disk
├─vda1    1M part
├─vda2  200M part vfat    /boot/efi
├─vda3    1G part xfs     /boot
└─vda4  8.8G part xfs     /
vdb       2G disk
├─vdb1  200M part
└─vdb2  1.6G part xfs     /mnt/labo-xfs
```

세 가지 사실을 한눈에 읽을 수 있습니다. `/`가 `/dev/vda4`에 있으므로 **`vda`로 시작하는 장치는 절대 건드리면 안 됩니다**. `FSTYPE` 열이 비어 있으면 아직 파일 시스템이 없는 파티션이며, `MOUNTPOINTS` 열은 이미 마운트된 장치를 보여 줍니다.

변수나 명령어 히스토리에서 대상을 불러오지 말고 명령어에 **대상 장치 경로를 끝까지 직접 입력**하는 습관을 들이세요. 잘못된 디스크를 포맷하는 사고를 막는 유일한 안전장치입니다.

### mkfs.xfs로 파일 시스템 생성하기

이 명령은 포맷과 동시에 `-L` 옵션으로 레이블까지 한 번에 지정합니다.

```bash
sudo mkfs.xfs -L archives /dev/vdb2
```

```text
meta-data=/dev/vdb2              isize=512    agcount=4, agsize=65536 blks
         =                       sectsz=512   attr=2, projid32bit=1
         =                       crc=1        finobt=1, sparse=1, rmapbt=1
         =                       reflink=1    bigtime=1 inobtcount=1 nrext64=1
         =                       exchange=0   metadir=0
data     =                       bsize=4096   blocks=262144, imaxpct=25
         =                       sunit=0      swidth=0 blks
naming   =version 2              bsize=4096   ascii-ci=0, ftype=1, parent=0
log      =internal log           bsize=4096   blocks=16384, version=2
         =                       sectsz=512   sunit=0 blks, lazy-count=1
realtime =none                   extsz=4096   blocks=0, rtextents=0
         =                       rgcount=0    rgsize=0 extents
         =                       zoned=0      start=0 reserved=0
Discarding blocks...Done.
```

이 출력 블록은 생성된 파일 시스템의 구조를 요약합니다. XFS가 병렬 쓰기를 수행할 수 있게 해 주는 **4개의 할당 그룹**(`agcount=4`), 메타데이터 무결성을 검증하는 **체크섬**(`crc=1`), 4096바이트 **블록 크기**, 그리고 16384개 블록으로 구성된 **내부 로그**를 확인할 수 있습니다.

실제 포맷을 실행하기 전에 알아 두면 유용한 옵션이 두 가지 있습니다.

- **`-N`** 옵션은 시뮬레이션만 수행하며 실제로는 아무것도 기록하지 않습니다. 구조 정보만 출력하고 디스크는 건드리지 않습니다. 레이블이 `depot`인 마운트 해제 상태의 파티션에서 `mkfs.xfs -N -f -L essai /dev/vdb2`를 실행한 뒤 확인해 보면, `blkid -s LABEL -o value /dev/vdb2`가 여전히 `depot`을 반환합니다.
- **`-d su=<stripe>,sw=<disks>`** 옵션은 쓰기 작업이 스트라이프(stripe) 경계에 정확히 맞물리도록 파일 시스템을 RAID 구성에 정렬합니다.

### mkfs.xfs가 작업을 거부하는 세 가지 경우

실무나 시험 전에 미리 봐 두면 좋은 세 가지 거부 메시지입니다.

**용량이 너무 작은 경우.** `mkfs.xfs`는 300 MB 미만 볼륨 생성을 거부합니다. 200 MiB 파티션에서 실행해 보겠습니다.

```bash
sudo mkfs.xfs -L essai /dev/vdb1
```

```text
Filesystem must be larger than 300MB.
Usage: mkfs.xfs
[...]
```

**기존 서명이 남아 있는 경우.** 이미 파일 시스템이 들어 있는 파티션을 다시 포맷하려면 명시적인 강제 옵션이 필요합니다.

```bash
sudo mkfs.xfs -L archives /dev/vdb2
```

```text
mkfs.xfs: /dev/vdb2 appears to contain an existing filesystem (xfs).
mkfs.xfs: Use the -f option to force overwrite.
```

**파일 시스템이 마운트되어 있는 경우.** 이때는 `-f` 옵션도 통하지 않습니다. `mkfs.xfs`가 절대 해제를 허용하지 않는 유일한 안전장치입니다.

```bash
sudo mkfs.xfs -f -L autre /dev/loop0     # /dev/loop0이 마운트된 상태
```

```text
mkfs.xfs: /dev/loop0 contains a mounted filesystem
Usage: mkfs.xfs
```

이 시도 후에도 파일 시스템의 레이블은 여전히 `beta`로 유지되며 디스크에는 아무것도 기록되지 않습니다. 이 보호 기능이 적용되는 정확한 범위를 기억하세요. **마운트된** 장치만 보호하므로, 마운트 해제된 파티션은 `-f` 옵션만 주면 별도 확인 없이 바로 덮어써집니다.

레이블에도 길이 제한이 있습니다. 명령어 도움말에 명시되어 있듯 최대 12자(`-L label (maximum 12 characters)`)이며, 직접 테스트해 보면 이를 확인할 수 있습니다.

```bash
sudo mkfs.xfs -f -L archives-projet /dev/vdb2
```

```text
Invalid value archives-projet for -L option
```

### 결과 확인하기

세 가지 명령어로 각기 다른 관점에서 상태를 확인할 수 있습니다.

```bash
sudo blkid /dev/vdb2
```

```text
/dev/vdb2: LABEL="archives" UUID="5fa995a5-90a2-4743-870b-7c48e31aeb18" BLOCK_SIZE="512" TYPE="xfs" PARTLABEL="essai-xfs" PARTUUID="4362f33c-8837-4458-862b-0803f020b0ba"
```

`blkid`는 **디스크에 직접 기록된 서명**(유형, 레이블, UUID)을 읽어 들입니다. 파일 시스템 속성인 `LABEL`/`UUID`를 GPT 파티션 테이블 항목인 `PARTLABEL`/`PARTUUID`와 혼동하지 마세요. 서로 다른 계층의 식별자이며, 파일 시스템을 마운트할 때 사용하는 것은 앞의 `LABEL`/`UUID`입니다.

```bash
lsblk -f /dev/vdb
```

```text
NAME   FSTYPE FSVER LABEL    UUID                                 FSAVAIL FSUSE% MOUNTPOINTS
vdb
├─vdb1
└─vdb2 xfs          archives 5fa995a5-90a2-4743-870b-7c48e31aeb18
```

`lsblk -f`는 동일한 정보를 디스크 트리 구조 안에서 보여 주므로, 어떤 파티션이 포맷되었고 어떤 파티션이 비어 있는지 한눈에 파악할 수 있습니다.

마지막으로 XFS 전용 도구인 `xfs_info`는 **마운트된** 볼륨의 구조 정보를 다시 읽어 줍니다. `mkfs.xfs`와 같은 형식의 출력을 원할 때마다 확인할 수 있습니다.

```bash
sudo xfs_info /mnt/labo-xfs | head -2
```

```text
meta-data=/dev/vdb2              isize=512    agcount=7, agsize=65536 blks
         =                       sectsz=512   attr=2, projid32bit=1
```

### 레이블: 설정, 조회, 변경

포맷할 때 `-L` 옵션으로 레이블을 지정할 수 있습니다. 생성 후에는 마운트 해제하지 않고도 `xfs_admin`으로 레이블을 조회하거나 변경할 수 있습니다.

```bash
sudo xfs_admin -l /dev/vdb2          # 조회
sudo xfs_admin -L depot /dev/vdb2    # 변경
```

```text
label = "archives"
label = "depot"
```

> **온라인 상태에서 레이블을 변경한 직후에는 `lsblk -f`가 잠시 이전 값을 표시합니다.** `xfs_admin -L` 직후에 `blkid`는 바뀐 `depot`을 정확히 반환하지만 `lsblk -f`에는 여전히 `archives`가 표시됩니다. `lsblk`는 아직 다시 탐색되지 않은 udev 데이터베이스를 읽기 때문입니다. 실제로 `sudo udevadm info --query=property --name=/dev/vdb2`에서도 `ID_FS_LABEL=archives`가 남아 있고 `/dev/disk/by-label/archives` 링크가 여전히 해당 파티션을 가리킵니다. 이때 `sudo udevadm trigger --settle /dev/vdb2`를 실행하면 udev 정보가 즉시 갱신되어 `lsblk -f`에도 `depot`이 표시됩니다.

### 마운트와 마운트 해제

파일 시스템은 미리 만들어 둔 디렉터리에 **마운트**해야 비로소 사용자가 접근할 수 있습니다.

```bash
sudo mkdir -p /mnt/labo-xfs
sudo mount /dev/vdb2 /mnt/labo-xfs
findmnt /mnt/labo-xfs
```

```text
TARGET        SOURCE    FSTYPE OPTIONS
/mnt/labo-xfs /dev/vdb2 xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

`findmnt`는 `mount`보다 출력이 훨씬 깔끔합니다. `SOURCE` 열로 올바른 장치가 연결되었는지, `FSTYPE`으로 실제 마운트된 유형이 맞는지, `OPTIONS`로 어떤 옵션이 활성화되어 있는지 바로 확인할 수 있습니다.

마운트할 때 장치 이름에 의존하지 않고 레이블이나 UUID로 파일 시스템을 지정할 수도 있습니다.

```bash
sudo mount LABEL=depot /mnt/labo-xfs
sudo mount UUID=c58910f2-1557-466f-9ee7-6e75299d7e3f /mnt/labo-xfs
```

방금 만든 새 XFS 파일 시스템도 사용량이 완전히 0은 아닙니다. 이 1.6 GiB 파티션에서는 `df`가 이미 62 MB를 사용 중으로 표시하며, 대부분 내부 로그와 메타데이터가 차지하는 공간입니다.

```bash
df -h /mnt/labo-xfs
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb2       1.5G   62M  1.5G   5% /mnt/labo-xfs
```

마운트 해제는 디렉터리에서 파일 시스템을 분리합니다. 데이터는 디스크에 그대로 보존되지만, 해당 디렉터리는 다시 루트 파일 시스템에 속한 빈 디렉터리로 돌아갑니다.

```bash
echo bonjour | sudo tee /mnt/labo-xfs/preuve.txt
sudo umount /mnt/labo-xfs
ls -A /mnt/labo-xfs                  # 아무것도 출력되지 않음
sudo mount LABEL=depot /mnt/labo-xfs
cat /mnt/labo-xfs/preuve.txt         # bonjour
```

`umount` 실행 시 `target is busy` 오류가 발생하면 어떤 프로세스가 해당 마운트 지점을 사용 중이라는 뜻입니다. `sudo fuser -vm /mnt/labo-xfs`(또는 `lsof`)로 해당 프로세스를 찾을 수 있습니다.

### 장치 이름과 UUID의 차이

UUID 사용은 괜한 까다로움이 아닙니다. `/dev/vdb2` 같은 장치 이름은 **커널이 디스크를 탐지한 순서대로 부여**하는 반면, UUID는 **파일 시스템의 슈퍼블록에 기록되어** 데이터와 함께 이동합니다.

두 개의 디스크 이미지 파일을 loop 장치에 연결해 재부팅 없이 탐지 순서가 바뀌는 상황을 재현해 보겠습니다. 하나는 레이블이 `alpha`, 다른 하나는 `beta`인 두 XFS 파일 시스템입니다.

```bash
sudo blkid /dev/loop0 /dev/loop1
```

```text
/dev/loop0: LABEL="alpha" UUID="d0299cfa-2791-459c-81db-72d952012490" BLOCK_SIZE="512" TYPE="xfs"
/dev/loop1: LABEL="beta" UUID="4de82a27-4521-422f-b891-6e047e7acd6c" BLOCK_SIZE="512" TYPE="xfs"
```

두 장치를 분리한 뒤 반대 순서로 다시 연결합니다. 실제 서버에서 두 디스크의 슬롯을 맞바꾸거나 컨트롤러를 교체했을 때 일어나는 일과 정확히 같습니다.

```bash
sudo losetup -d /dev/loop0 ; sudo losetup -d /dev/loop1
sudo losetup -f --show /var/tmp/demo-uuid/disque-b.img    # loop0 할당
sudo losetup -f --show /var/tmp/demo-uuid/disque-a.img    # loop1 할당
sudo blkid /dev/loop0 /dev/loop1
```

```text
/dev/loop0: LABEL="beta" UUID="4de82a27-4521-422f-b891-6e047e7acd6c" BLOCK_SIZE="512" TYPE="xfs"
/dev/loop1: LABEL="alpha" UUID="d0299cfa-2791-459c-81db-72d952012490" BLOCK_SIZE="512" TYPE="xfs"
```

이제 `/dev/loop0`은 **완전히 다른 파일 시스템**을 가리킵니다. 반면 UUID는 단 한 글자도 바뀌지 않고 각자의 데이터를 그대로 따라갔으며, 커널이 유지하는 심볼릭 링크에서도 이를 확인할 수 있습니다.

```bash
ls -l /dev/disk/by-uuid/ | grep loop
```

```text
4de82a27-4521-422f-b891-6e047e7acd6c -> ../../loop0
d0299cfa-2791-459c-81db-72d952012490 -> ../../loop1
```

`/etc/fstab`에 `/dev/loop0`으로 적어 두었다면 엉뚱한 볼륨이 마운트되었을 것입니다. 반대로 `UUID=`로 적어 두었다면 정확한 볼륨이 마운트됩니다.

> **UUID는 포맷할 때마다 새로 바뀝니다.** UUID는 파티션이 아니라 파일 시스템에 속하므로 `mkfs.xfs -f`를 실행하면 새 값이 생성됩니다. 같은 파티션을 다시 포맷하기 전후로 확인해 보면 `5fa995a5-90a2-4743-870b-7c48e31aeb18`이 `c58910f2-1557-466f-9ee7-6e75299d7e3f`로 바뀐 것을 볼 수 있습니다. 따라서 작업 순서는 반드시 포맷 먼저, `blkid`로 UUID 조회, **그다음** `fstab` 항목 작성 순이어야 합니다. 반대로 하면 이미 사라진 UUID를 가리키는 잘못된 항목이 남게 됩니다.

### 부팅 장애 위험 없이 마운트를 영구 등록하기

수동으로 실행한 `mount`는 재부팅하면 유지되지 않습니다. 파일 시스템이 자동으로 다시 마운트되게 하려면 `/etc/fstab`에 한 줄을 추가해야 합니다. 파일을 수정하기 전에 반드시 백업부터 만드세요.

```bash
sudo cp -a /etc/fstab /root/fstab.orig
sudo blkid -s UUID -o value /dev/vdb2
```

각 줄은 소스, 마운트 지점, 유형, 옵션, dump, 검사 순서(pass)의 여섯 필드로 구성됩니다.

```text title="/etc/fstab"
UUID=c58910f2-1557-466f-9ee7-6e75299d7e3f  /mnt/labo-xfs  xfs  defaults,nofail  0 0
```

- **소스**: 위에서 확인한 이유 때문에 `UUID=`를 사용합니다. 머신 내에서 고유한 이름이라면 `LABEL=`도 허용됩니다.
- **유형**: `xfs`로 지정합니다.
- **옵션**: `defaults`를 기본으로 하며, 부팅에 필수가 아닌 볼륨에는 장치가 없더라도 부팅이 멈추지 않도록 `nofail`을 추가합니다.
- **검사 순서(Pass)**: XFS는 부팅 시 검사를 수행하지 않으므로 `0`으로 둡니다. 이 머신의 `/etc/fstab`에 원래 들어 있던 XFS 항목 세 줄도 모두 `0`으로 설정되어 있습니다.

**절대 재부팅으로 테스트하지 마세요.** 위험 없이 똑같은 검증을 해 주는 상호 보완적인 명령어가 두 가지 있습니다.

```bash
sudo systemctl daemon-reload   # 실행하지 않으면 findmnt --verify가 실행을 요청함
sudo mount -a
sudo findmnt --verify
```

설정이 올바르면 `mount -a`는 아무 출력 없이 종료 코드 0을 반환하며 검증 결과도 깨끗하게 통과합니다.

```text
Success, no errors or warnings detected
```

이번에는 **UUID에서 단 한 글자만 잘못 적은** 경우를 보겠습니다.

```text title="/etc/fstab (오류 예시)"
UUID=c58910f2-1557-466f-9ee7-6e75299d7e39  /mnt/labo-xfs  ext4  defaults  0 0
```

```bash
sudo findmnt --verify
```

```text
/mnt/labo-xfs
   [E] unreachable on boot required source: UUID=c58910f2-1557-466f-9ee7-6e75299d7e39

0 parse errors, 1 error, 0 warnings
```

```bash
sudo mount -a
```

```text
mount: /mnt/labo-xfs: can't find UUID=c58910f2-1557-466f-9ee7-6e75299d7e39.
```

바로 이 메시지가 부팅 과정에서 머신을 *긴급 모드(emergency mode)*로 빠뜨리는 원인입니다. `findmnt --verify`는 종료 코드 1과 함께 `required source`라는 문구로 이를 냉정하게 짚어 줍니다. `nofail`이 없으므로 이 줄은 **부팅을 차단하는** 치명적 오류입니다.

세 번째 사례는 더 교묘합니다. 장치 자체는 존재하지만 선언이 잘못된 경우, 즉 UUID는 맞는데 XFS 파일 시스템에 유형을 `ext4`로 적은 경우입니다.

```text
/mnt/labo-xfs
   [W] ext4 does not match with on-disk xfs

0 parse errors, 0 errors, 1 warning
```

```bash
sudo mount -a
```

```text
mount: /mnt/labo-xfs: wrong fs type, bad option, bad superblock on /dev/vdb2, missing codepage or helper program, or other error.
       dmesg(1) may have more information after failed mount system call.
```

두 명령어의 역할 분담을 꼭 기억하세요. `findmnt --verify`는 **파일을 정밀하게 다시 읽어** `mount -a`가 일반적인 오류 메시지로 뭉뚱그려 버릴 문제까지 포함해 동작하지 않을 설정을 정확히 짚어 냅니다. 그리고 `mount -a`는 **실제로 마운트를 시도**하여 해당 항목이 정상 작동함을 증명합니다. 작업을 마치기 전에 반드시 두 명령어를 모두 실행하세요.

### 온라인 확장과 축소가 불가능한 이유

온라인 확장은 운영 환경에서 XFS가 가진 가장 큰 강점입니다. 작업은 항상 **컨테이너 먼저, 파일 시스템 나중**이라는 두 단계로 진행합니다. 먼저 하위 컨테이너(`parted`로 파티션 확장 또는 `lvextend`로 논리 볼륨 확장)를 키운 뒤 파일 시스템을 확장합니다. 두 번째 단계를 실행하기 전까지는 파일 시스템 크기가 변하지 않습니다.

```bash
sudo parted /dev/vdb resizepart 2 1801MiB     # 1 GiB -> 1.6 GiB
sudo partprobe /dev/vdb
lsblk /dev/vdb ; df -h /mnt/labo-xfs
```

```text
NAME   MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
vdb    252:16   0    2G  0 disk
├─vdb1 252:17   0  200M  0 part
└─vdb2 252:18   0  1.6G  0 part /mnt/labo-xfs
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb2       960M   51M  910M   6% /mnt/labo-xfs
```

파티션 크기는 분명 1.6 GiB가 되었지만 파일 시스템은 아직 960 MB에 머물러 있습니다. 이 간극을 메우는 명령어가 `xfs_growfs`이며, **마운트 해제 없이** 실행하고 크기를 따로 지정할 필요도 없습니다. XFS가 컨테이너에 확보된 공간을 전부 사용하도록 자동으로 확장합니다.

```bash
sudo xfs_growfs /mnt/labo-xfs
```

```text
[...]
data blocks changed from 262144 to 409600
```

```bash
df -h /mnt/labo-xfs
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/vdb2       1.5G   62M  1.5G   5% /mnt/labo-xfs
```

덧붙여 확장 뒤 `xfs_info`를 확인하면 최초 포맷 시 4개였던 할당 그룹이 `agcount=7`로 늘어나 있습니다. XFS는 기존 할당 그룹의 크기를 늘리는 대신 새 할당 그룹을 추가하는 방식으로 확장하기 때문입니다.

> **마운트된 파티션에서 `parted -s`를 사용할 때 주의하세요.** 스크립트 모드(`-s`)로 실행하면 `Warning: Partition /dev/vdb2 is being used. Are you sure you want to continue?` 경고만 출력하고 **아무 작업도 수행하지 않아** 파티션 테이블이 그대로 남습니다. 크기를 실제로 변경하려면 명시적으로 `Yes`라고 답해야 합니다. 실행 결과를 확인하지 않는 스크립트는 파티션이 확장되었다고 착각하기 쉽습니다.

반대 방향인 축소 도구는 존재하지 않습니다. `xfs_shrink` 같은 명령어는 아예 없습니다.

```bash
ls /usr/sbin/xfs_* | tr '\n' ' '
```

```text
/usr/sbin/xfs_admin /usr/sbin/xfs_bmap /usr/sbin/xfs_copy /usr/sbin/xfs_db /usr/sbin/xfs_estimate /usr/sbin/xfs_freeze /usr/sbin/xfs_fsr /usr/sbin/xfs_growfs /usr/sbin/xfs_info /usr/sbin/xfs_io /usr/sbin/xfs_logprint /usr/sbin/xfs_mdrestore /usr/sbin/xfs_mkfile /usr/sbin/xfs_ncheck /usr/sbin/xfs_property /usr/sbin/xfs_protofile /usr/sbin/xfs_quota /usr/sbin/xfs_repair /usr/sbin/xfs_rtcp /usr/sbin/xfs_spaceman
```

`xfs_growfs`에 현재보다 작은 크기를 지정해 봐도 실패합니다.

```bash
sudo xfs_growfs -D 262144 /mnt/labo-xfs
```

```text
[EXPERIMENTAL] try to shrink unused space 262144, old size is 409600
xfs_growfs: XFS_IOC_FSGROWFSDATA xfsctl failed: Invalid argument
```

`[EXPERIMENTAL]`이라는 문구에서 코드상에 축소 경로가 실험적으로 존재함을 알 수 있지만, 실제로는 실패합니다. **이 기능에 의존하지 마세요.** 실무에서 XFS 크기를 줄이려면 데이터를 백업한 뒤 볼륨을 더 작게 다시 만들고 복원해야 합니다. 따라서 처음 생성할 때 적절한 여유 용량을 계획하거나, 볼륨 확장과 `xfs_growfs`를 명령어 하나로 이어서 실행할 수 있는 `lvextend -r`을 활용하도록 LVM 논리 볼륨(LV) 위에 XFS를 구성하세요.

### 검사 및 복구

XFS는 부팅 시 자동 검사를 수행하지 않습니다(`fstab`의 마지막 열이 `0`인 이유). 전용 복구 도구는 `xfs_repair`이며, 반드시 **마운트 해제된** 파일 시스템에서 실행해야 합니다.

```bash
sudo xfs_repair -n /dev/vdb2      # -n: 진단만 수행하며 디스크에 아무것도 기록하지 않음
```

```text
Phase 1 - find and verify superblock...
Phase 2 - using internal log
        - zero log...
[...]
No modify flag set, skipping phase 5
Phase 6 - check inode connectivity...
[...]
No modify flag set, skipping filesystem flush and exiting.
```

마운트된 파일 시스템에서 실행하면 단호하게 거부합니다.

```text
xfs_repair: /dev/vdb2 contains a mounted and writable filesystem

fatal error -- couldn't initialize XFS library
```

전달하는 인자에도 주의해야 합니다. `xfs_repair`는 마운트 지점이 아니라 **장치 경로**를 인자로 받습니다. `/mnt/labo-xfs`를 넘기면 `xfs_repair: can't determine device size`라는 오류를 내뱉는데, 이 메시지만 봐서는 인자 유형이 틀렸다는 점을 바로 알아차리기 어렵습니다.

`-n` 없이 실행하면 `xfs_repair`가 실제로 오류를 복구합니다. 로그가 심각하게 손상되어 마운트조차 불가능할 때 사용하는 `-L` 옵션은 로그를 강제로 초기화합니다. 이는 **최후의 수단**이며 최근에 기록된 데이터가 유실될 수 있습니다.

### 유용한 마운트 옵션

| 옵션 | 효과 | 주요 용도 |
|---|---|---|
| `noatime` | 파일 접근 시각을 기록하지 않음 | I/O 부하가 높은 볼륨 |
| `nodev,nosuid,noexec` | 마운트 보안 강화 | `/tmp`, 외부 디스크 |
| `nofail` | 볼륨이 없어도 부팅이 중단되지 않음 | 부팅에 필수가 아닌 모든 볼륨 |
| `uquota` / `gquota` / `pquota` | XFS 쿼터 활성화 | 공유 볼륨 |

XFS는 쿼터를 기본 지원합니다. 볼륨을 `uquota` 옵션으로 마운트하면 `xfs_quota` 도구로 제어할 수 있습니다(현황 조회는 `xfs_quota -x -c 'report -h' <mount point>`, 한도 설정은 `-c 'limit bsoft=... bhard=... <user>'` 사용).

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `Filesystem must be larger than 300MB.` | XFS 최소 요구 크기보다 볼륨이 작음 |
| `appears to contain an existing filesystem` | 기존 파일 시스템 서명 존재: 대상 장치를 다시 확인한 뒤 확실하면 `-f` 사용 |
| `contains a mounted filesystem` | 먼저 마운트 해제 필요: `-f` 옵션으로도 이 보호는 해제 불가 |
| `Invalid value ... for -L option` | 레이블 길이가 12자를 초과함 |
| `lsblk -f`에 이전 레이블이 표시됨 | udev 데이터베이스가 갱신되지 않음: `sudo udevadm trigger --settle <dev>` 실행 |
| `mount: can't find UUID=...` | UUID 오기입 또는 `fstab` 작성 이후 파일 시스템이 다시 포맷됨 |
| `wrong fs type, bad option, bad superblock` | `fstab`에 선언된 유형이 실제 파일 시스템 유형과 다름 |
| `umount: target is busy` | 프로세스가 마운트 지점을 점유 중: `fuser -vm <mp>`로 확인 |
| `xfs_repair: contains a mounted ... filesystem` | 복구 전에 먼저 마운트 해제 필요 |
| 볼륨 축소 불가 | XFS는 축소 미지원: 백업 후 재생성 및 복원 필요 |

### 실습 환경 원복

```bash
sudo umount /mnt/labo-xfs
sudo cp -a /root/fstab.orig /etc/fstab     # 백업 파일 복원
sudo systemctl daemon-reload
sudo findmnt --verify                      # 오류와 경고가 모두 사라져야 함
sudo rmdir /mnt/labo-xfs
```

`daemon-reload`는 형식적으로 붙이는 명령어가 아닙니다. 이를 생략하면 systemd가 이전 버전의 `fstab`을 계속 사용하며, `findmnt --verify`가 `[W] your fstab has been modified, but systemd still uses the old version` 경고로 이를 알려 줍니다.
