# 실습 — mdadm으로 소프트웨어 RAID 1 구성

## 핵심 복습

[**mdadm을 이용한 소프트웨어 RAID 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/raid-mdadm/) (영문)

RAID 1은 여러 디스크에 데이터를 미러링하므로 디스크 하나가 손실되어도 어레이가 정상 유지됩니다. 예비 디스크(spare)가 있으면 자동으로 재구축을 수행합니다. 부팅 시 어레이가 자동으로 다시 조립되려면 `mdadm.conf`와 initramfs에 어레이를 등록해야 합니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 디스크의 파티션으로 `/dev/md10`이라는 미러를 구성해 `/srv/miroir-demo`에 마운트합니다. 실제 챌린지에서는 다른 장치와 다른 마운트 지점을 사용해 또 다른 어레이를 구성하게 됩니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 아래의 모든 출력 결과는 AlmaLinux 10.2 VM(`mdadm` 4.4)에서 직접 실행해 얻은 것입니다.

### 현재 머신 상태 확인하기

시작하기 전에 세 가지를 확인합니다. 도구가 설치되어 있는지, 이미 구성된 어레이가 있는지, 그리고 비어 있는 디스크가 무엇인지 살펴봅니다.

```bash
rpm -q mdadm            # AlmaLinux 10에서는 패키지가 기본 설치되어 있지 않음
cat /proc/mdstat        # 커널이 인식한 어레이 목록
lsblk                   # 마운트 지점이 없는 디스크 확인
```

```text
package mdadm is not installed

Personalities :
unused devices: <none>

vdb    252:16   0    2G  0 disk
```

`Personalities :` 뒤가 비어 있고 `unused devices: <none>`으로 표시된다면 현재 조립된 어레이가 없으며 커널이 아직 RAID 모듈조차 로드하지 않았다는 뜻입니다. `sudo dnf install -y mdadm` 명령으로 도구를 설치하세요. 패키지를 설치하면 모니터링 서비스인 `mdmonitor`도 함께 활성화됩니다.

> **디스크를 확인 없이 임의로 다루지 마세요.** 작업 대상으로 삼은 디스크에 마운트 지점이 전혀 없는지 `lsblk`로 먼저 확인하세요. 여기서는 `/dev/vda`가 `/`, `/boot`, `/boot/efi`를 담고 있는 시스템 디스크이므로 절대 건드리지 마세요.

### 장치 준비하기

RAID 어레이에는 전체 디스크든 파티션이든 **크기가 같은 장치가 최소 두 개** 필요합니다. 시연용 디스크를 500 MiB 크기의 파티션 네 개로 나눕니다. 두 개는 미러 구성용, 하나는 예비 디스크(spare)용, 나머지 하나는 교체 디스크 역할용입니다.

```bash
sudo parted -s /dev/vdb mklabel gpt
sudo parted -s /dev/vdb mkpart mir1 1MiB 500MiB
sudo parted -s /dev/vdb set 1 raid on
# … mir2(501-1000), mir3(1001-1500), mir4(1501-2000)도 동일하게 생성
sudo partprobe /dev/vdb
```

```text
Number  Start   End     Size   File system  Name  Flags
 1      1049kB  524MB   523MB               mir1  raid
 2      525MB   1049MB  523MB               mir2  raid
 3      1050MB  1573MB  523MB               mir3  raid
 4      1574MB  2097MB  523MB               mir4  raid
```

`raid` 플래그는 파티션 테이블에 붙이는 라벨로, 파티션의 용도를 명시해 다른 도구가 임의로 점유하지 못하도록 방지합니다. 이 플래그 자체만으로 어레이가 생성되지는 않습니다.

### 미러 생성 및 동기화 상태 추적하기

예비 디스크(spare)는 평소에는 비활성 상태로 대기하다가 첫 번째 장애가 발생하면 **자동으로** 역할을 넘겨받는 장치입니다. 관리자 개입 없이 단순 이중화를 진정한 복원력(resilience)으로 바꿔 주는 핵심 요소입니다.

```bash
sudo mdadm --create /dev/md10 --level=1 --raid-devices=2 /dev/vdb1 /dev/vdb2 \
  --spare-devices=1 /dev/vdb3
```

AlmaLinux 10의 `mdadm` 4.4는 어레이를 생성하기 전에 **두 가지 질문**을 표시합니다.

```text
To optimalize recovery speed, it is recommended to enable write-indent bitmap,
do you want to enable it now? [y/N]?
mdadm: Note: this array has metadata at the start and
    may not be suitable as a boot device.  …
Continue creating array [y/N]? mdadm: Defaulting to version 1.2 metadata
mdadm: array /dev/md10 started.
```

