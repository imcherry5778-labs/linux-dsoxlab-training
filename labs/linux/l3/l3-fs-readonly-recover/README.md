# 실습 — 읽기 전용 파일 시스템 복구

## 핵심 복습

[**읽기 전용 파일 시스템 복구 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/troubleshoot/read-only-filesystem/) (영문)

`findmnt <mnt>`는 마운트에 현재 적용된 옵션(`ro`인지 `rw`인지)을 보여 줍니다. `mount -o remount,rw <mnt>`를 사용하면 마운트 해제하지 않고도 읽기-쓰기 모드로 전환할 수 있습니다. `/etc/fstab`에 잘못된 옵션이 들어가면 `mount -a`가 실패하고 실제 부팅 시에는 응급 모드(emergency mode)로 빠지므로, `fstab`을 편집한 뒤에는 반드시 `mount -a`로 검증하세요.

## 개념 및 실습 강의

아래 예제에서는 임시 연습용 디스크인 `/dev/vdb`를 두 파티션으로 나누어 실습합니다. ext4로 포맷한 `/dev/vdb1`은 `/mnt/depot`에, xfs로 포맷한 `/dev/vdb2`는 `/mnt/archive`에 마운트되어 있습니다. 실제 챌린지에서는 다른 경로의 마운트와 다른 유형의 장애가 주어집니다. 목표는 문제 해결 방법론을 익히는 것입니다.

> **절대로 `/`에서 이 작업들을 재현하지 마세요.** 연습용 파일 시스템은 망가뜨리고 복구해도 아무런 문제가 없지만, 루트 파일 시스템은 다릅니다. 파괴적인 명령어를 실행하기 전에는 매번 `lsblk`로 대상 장치를 먼저 확인하세요.

### 상태 확인: 오류 메시지, 마운트 옵션, 커널 로그

원인을 파악할 수 있는 단서는 세 곳에 있으며, 각 단서가 말해 주는 내용이 다릅니다. 먼저 애플리케이션이 받는 오류 메시지부터 확인하세요.

```bash
sudo touch /mnt/depot/essai
```

```text
touch: cannot touch '/mnt/depot/essai': Read-only file system
```

다음으로 해당 마운트에 실제로 적용되어 있는 옵션을 확인합니다.

```bash
findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS /mnt/depot
```

```text
TARGET     SOURCE    FSTYPE OPTIONS
/mnt/depot /dev/vdb1 ext4   ro,relatime,seclabel
```

머신 전체를 한 번에 훑어보려면 `findmnt -O ro -o TARGET,SOURCE,FSTYPE` 명령어로 `ro` 옵션이 붙은 마운트 목록을 조회합니다(`/run/credentials`의 `tmpfs` 마운트는 항상 표시되는데, 이는 의도된 읽기 전용 마운트입니다).

> **주의: `mount` 출력에 `grep`을 사용할 때 함정이 있습니다.** 흔히 인용되는 `mount | grep ' ro,'` 패턴은 아무것도 찾지 못합니다. `mount`는 옵션을 괄호 안에 출력하므로 실제 줄이 `/dev/vdb1 on /mnt/depot type ext4 (ro,relatime,seclabel)` 형태이기 때문입니다. 따라서 `mount | grep '(ro,'`를 사용하거나, 더 나은 방법으로 텍스트 대신 마운트 테이블을 직접 조회하는 `findmnt -O ro`를 사용하세요.

마지막으로 **왜** 그렇게 되었는지를 알려 주는 유일한 출처인 커널 로그를 확인합니다.

```bash
sudo dmesg | grep -iE 'EXT4-fs|XFS|read-only'
```

```text
[ 2604.689943] EXT4-fs (vdb1): mounted filesystem 5a73ff73-[...] r/w with ordered data mode.
[ 2619.711686] EXT4-fs (vdb1): re-mounted 5a73ff73-[...] ro.
```

마지막 줄을 유심히 읽어 보세요. `re-mounted ... ro.`는 오류가 아니라 관리자의 조작 흔적입니다. 커널이 읽기 전용으로 다시 마운트하라는 요청을 받았다고 알려 주는 것입니다. 이 문구를 기억해 두세요. 바로 다음에 나오는 메시지와 뚜렷하게 대비됩니다.

### 의도된 제한인가, 장애로 인한 보호인가: 복구 방법이 다른 두 가지 상황

오류 메시지가 원인을 가리키며, 이것이 진단의 핵심입니다.

