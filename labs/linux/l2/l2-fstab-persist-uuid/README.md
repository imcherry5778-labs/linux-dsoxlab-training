# 실습 — /etc/fstab에 UUID로 파일 시스템 영구 마운트

## 핵심 복습

[**영구 마운트 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/mount-persistence/) (영문)

`blkid`와 `lsblk -f`는 파일 시스템의 UUID를 보여 줍니다. `/etc/fstab`에 한 줄(`<what> <where> <fstype> <options> <dump> <pass>`)을 등록하면 부팅 시 자동으로 마운트됩니다. `/dev/vdb` 같은 장치 이름은 재부팅할 때마다 바뀔 수 있으므로 디스크는 반드시 `UUID=`로 지정하세요. 재부팅하지 않고 등록한 항목을 검증하려면 **두 가지** 명령어가 필요합니다. `fstab`에 선언된 항목을 실제로 마운트하는 `mount -a`와, 파일을 다시 읽어 `mount -a`가 조용히 넘어가 버리는 문제까지 잡아내는 `findmnt --verify`입니다.

## 개념 및 실습 강의

아래 예제들은 XFS 파티션에 연결된 시연용 마운트 지점 `/mnt/depot`에서 진행합니다. 실제 챌린지에서는 다른 디렉터리, 다른 파일 시스템, 다른 디스크를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 방법을 익혀 다른 환경에 적용하는 것입니다.

여기에 실린 모든 출력 결과는 빈 추가 디스크가 연결된 AlmaLinux 10 환경에서 직접 실행해 수집한 것입니다. UUID는 머신마다 다르므로 강의에 나온 값을 그대로 복사하지 말고 항상 본인 머신의 값을 직접 확인하세요.

### 시연 환경 구성

추가 디스크에 1 GiB 크기의 파티션을 만든 뒤, 레이블 `depot`을 붙여 XFS로 포맷합니다.

```bash
sudo parted -s /dev/vdb mklabel gpt mkpart depot xfs 1MiB 1025MiB
sudo partprobe /dev/vdb
sudo mkfs.xfs -L depot /dev/vdb1
```

```text
NAME   MAJ:MIN RM SIZE RO TYPE MOUNTPOINTS
vdb    252:16   0   2G  0 disk
└─vdb1 252:17   0   1G  0 part
```

이 단계는 시연 환경을 준비하기 위한 과정일 뿐입니다. 진짜 핵심은 지금부터입니다. 이 파티션을 어떻게 안정적이고 영구적으로 지정할 수 있을까요?

### 파일 시스템의 고정 식별자 확인하기

`blkid`는 파일 시스템 내부에 기록된 서명을 조회합니다.

```bash
sudo blkid /dev/vdb1
```

```text
/dev/vdb1: LABEL="depot" UUID="75605d28-9cd5-4ed4-aac4-a74fbbad926f" BLOCK_SIZE="512" TYPE="xfs" PARTLABEL="depot" PARTUUID="dcb8647b-a77a-4fb8-92bf-004409becd49"
```

네 개의 식별자가 한꺼번에 출력되지만, 각각 가리키는 대상이 다릅니다.

| 필드 | 식별 대상 | 생성 도구 |
|---|---|---|
| `UUID` | **파일 시스템** | `mkfs` |
| `LABEL` | 사용자가 지정한 이름 기준의 파일 시스템 | `mkfs -L` |
| `PARTUUID` | 파티션 테이블 내의 **파티션** | `parted` |
| `PARTLABEL` | 사용자가 지정한 이름 기준의 파티션 | `parted` |

이 실습에서 사용하는 것은 `UUID`입니다. 다른 정보 없이 UUID 값만 깔끔하게 뽑아내려면 다음과 같이 실행합니다.

```bash
sudo blkid -s UUID -o value /dev/vdb1
```

```text
75605d28-9cd5-4ed4-aac4-a74fbbad926f
```

`lsblk -f`는 같은 정보를 트리 구조로 보여 주며, 현재 마운트 지점까지 함께 표시합니다.

```bash
lsblk -f /dev/vdb
```

```text
NAME   FSTYPE FSVER LABEL UUID                                 FSAVAIL FSUSE% MOUNTPOINTS
vdb
└─vdb1 xfs          depot 75605d28-9cd5-4ed4-aac4-a74fbbad926f
```