두 질문 모두 `y`로 답하면 됩니다. 스크립트로 자동화할 때는 `--bitmap=internal`로 첫 번째 질문을, `--run`으로 두 번째 질문을 생략할 수 있습니다.

```bash
sudo mdadm --create /dev/md10 --level=1 --raid-devices=2 /dev/vdb1 /dev/vdb2 \
  --spare-devices=1 /dev/vdb3 --bitmap=internal --run
```

초기 동기화 진행 상황은 `/proc/mdstat`에서 확인합니다.

```text
md10 : active raid1 vdb3[2](S) vdb2[1] vdb1[0]
      509952 blocks super 1.2 [2/2] [UU]
      [===============>.....]  resync = 78.5% (401280/509952) finish=0.0min speed=200640K/sec
      bitmap: 1/1 pages [4KB], 65536KB chunk
```

이 출력에서 반드시 읽어야 할 항목은 세 가지입니다.

- **`(S)`** 표시는 예비 디스크(spare)를 뜻합니다. `vdb3`가 어레이에 등록되어 있지만 아직 데이터는 저장하지 않습니다.
- **`[2/2] [UU]`** 표시는 활성 디스크의 상태를 나타냅니다. `U`는 정상(up), `_`는 누락(missing) 상태를 뜻합니다.
- `resync` 줄은 장애가 아닙니다. 최초 복제 작업이 진행 중이라는 뜻이며, 이 동안에도 어레이는 이미 사용할 수 있습니다.

상태 점검 시 가장 중요한 전체 상세 정보는 `mdadm --detail`로 확인합니다.

```text
        Raid Level : raid1
      Raid Devices : 2
             State : clean
    Active Devices : 2
   Working Devices : 3
    Failed Devices : 0
     Spare Devices : 1
[...]
       0     252       17        0      active sync   /dev/vdb1
       1     252       18        1      active sync   /dev/vdb2
       2     252       19        -      spare   /dev/vdb3
```

`Raid Devices : 2`인데 `Working Devices : 3`으로 표시됩니다. 활성 구성원 2개에 예비 디스크 1개가 더해진 수치입니다.

### 포맷 및 마운트하기

`mdadm` 어레이는 일반 디스크와 동일하게 동작하므로 포맷과 마운트 절차도 같습니다.

```bash
sudo mkfs.xfs /dev/md10
sudo mkdir -p /srv/miroir-demo
sudo mount /dev/md10 /srv/miroir-demo
findmnt -n /srv/miroir-demo
```

```text
/srv/miroir-demo /dev/md10 xfs rw,relatime,seclabel,attr2,inode64,…
```

영구 마운트를 구성할 때는 `/dev/md10`이 아니라 **파일 시스템의 UUID**를 사용해야 합니다. 장치 이름은 바뀔 수 있지만(그 이유는 다음 절에서 확인합니다) UUID는 바뀌지 않습니다.

```bash
sudo blkid /dev/md10
```

```text
/dev/md10: UUID="25cb208f-60cd-4d59-8ad0-6fa3e7756e11" BLOCK_SIZE="512" TYPE="xfs"
```

```text title="/etc/fstab"
UUID=25cb208f-60cd-4d59-8ad0-6fa3e7756e11 /srv/miroir-demo xfs defaults,nofail 0 0
```

**`nofail`** 옵션은 성능 저하(degraded) 상태의 어레이 때문에 부팅이 멈추는 일을 방지합니다. 재부팅하지 않고 `sudo mount -a`로 해당 줄을 테스트하세요. 명령이 오류 없이 끝나면 구문이 올바른 것입니다.

### 어레이 영구화: 점수를 잃기 쉬운 함정

메모리상에서 생성한 어레이는 설정 파일에 등록하고 **initramfs**에 포함하지 않으면 재부팅 후 **동일한 상태로 다시 조립되지 않습니다**. RHEL과 AlmaLinux에는 `/etc/mdadm.conf` 파일이 **기본으로 존재하지 않으므로** 직접 생성해야 합니다.

```bash
sudo mdadm --detail --scan | sudo tee -a /etc/mdadm.conf
sudo dracut --force
```

```text
ARRAY /dev/md10 metadata=1.2 spares=1 UUID=b80196f2:943633e5:33dc2b1f:19baf30b
```