| 출력된 메시지 | 오류 코드 | 의미 |
|---|---|---|
| `Read-only file system` | `EROFS` | **의도적으로** 읽기 전용으로 마운트된 상태 |
| `Input/output error` | `EIO` | **장치에 장애가 발생해** 파일 시스템이 스스로를 보호한 상태 |

실제 디스크를 망가뜨리지 않고 두 번째 상황을 재현하려면 파일 시스템과 파티션 사이에 device-mapper 계층을 끼워 넣은 뒤, 모든 I/O를 실패시키는 `error` 타깃으로 테이블을 교체합니다.

```bash
sudo dmsetup suspend --nolockfs --noflush depot_fragile
echo "0 2097152 error" | sudo dmsetup reload depot_fragile
sudo dmsetup resume depot_fragile
sudo touch /mnt/depot/apres-panne
```

```text
touch: cannot touch '/mnt/depot/apres-panne': Input/output error
```

몇 초 뒤 커널 로그를 보면 다음과 같습니다.

```text
Buffer I/O error on dev dm-0, logical block 0, lost sync page write
EXT4-fs (dm-0): I/O error while writing superblock
Aborting journal on device dm-0-8.
EXT4-fs error (device dm-0) in __ext4_new_inode:1093: IO failure
EXT4-fs (dm-0): Remounting filesystem read-only
```

단 다섯 줄에 진단 전체가 담겨 있습니다. 쓰기 오류, 슈퍼블록 갱신 불가, 저널 중단, 그리고 커널의 판단에 따른 읽기 전용 재마운트입니다. 앞 절에서 본 `re-mounted ... ro.`와는 전혀 다릅니다.

그 직후에 다시 쓰기를 시도하면 `Input/output error` 대신 `Read-only file system`이 반환됩니다. 전환이 완료되고 나면 파일 시스템이 디스크 오류를 일으키는 대신 요청을 깔끔하게 거부하기 때문입니다.

### ext4: `errors=remount-ro` 보호 기능이 항상 켜져 있는 것은 아닙니다

ext4가 불일치 상황을 만났을 때 어떻게 행동할지(계속 진행, 읽기 전용으로 다시 마운트, 또는 커널 패닉)를 결정하는 설정이 `errors=` 옵션입니다. 이 옵션의 기본값은 **슈퍼블록 안에** 기록되어 있습니다.

```bash
sudo tune2fs -l /dev/vdb1 | grep -iE 'errors behavior|filesystem state'
```

```text
Filesystem state:         clean
Errors behavior:          Continue
```

**방금 `mkfs.ext4`로 생성한 파일 시스템의 기본값은 `Continue`입니다.** 흔히 알려진 것과 달리 AlmaLinux 10에서는 이 보호 기능이 기본으로 켜져 있지 않습니다. 슈퍼블록에 한 번 설정해 두면 영구적으로 적용됩니다.

```bash
sudo tune2fs -e remount-ro /dev/vdb1
sudo tune2fs -l /dev/vdb1 | grep -i 'errors behavior'
```

```text
Setting error behavior to 2
Errors behavior:          Remount read-only
```

마운트 시점이나 `/etc/fstab`에 직접 옵션(`errors=remount-ro`)으로 지정할 수도 있습니다. 알아 두면 유용한 세부 사항이 있습니다. `findmnt`는 마운트 옵션이 슈퍼블록 설정과 **다를 때만** 해당 옵션을 표시합니다. 슈퍼블록은 `remount-ro`인데 `errors=continue`로 마운트하면 `rw,relatime,seclabel,errors=continue`가 출력되지만, 둘이 같으면 아무것도 표시되지 않습니다.

### xfs는 ext4와 다르게 동작합니다

RHEL과 그 파생 배포판에서는 루트 파일 시스템이 기본적으로 xfs입니다. 그런데 **앞에서 설명한 내용 중 어느 것도 xfs에는 적용되지 않습니다**. 우선 그 옵션 자체가 존재하지 않습니다.

```bash
sudo mount -o remount,errors=remount-ro /mnt/archive
```

```text
mount: /mnt/archive: fsconfig system call failed: xfs: Unknown parameter 'errors'.
```

도구도 다릅니다. `tune2fs`는 ext 전용 도구이므로 해당 장치를 거부합니다(`Bad magic number in super-block`). 또한 xfs에 `fsck`를 실행해도 아무것도 검사하지 않습니다.

```bash
sudo fsck -n /dev/vda4        # xfs로 포맷된 루트 파일 시스템
```

```text
fsck from util-linux 2.40.2
If you wish to check the consistency of an XFS filesystem or
repair a damaged filesystem, see xfs_repair(8).
```