`MOUNTPOINTS` 열이 비어 있습니다. 파일 시스템은 존재하지만 아직 어디에도 마운트되지 않았다는 뜻입니다. 포맷만 마친 디스크는 아직 사용할 수 없습니다.

### 수동으로 마운트 및 마운트 해제하기

마운트 지점으로 사용할 디렉터리는 마운트 전에 미리 존재해야 합니다.

```bash
sudo mkdir -p /mnt/depot
sudo mount /dev/vdb1 /mnt/depot
findmnt /mnt/depot
```

```text
TARGET     SOURCE    FSTYPE OPTIONS
/mnt/depot /dev/vdb1 xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

`findmnt`는 인자 없이 `mount`를 실행할 때보다 훨씬 읽기 쉽고 원하는 대상만 보여 줍니다. `SOURCE`로 장치를, `FSTYPE`으로 파일 시스템 유형을, `OPTIONS`로 실제 적용된 마운트 옵션을 확인할 수 있습니다.

`mount` 명령어에 UUID를 바로 넘길 수도 있으므로 장치 이름을 굳이 짐작하지 않아도 됩니다.

```bash
sudo mount UUID=75605d28-9cd5-4ed4-aac4-a74fbbad926f /mnt/depot
```

하지만 이렇게 수동으로 수행한 마운트는 **임시** 상태입니다. `/etc/fstab`에 등록하지 않으면 다음 부팅 시 사라집니다.

마운트 해제 명령어는 첫 번째 `n`을 뺀 `umount`입니다. 어떤 프로세스가 해당 디렉터리에서 작업 중이면 마운트 해제에 실패합니다.

```bash
sudo umount /mnt/depot
```

```text
umount: /mnt/depot: target is busy.
```

원인 프로세스를 찾는 도구는 두 가지입니다. `fuser -vm`은 관련 프로세스를 나열하지만, `kernel` 항목이 헤더 줄로 넘어가 열 정렬이 헷갈리게 표시됩니다.

```bash
sudo fuser -vm /mnt/depot
```

```text
kernel                     USER        PID ACCESS COMMAND
/mnt/depot:          root      mount /mnt/depot
                     16607 root      ..c.. sleep