이 줄은 어레이를 **UUID**로 식별하므로 디스크 인식 순서와 무관하게 어레이를 찾아냅니다. Debian과 Ubuntu에서는 설정 파일 경로가 `/etc/mdadm/mdadm.conf`이며, `sudo update-initramfs -u` 명령으로 initramfs를 다시 생성합니다.

`dracut`을 실행해야 하는 이유는 분명합니다. 실행 전에는 initramfs에 `mdadm` 관련 항목이 **전혀** 들어 있지 않지만, 실행 후에는 `mdraid` 모듈과 바이너리가 포함됩니다.

```bash
sudo lsinitrd /boot/initramfs-$(uname -r).img | grep -c mdadm    # 실행 전에는 0, 실행 후에는 0보다 큰 값
```

한편 어레이가 부여받는 장치 이름은 `/etc/mdadm.conf`에 따라 결정됩니다. 재부팅하지 않고도 어레이를 중지한 뒤 디스크 재탐색을 강제로 트리거해 이를 직접 확인할 수 있습니다.

```bash
sudo umount /srv/miroir-demo && sudo mdadm --stop /dev/md10
sudo mv /etc/mdadm.conf /root/mdadm.conf.save        # 설정 파일을 임시로 치워 둠
sudo udevadm trigger --subsystem-match=block --action=add && sudo udevadm settle
cat /proc/mdstat
```

```text
md127 : active (auto-read-only) raid1 vdb3[2] vdb4[3](S) vdb2[1]
      509952 blocks super 1.2 [2/2] [UU]
```

어레이는 다시 올라왔지만 **`/dev/md127`** 이름으로 인식되었습니다. 데이터는 유실되지 않았더라도 `/dev/md10`을 가리키던 `/etc/fstab` 항목이나 스크립트는 모두 존재하지 않는 장치를 참조하게 됩니다. 설정 파일을 원래 위치로 복원하고 같은 테스트를 다시 실행해 보겠습니다.

```bash
sudo mdadm --stop /dev/md127 && sudo cp /root/mdadm.conf.save /etc/mdadm.conf
sudo udevadm trigger --subsystem-match=block --action=add && sudo udevadm settle
cat /proc/mdstat
```

```text
md10 : active raid1 vdb3[2] vdb4[3](S) vdb2[1]
      509952 blocks super 1.2 [2/2] [UU]
```

> **여기서 검증하지 못한 것: 실제 부팅 시 동작.** 위 시연에서는 머신을 재부팅하지 않았으며, 실행 중인 상태에서 재조립(hot reassembly)만 수행했습니다. 따라서 가이드의 원칙은 그대로 지켜야 합니다. `mdadm.conf` 작성**과** initramfs 재생성을 모두 완료해야 부팅 시 어레이가 기대한 대로 다시 올라옵니다.

### 장애 시뮬레이션과 재구축

시험에서 요구하는 장애 대응 절차는 세 단어로 요약됩니다. **장애 표시**(mark), **제거**(remove), **추가**(add)입니다. 장애 시뮬레이션에는 `--fail` 옵션을 사용합니다.

```bash
sudo mdadm /dev/md10 --fail /dev/vdb1
cat /proc/mdstat
```

```text
md10 : active raid1 vdb3[2] vdb2[1] vdb1[0](F)
      509952 blocks super 1.2 [2/1] [_U]
      [>....................]  recovery =  0.8% (4096/509952) finish=2.0min speed=4096K/sec
```

`(F)`는 장애가 발생한 디스크를 표시하고, `[2/1] [_U]`는 두 개의 활성 구성원 중 하나만 남았음을 의미하며, `recovery` 줄은 예비 디스크가 재구축 중임을 보여 줍니다. `mdadm --detail`은 이를 더욱 명확하게 표시합니다.

```text
             State : clean, degraded, recovering
    Active Devices : 1
    Failed Devices : 1
    Rebuild Status : 14% complete
[...]
       2     252       19        0      spare rebuilding   /dev/vdb3
```

재구축이 진행되는 내내 파일 시스템은 마운트된 상태로 유지되며 정상적으로 읽을 수 있습니다. 바로 이것이 미러링의 핵심 가치입니다. 재구축이 끝나면 어레이는 다시 `[UU]` 상태로 돌아오며, 예비 디스크가 활성 구성원으로 승격되고 `vdb1`은 `faulty` 상태로 남습니다.

이제 장애가 난 디스크를 제거하고 새 교체 디스크를 추가하면, 추가된 디스크가 새로운 예비 디스크가 됩니다.