마지막으로 장애가 드러나는 방식도 다릅니다. xfs 마운트 아래에 똑같은 `error` 타깃을 적용하면 다음과 같은 로그가 남습니다.

```text
XFS (dm-1): log I/O error -5
XFS (dm-1): Filesystem has been shut down due to log error (0x2).
XFS (dm-1): Please unmount the filesystem and rectify the problem(s).
```

xfs는 읽기 전용으로 다시 마운트하는 대신 **동작을 완전히 중단(shut down)합니다**. 게다가 `findmnt -no OPTIONS /mnt/archive`는 아무 단서도 주지 않고 `rw,relatime,seclabel,attr2,...`를 그대로 보여 주는데, 실제 읽기와 쓰기는 모두 `Input/output error`를 반환합니다. ext4에서는 커널이 최소한 옵션에 `emergency_ro` 표식이라도 남겨 주지만, xfs에서는 마운트 테이블에 아무 표시도 나타나지 않습니다.

### 복구 절차: 마운트 해제, 검사, 다시 마운트

마운트된 상태의 파일 시스템은 **절대** 복구하지 않습니다. 단순한 권장 사항이 아니라 도구 자체가 실행을 거부합니다.

```bash
sudo e2fsck -f /dev/vdb1      # 마운트된 파티션
```

```text
e2fsck 1.47.1 (20-May-2024)
/dev/vdb1 is mounted.
e2fsck: Cannot continue, aborting.
```

```bash
sudo xfs_repair -n /dev/vdb2  # 마운트된 파티션
```

```text
xfs_repair: /dev/vdb2 contains a mounted and writable filesystem
fatal error -- couldn't initialize XFS library
```

`e2fsck -n`은 활성 마운트 위에서도 실행되기는 하지만, 그 판정 결과는 신뢰할 수 없다고 경고합니다(`Warning! /dev/vdb1 is mounted.` 이어서 `Warning: skipping journal recovery because doing a read-only filesystem check.`). 저널이 재생(replay)되지 않은 상태의 디스크 이미지는 실제 파일 시스템 상태가 아니기 때문입니다.

따라서 먼저 마운트 해제해야 합니다. `umount` 실행 시 `target is busy`가 나오면 `lsof +f -- /mnt/depot`으로 마운트를 점유한 프로세스를 찾아 종료하고, `umount -l`은 정말 최후의 수단으로만 남겨 두세요. 루트 파일 시스템은 마운트 해제가 불가능하므로 복구 시스템으로 재부팅해 작업해야 합니다.

오프라인 상태에서 먼저 검사한 뒤 복구를 진행합니다.

```bash
sudo e2fsck -n -f /dev/vdb1 ; echo "exit=$?"
```

```text
Pass 5: Checking group summary information
Inode bitmap differences:  +12
Fix? no
[...]
depot: ********** WARNING: Filesystem still has errors **********
exit=4
```

```bash
sudo e2fsck -f -y /dev/vdb1 ; echo "exit=$?"
```

```text
Inode bitmap differences:  +12
Fix? yes
depot: ***** FILE SYSTEM WAS MODIFIED *****
exit=1
```

`-f`는 파일 시스템이 스스로 정상이라고 표시되어 있어도 강제로 검사하며, `-y`는 모든 질문에 예로 응답하고, `-n`은 모든 질문에 아니오로 응답해 디스크에 아무것도 기록하지 않습니다. 종료 코드의 의미가 중요합니다. **0**은 수정할 오류 없음, **1**은 오류가 **수정됨**(성공을 의미), **4 이상**은 오류가 **수정되지 않음**을 뜻하며 이때가 본격적으로 대응해야 할 상황입니다.

xfs에서는 `xfs_repair -n`이 동일한 사전 점검 역할을 하고, 옵션 없는 `xfs_repair`가 실제 복구를 수행합니다. `man 8 xfs_repair`에 설명된 특수 사례 하나를 꼭 알아 두세요. 저널이 깨끗하지 않은(dirty) 상태라면 `xfs_repair`는 **종료 코드 2로 종료하고 아무 작업도 하지 않습니다**. xfs 저널은 오직 커널만 재생할 수 있기 때문입니다. 매뉴얼에서 안내하는 절차는 파일 시스템을 한 번 마운트했다가 즉시 마운트 해제해 커널이 저널을 재생하도록 하는 것이며, 저널을 완전히 지워 버리는 `xfs_repair -L`은 쓰기 중이던 메타데이터 손실을 감수하는 최후의 수단으로만 사용하세요.