```

`lsof`도 같은 정보를 보여 주며, PID가 명확하게 구분되어 혼동할 여지가 없습니다.

```bash
sudo lsof /mnt/depot
```

```text
COMMAND   PID USER   FD   TYPE DEVICE SIZE/OFF NODE NAME
sleep   16607 root  cwd    DIR 252,17        6  128 /mnt/depot
```

여기서 `FD` 열의 값이 `cwd`입니다. 프로세스가 파일을 열어 둔 것이 아니라 단순히 **현재 작업 디렉터리**가 마운트 지점 안에 있다는 뜻입니다. 이것만으로도 마운트 해제가 차단됩니다. 해당 디렉터리에서 빠져나오거나 프로세스를 종료한 뒤 다시 시도하세요. 마운트 해제가 완료되면 `findmnt`는 아무것도 출력하지 않고 종료 코드 `1`을 반환하므로 스크립트에서 조건 검사로 활용하기에도 좋습니다.

### /etc/fstab에 마운트를 영구 등록하기

`/etc/fstab`(*file systems table*)은 시스템이 부팅할 때 자동으로 마운트할 대상 목록을 담고 있습니다. 각 항목은 공백으로 구분된 여섯 개의 필드로 이루어진 한 줄입니다.

```text title="/etc/fstab"
UUID=75605d28-9cd5-4ed4-aac4-a74fbbad926f  /mnt/depot  xfs  defaults,nofail  0 0
```

| 필드 | 예시 값 | 역할 |
|---|---|---|
| what | `UUID=75605d28-...` | 고정 식별자로 지정한 마운트 대상 파일 시스템 |
| where | `/mnt/depot` | 미리 생성되어 있어야 하는 마운트 지점 |
| type | `xfs` | 디스크의 실제 파일 시스템과 일치해야 하는 유형 |
| options | `defaults,nofail` | 쉼표로 구분된 마운트 옵션 |
| dump | `0` | 구식 백업 도구 플래그(비활성화) |
| pass | `0` | 부팅 시 `fsck` 검사 순서 |

검사 순서(pass) 필드에서 `1`은 루트 파일 시스템 전용이고, `2`는 부팅 시 `fsck`를 지원하는 기타 파일 시스템에 사용하며, `0`은 검사를 비활성화합니다. XFS는 부팅 시 `fsck`가 아니라 마운트 시점에 자체적으로 일관성을 점검하므로 여기서는 `0`으로 설정합니다.

`nofail` 옵션은 중요한 안전장치입니다. 부팅할 때 해당 디스크가 없더라도 시스템이 복구 모드(rescue mode)로 멈추지 않고 계속 부팅되도록 해 줍니다. 시스템 디스크가 아닌 모든 데이터 볼륨에 추가하는 것을 권장합니다.

> **편집하기 전에 반드시 백업하세요.** `/etc/fstab`에 잘못된 줄이 하나만 있어도 머신이 정상 부팅되지 않을 수 있습니다. 첫 수정 전에 `sudo cp -a /etc/fstab /etc/fstab.bak`을 실행하는 습관을 들이세요. 문제가 생겨도 복구 셸에서 원래 상태로 쉽게 되돌릴 수 있습니다.

### 재부팅 없이 검증하기: 필수 습관

작성한 항목이 맞는지 확인하려고 곧바로 재부팅하는 것은 최악의 검증 방법입니다. 설정이 잘못되었다면 서버에 접속할 수 없게 된 순간에야 그 사실을 알게 되기 때문입니다. 시스템이 실행 중인 상태에서 바로 검증할 수 있는 두 가지 명령어가 있습니다.

**`mount -a`** 명령어는 `fstab`에 선언된 모든 항목을 마운트하며, 문제가 없으면 아무것도 출력하지 않습니다.

```bash
sudo mount -a
findmnt /mnt/depot
```

```text
TARGET     SOURCE    FSTYPE OPTIONS
/mnt/depot /dev/vdb1 xfs    rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

**`findmnt --verify`** 명령어는 실제로 마운트하지 않고 `/etc/fstab`을 다시 읽어 부팅 시 문제를 일으킬 요소를 사전에 보고합니다.

```bash
sudo findmnt --verify
```

```text
Success, no errors or warnings detected
```

파일을 편집한 직후에 이 명령을 실행하면, 열에 아홉은 잊어버리는 필수 단계를 먼저 일깨워 줍니다.

```text
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload

0 parse errors, 0 errors, 1 warning
```

systemd는 부팅 시점에 `fstab` 항목마다 `.mount` 유닛을 하나씩 생성합니다. 따라서 구성을 다시 불러오지 않으면 systemd는 여전히 수정 전 버전의 파일을 기준으로 동작합니다. AlmaLinux의 `/etc/fstab` 상단 주석에도 이 내용이 이미 적혀 있습니다.

```text
# After editing this file, run 'systemctl daemon-reload' to update systemd
# units generated from this file.
```

그러므로 `fstab`을 수정한 뒤에는 항상 다음 세 명령어를 순서대로 실행하세요.

```bash
sudo systemctl daemon-reload
sudo findmnt --verify
sudo mount -a
```

항목이 마운트되고 나면 systemd가 이를 독립적인 유닛으로 관리하는 모습을 확인할 수 있습니다.

```bash
systemctl list-units --type=mount | grep depot
```

```text
  mnt-depot.mount               loaded active mounted /mnt/depot
```

마지막으로 `findmnt --fstab`을 사용하면 파일에 **선언된** 내용을 조회해 **실제로** 마운트된 상태와 대조할 수 있습니다.

```bash
findmnt --fstab /mnt/depot
```

```text
TARGET     SOURCE                                    FSTYPE OPTIONS
/mnt/depot UUID=75605d28-9cd5-4ed4-aac4-a74fbbad926f xfs    defaults,nofail
```

### `mount -a`가 놓치는 오류들

두 검증 명령어는 점검하는 범위가 서로 다르므로 반드시 둘 다 실행해야 합니다. 설정에 오류가 있는데도 `mount -a`가 아무 문제 없다고 응답하는 세 가지 사례를 살펴보겠습니다.