```bash
sudo mdadm /dev/md10 --remove /dev/vdb1
sudo mdadm /dev/md10 --add /dev/vdb4
cat /proc/mdstat
```

```text
mdadm: hot removed /dev/vdb1 from /dev/md10
mdadm: added /dev/vdb4
md10 : active raid1 vdb4[3](S) vdb3[2] vdb2[1]
      509952 blocks super 1.2 [2/2] [UU]
```

> **작은 어레이에서는 작업이 너무 빨리 끝나 과정을 관찰하기 어렵습니다.** 500 MiB 용량은 몇 초 만에 재구축이 완료됩니다. `watch -n1 cat /proc/mdstat`로 추이를 지켜보거나, 관찰할 시간 동안 `echo 2000 | sudo tee /proc/sys/dev/raid/speed_limit_max`로 처리량을 의도적으로 제한할 수 있습니다(기본값은 `200000`이므로 관찰이 끝나면 원래 값으로 되돌리세요).

모니터링 없는 RAID는 진정한 복원력을 갖추지 못한 것입니다. 첫 번째 장애를 알아차리지 못하면 두 번째 디스크가 고장 날 때 데이터를 전부 잃게 됩니다. `mdmonitor` 서비스는 패키지 설치 즉시 `enabled` 상태가 되므로, `mdadm.conf` 상단에 `MAILADDR root@localhost` 줄을 넣어 알림 수신 주소를 지정하세요. 스크립트에서는 `mdadm --detail --test /dev/md10` 명령으로 어레이가 정상일 때 종료 코드 0을 받아 확인할 수 있습니다.

### 깔끔하게 해체하기와 문제 해결 (트러블슈팅)

제대로 해체하지 않고 방치한 어레이는 각 구성원 디스크에 **RAID 슈퍼블록**을 남기며, 이 흔적 때문에 나중에 어레이가 의도치 않게 다시 나타날 수 있습니다. 올바른 전체 정리 순서는 다음과 같습니다.

```bash
sudo umount /srv/miroir-demo
sudo mdadm --stop /dev/md10
sudo mdadm --zero-superblock /dev/vdb2 /dev/vdb3 /dev/vdb4
sudo wipefs -a /dev/vdb1 /dev/vdb2 /dev/vdb3 /dev/vdb4
cat /proc/mdstat        # "unused devices: <none>" 상태로 돌아와야 함
```

`--zero-superblock`을 실행하지 않으면 흔적이 그대로 남아 디스크 재사용을 가로막습니다.

```text
$ sudo mdadm --examine /dev/vdb1
     Array UUID : b80196f2:943633e5:33dc2b1f:19baf30b
     Raid Level : raid1

$ sudo mdadm --create /dev/md20 --level=1 --raid-devices=2 /dev/vdb1 /dev/vdb2
mdadm: /dev/vdb1 appears to be part of a raid array:
       level=raid1 devices=2 ctime=Wed Jul 22 14:57:18 2026
```

`/etc/mdadm.conf`에서 해당 `ARRAY` 줄을 삭제하고 `sudo dracut --force`를 다시 실행하는 것도 잊지 마세요. 이미 사라진 어레이를 가리키는 설정을 남겨 두면 다음 부팅 시 장애의 원인이 됩니다.

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `mdadm --create`가 `Continue creating array [y/N]?`에서 멈춤 | 명령어가 사용자 확인을 대기 중 | `y`를 입력하거나 `--run` 옵션 추가(첫 번째 질문은 `--bitmap=internal` 추가) |
| `mkfs.xfs: appears to contain an existing filesystem` | 이전 디스크 사용 시 남은 서명 존재 | `mkfs` 실행 전에 `sudo wipefs -a /dev/mdX` 실행 |
| 어레이가 `/dev/md127` 이름으로 인식됨 | `/etc/mdadm.conf`에 `ARRAY` 줄 누락 | `mdadm --detail --scan >> /etc/mdadm.conf` 실행 후 `dracut --force` 실행 |
| `/proc/mdstat`에 `[_U]` 표시 | 구성원 하나 장애 발생, 재구축 진행 중 또는 불가 | `mdadm --detail` 확인 후 `--remove` 및 `--add` 수행 |
| `appears to be part of a raid array` | 잔존 RAID 슈퍼블록 존재 | `sudo mdadm --zero-superblock /dev/vdbX` 실행 |
| 재부팅 후 어레이가 사라지거나 이름이 변경됨 | `mdadm.conf` 또는 initramfs 미갱신 | 설정 파일 재생성 후 `dracut --force`(또는 `update-initramfs -u`) 실행 |