### 함정: 다시 마운트 성공이 곧 복구를 뜻하지는 않습니다

실습과 시험에서 가장 점수를 잃기 쉬운 함정입니다. 커널에 의해 중단된 xfs 마운트에서 아래 명령을 실행해 보겠습니다.

```bash
sudo mount -o remount,rw /mnt/archive ; echo "exit=$?"
sudo touch /mnt/archive/preuve
```

```text
exit=0
touch: cannot touch '/mnt/archive/preuve': Input/output error
```

**다시 마운트는 성공했지만 아무것도 복구되지 않았습니다.** 심지어 하위 장치를 완전히 정상 상태로 되돌린 뒤에도 쓰기는 계속 실패합니다. 마운트 해제하기 전까지 xfs 파일 시스템은 중단 상태를 유지하기 때문입니다.

같은 상태의 ext4에서는 다시 마운트 자체가 실패합니다.

```text
mount: /mnt/depot: fsconfig system call failed: ext4: Unknown parameter 'emergency_ro'.
```

여기서 두 가지 교훈을 얻을 수 있습니다. 첫째, `mount -o remount,rw`의 종료 코드만 보고 절대로 결론을 내리지 마세요. 쓰기 기능이 돌아왔다는 유일한 증거는 **실제로 파일을 써 보는 것**입니다. 둘째, 파일 시스템이 정상이라는 유일한 증거는 아무것도 수정하지 않고 종료 코드를 알려 주는 오프라인 검사(`e2fsck -n -f` 또는 `xfs_repair -n`)입니다.

그리고 근본 원인도 반드시 찾으세요. 다시 마운트했는데도 곧바로 읽기 전용으로 되돌아가는 마운트에는 실제 하드웨어·장치 문제가 있습니다. `dmesg`를 다시 읽어 문제가 발생한 장치를 가리키는 `Buffer I/O error on dev` 줄을 확인하세요. 물리 서버에서는 `smartctl -H /dev/sdX`로 디스크 상태를 확인할 수 있지만, VM에서는 여기에 의존하지 마세요. virtio 디스크에서는 `smartctl -H /dev/vdb`가 `Unable to detect device type`을 반환합니다.

### 부팅을 막지 않는 방법: `nofail`, `mount -a`, `findmnt --verify`

`/etc/fstab`의 잘못된 항목은 당장 눈에 띄지 않다가, 재부팅 시 머신이 응급 모드로 떨어질 때 비로소 드러납니다. 이를 막는 두 가지 안전장치가 있습니다.

`findmnt --verify`는 `/etc/fstab`을 다시 읽어 부팅 시 통과하지 못할 항목을 미리 알려 줍니다.

```bash
sudo findmnt --verify
```

```text
/mnt/depot
   [E] unreachable on boot required source: UUID=00000000-1111-2222-3333-444444444444
0 parse errors, 1 error, 1 warning
```

`mount -a`는 `fstab`에 선언된 모든 항목을 마운트하며, 하나라도 실패하면 오류를 반환합니다.

```text
mount: /mnt/depot: can't find UUID=00000000-1111-2222-3333-444444444444.
exit=32
```

`nofail` 옵션은 장치가 없더라도 부팅을 계속 진행하도록 시스템에 지시합니다. 이 옵션을 추가하면 **똑같은** 잘못된 항목에 대해서도 `mount -a`가 0을 반환합니다.

```text
exit=0
```

이 동작의 의미를 정확히 이해해야 합니다. `nofail`은 문제를 고쳐 주는 옵션이 아니라 부팅이 멈추는 것만 막아 줄 뿐입니다. `findmnt --verify`는 여전히 `[E] unreachable on boot required source` 오류를 보고합니다. 두 명령어는 서로 보완 관계입니다. 하나는 실제 마운트를 시험하고, 다른 하나는 선언 자체를 검증합니다.

`fstab`을 수정할 때의 안전한 절차는 이렇습니다. 먼저 파일을 백업하고(`cp -a /etc/fstab /root/fstab.bak`), 확신이 서지 않는 항목에는 `nofail`을 추가한 뒤, 재부팅하기 전에 반드시 `sudo findmnt --verify` **및** `sudo mount -a` 두 명령어로 모두 확인하세요.

> **`fstab`을 편집한 뒤에는 `findmnt --verify`가 `systemctl daemon-reload` 실행을 안내합니다.** systemd는 이 파일을 바탕으로 마운트 유닛을 생성하므로, 다시 불러오기 전까지는 이전 버전을 기준으로 동작합니다.