**첫 번째 사례: 선언한 유형이 실제 디스크와 다른 경우.** 파티션은 XFS인데 `fstab`에는 `vfat`이라고 잘못 적었더라도, 해당 경로가 이미 마운트된 상태라면 `mount -a`는 활성 마운트 지점을 건드리지 않고 조용히 넘어갑니다.

```bash
sudo mount -a           # 종료 코드 0, 출력 없음
sudo findmnt --verify
```

```text
/mnt/depot
   [W] vfat does not match with on-disk xfs

0 parse errors, 0 errors, 1 warning
```

`findmnt --verify`는 선언된 유형과 디스크에 실제로 기록된 서명을 직접 대조합니다. 재부팅 시 깨끗한 상태에서 부팅하면 마운트는 반드시 실패합니다.

```bash
sudo umount /mnt/depot
sudo mount -a
```

```text
mount: /mnt/depot: wrong fs type, bad option, bad superblock on /dev/vdb1, missing codepage or helper program, or other error.
       dmesg(1) may have more information after failed mount system call.
```

**두 번째 사례: `nofail`이 붙은 존재하지 않는 UUID.** 어느 디스크에도 없는 식별자를 적어 두었는데 `nofail` 옵션이 함께 있다면, `nofail`이 본래 역할대로 오류를 차단하지 않고 넘어가 버려 `mount -a` 역시 침묵합니다.

```bash
sudo mount -a           # 종료 코드 0, 출력 없음
findmnt /mnt/depot      # 종료 코드 1, 아무것도 마운트되지 않음
sudo findmnt --verify
```

```text
/mnt/depot
   [E] unreachable on boot required source: UUID=00000000-0000-0000-0000-000000000000

0 parse errors, 1 error, 0 warnings
```

가장 까다로운 함정입니다. 서비스는 정상 시작되지만 데이터 디렉터리는 텅 비어 있게 됩니다. 반면 `nofail`이 없다면 같은 줄도 즉시 오류를 드러냅니다.

```bash
sudo mount -a
```

```text
mount: /mnt/depot: can't find UUID=00000000-0000-0000-0000-000000000000.
```

**세 번째 사례: 필드가 빠진 불완전한 줄.** UUID와 마운트 지점만 적고 유형과 옵션을 빠뜨린 경우입니다. 두 도구 모두 오류로 거부하지만 여기서 주목할 단어는 `ignored`입니다. 해당 줄이 통째로 무시되므로 마운트는 절대 실행되지 않습니다.

```text
findmnt: /etc/fstab: parse error at line 15 -- ignored

1 parse error, 0 errors, 0 warnings
```

`findmnt --verify`의 요약 줄을 읽는 법을 익혀 두세요. `parse errors`는 구문 오류, `errors`는 마운트를 실패시키는 치명적 문제, `warnings`는 한 번 더 확인해 볼 만한 경고입니다. 반드시 통과해야 할 기준은 `0 parse errors, 0 errors`입니다. 두 항목 중 하나라도 0이 아닌 상태에서 재부팅하는 것은 도박과 같습니다.

반면 남아 있는 `warning`이 항상 본인이 작성한 줄 때문인 것은 아닙니다. 다른 실습에서 스왑 파일이 남아 있는 머신이라면 본인이 추가한 항목과 무관하게 다음과 같은 경고가 이미 출력될 수 있습니다.

```text
none
   [W] non-bind mount source /swapfile is a directory or regular file

0 parse errors, 0 errors, 1 warning
```

따라서 마지막 합계 숫자만 보지 말고 세부 내용을 직접 읽으세요. 중요한 것은 그 경고가 **본인이 설정한** 마운트 지점에 관한 것인지 여부입니다.

### `/dev/vdX` 대신 UUID를 써야 하는 이유

장치 이름은 "바뀔 수 있다"고들 흔히 말합니다. 디스크처럼 연결한 이미지 파일 두 개를 이용해 재부팅 없이 그 현상을 직접 재현해 보겠습니다. 어느 디스크가 마운트되었는지 구분할 수 있도록 각 이미지에 표시를 해 둡니다.

```bash
sudo truncate -s 400M /var/tmp/disk-a.img /var/tmp/disk-b.img
sudo mkfs.xfs -L ALPHA /var/tmp/disk-a.img
sudo mkfs.xfs -L BETA  /var/tmp/disk-b.img
sudo losetup -f --show /var/tmp/disk-a.img      # -> /dev/loop0
sudo losetup -f --show /var/tmp/disk-b.img      # -> /dev/loop1
sudo blkid /dev/loop0 /dev/loop1
```

```text
/dev/loop0: LABEL="ALPHA" UUID="a68aa8af-90a1-439c-8fe2-4d9eb0b0f312" BLOCK_SIZE="512" TYPE="xfs"
/dev/loop1: LABEL="BETA" UUID="00446362-527b-478c-9edd-06950d7a51bb" BLOCK_SIZE="512" TYPE="xfs"
```

이 순서에서는 `/dev/loop0`이 ALPHA입니다. 이제 둘 다 분리했다가 반대 순서로 다시 연결합니다. 커널이 부팅 시 디스크를 다른 순서로 탐지할 때 벌어지는 상황과 정확히 동일합니다.

```bash
sudo losetup -d /dev/loop0 /dev/loop1
sudo losetup -f --show /var/tmp/disk-b.img      # -> /dev/loop0
sudo losetup -f --show /var/tmp/disk-a.img      # -> /dev/loop1
sudo blkid /dev/loop0 /dev/loop1
```

```text
/dev/loop0: LABEL="BETA" UUID="00446362-527b-478c-9edd-06950d7a51bb" BLOCK_SIZE="512" TYPE="xfs"
/dev/loop1: LABEL="ALPHA" UUID="a68aa8af-90a1-439c-8fe2-4d9eb0b0f312" BLOCK_SIZE="512" TYPE="xfs"
```

**이제 `/dev/loop0`은 다른 파일 시스템을 가리킵니다.** 반면 UUID는 단 한 글자도 변하지 않았습니다. 탐지 순서가 아니라 실제 데이터 내용에 묶여 있기 때문입니다. 커널 또한 UUID를 추적하는 별칭 디렉터리를 자동으로 유지합니다.

```bash
ls -l /dev/disk/by-uuid/
```

```text
lrwxrwxrwx. 1 root root 11 Jul 22 14:43 00446362-527b-478c-9edd-06950d7a51bb -> ../../loop0
lrwxrwxrwx. 1 root root 11 Jul 22 14:43 a68aa8af-90a1-439c-8fe2-4d9eb0b0f312 -> ../../loop1
```

심볼릭 링크들이 새 장치 이름을 가리키도록 자동으로 갱신되었습니다. 따라서 UUID로 작성한 `/etc/fstab` 항목은 변함없이 제 파일 시스템을 찾아가지만, 장치 이름으로 작성한 항목은 아무 오류도 내지 않고 조용히 엉뚱한 디스크를 마운트해 버립니다. 순서 교체 전후로 같은 경로에 마운트한 결과를 비교하면 차이가 확연합니다.

| 명령어 | 교체 전 | 교체 후 |
|---|---|---|
| `sudo mount /dev/loop0 /mnt/test` | `data from disk ALPHA` | `data from disk BETA` |
| `sudo mount UUID=a68aa8af-... /mnt/test` | `data from disk ALPHA` | `data from disk ALPHA` |

장치 이름 기반 마운트는 경고 한 줄 없이 내용물이 바뀌어 버렸습니다. 운영 서버라면 백업 데이터가 서비스 데이터 디스크에 덮어써지거나 그 반대의 대형 사고로 이어집니다.

### 포맷할 때마다 바뀌는 UUID

UUID는 시간이 지나도 안정적으로 유지되지만 **`mkfs`가 생성하는 값**입니다. 따라서 파티션을 다시 포맷하면 새 UUID가 발급됩니다.

```bash
sudo blkid -s UUID -o value /dev/loop1
sudo mkfs.xfs -f -L ALPHA /dev/loop1
sudo blkid -s UUID -o value /dev/loop1
```

```text
a68aa8af-90a1-439c-8fe2-4d9eb0b0f312
02aaf5ac-e778-4d2d-a99f-27942d85c63d
```

`ALPHA` 레이블은 `mkfs`에 다시 지정했기 때문에 그대로 유지되었지만, UUID 식별자는 완전히 새로 바뀌었습니다. 이전 UUID로 적어 둔 `/etc/fstab` 항목은 이제 아무것도 가리키지 못합니다.

```bash
sudo mount UUID=a68aa8af-90a1-439c-8fe2-4d9eb0b0f312 /mnt/test
```

```text
mount: /mnt/test: can't find UUID=a68aa8af-90a1-439c-8fe2-4d9eb0b0f312.
```

따라서 타협할 수 없는 작업 순서가 정해집니다. **먼저 포맷하고, 그다음 UUID를 조회하며, 마지막으로 `fstab` 항목을 작성하세요.** 포맷 전에 메모해 둔 UUID는 이미 만료된 값입니다.

### 등록한 항목이 올바른 디스크를 가리키는지 확인하기

최종 점검은 두 명령어로 끝납니다. `fstab`에 선언된 UUID와 현재 실제로 마운트된 파일 시스템의 UUID를 비교해 두 값이 정확히 일치해야 합니다.

```bash
grep depot /etc/fstab
sudo blkid -s UUID -o value $(findmnt -no SOURCE /mnt/depot)
```

```text
UUID=75605d28-9cd5-4ed4-aac4-a74fbbad926f  /mnt/depot  xfs  defaults,nofail  0 0
75605d28-9cd5-4ed4-aac4-a74fbbad926f
```

`findmnt -no SOURCE`가 현재 실제로 마운트된 장치를 반환하고 `blkid`가 그 장치의 UUID를 추출합니다. 이 값이 `fstab`의 값과 다르다면 지금 마운트된 것은 다른 장치이며, 다음 부팅 시 의도한 대로 다시 마운트되지 않습니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 조치 방법 |
|---|---|---|
| `umount: target is busy` | 프로세스의 현재 작업 디렉터리나 열린 파일이 마운트 지점 안에 있음 | `sudo lsof <point>` 또는 `sudo fuser -vm <point>`로 확인 후 디렉터리 이동 또는 프로세스 종료 |
| `mount: ... wrong fs type, bad option, bad superblock` | 선언한 유형이 디스크의 실제 파일 시스템과 일치하지 않음 | `blkid`에서 `TYPE=`을 다시 확인하고 세 번째 필드 수정 |
| `mount: ... can't find UUID=...` | UUID 오기입 또는 항목 작성 이후 디스크를 다시 포맷함 | `sudo blkid -s UUID -o value <device>`로 UUID 재확인 |
| `mount: ... mount point does not exist` | 마운트 대상 디렉터리가 생성되지 않음 | `sudo mkdir -p <point>` 실행 |
| `parse error at line N -- ignored` | 필드가 누락된 불완전한 줄 | 공백으로 구분된 여섯 개 필드 모두 작성 |
| `[W] ... does not match with on-disk ...` | 선언한 유형이 잘못되었지만 이미 마운트된 상태라 `mount -a`가 경고 없이 통과함 | 다음 부팅 전에 파일 시스템 유형 수정 |
| `mount -a`가 아무 말도 안 하는데 실제로 마운트되지 않음 | 원본 장치를 찾을 수 없는 항목에 `nofail`이 붙어 있음 | `sudo findmnt --verify` 실행(`[E] unreachable` 확인) |
| `findmnt --verify`가 systemd가 구버전을 사용 중이라고 경고함 | `fstab` 수정 후 리로드 미실행 | `sudo systemctl daemon-reload` 실행 |
| 재부팅하면 마운트가 사라짐 | `/etc/fstab`에 항목이 없음 | 항목 추가 후 `daemon-reload`, `findmnt --verify`, `mount -a` 실행 |

### 실습 환경 원복

```bash
sudo umount /mnt/depot
sudo cp -a /etc/fstab.bak /etc/fstab     # 또는 추가한 줄을 직접 삭제
sudo systemctl daemon-reload
sudo findmnt --verify
sudo rmdir /mnt/depot
```

마지막으로 `sudo findmnt --verify`가 `0 parse errors, 0 errors`를 보고해야 비로소 잘못된 항목이 남지 않았음을 확실히 증명할 수 있습니다.
