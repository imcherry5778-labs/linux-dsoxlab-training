# 실습 — 가득 찬 파일 시스템 진단 및 공간 확보

## 핵심 복습

[**디스크 공간 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/disk-space/) (영문)

`df -h`는 마운트된 파일 시스템 목록과 사용량을 보여 주며, `du -h --max-depth=1 <dir>`은 각 하위 디렉터리가 차지하는 용량을 표시해 원인 디렉터리까지 단계적으로 내려갈 수 있게 해 줍니다. `df`는 디스크가 가득 찼다고 표시하는데 `du`의 결과는 다르게 나온다면, `lsof +L1`을 실행해 삭제되었지만 프로세스가 아직 열어 두고 있는 파일을 찾으세요.

## 개념 및 실습 강의

아래 예제들은 루프백(loopback)으로 마운트한 소형 시연용 컨테이너 `/mnt/space-demo`에서 진행합니다. 실제 챌린지에서는 다른 마운트 지점, 다른 파일, 다른 기준 임계값을 다루게 됩니다. 목표는 명령어 한 줄을 그대로 외워 복사하는 것이 아니라 진단 절차를 몸에 익히는 것입니다. 아래의 모든 출력 결과는 실습 VM(AlmaLinux 10)에서 직접 실행해 수집한 것입니다.

### 시연 환경 구성

실제 파일 시스템을 가득 채우는 것은 위험합니다. 따라서 일반 파일에 64 MiB 크기의 일회용 파일 시스템을 만들어 loop 장치에 연결해 사용하겠습니다.

```bash
sudo dd if=/dev/zero of=/root/space-demo.img bs=1M count=64 status=none
sudo losetup --find --show /root/space-demo.img    # 할당된 loop 장치 이름 출력
sudo mkfs.ext4 -q -F -L space-demo /dev/loop1
sudo mkdir -p /mnt/space-demo
sudo mount /dev/loop1 /mnt/space-demo
```

`losetup --find --show`는 비어 있는 첫 번째 `/dev/loopN` 장치를 선택해 출력합니다. 반드시 `loop1`이 할당되는 것은 아니므로 **명령어가 실제로 반환한 값**을 그대로 사용하세요.

> **여기서 XFS 대신 ext4를 사용하는 이유.** 이 VM에서 `mkfs.xfs`는 이 크기의 컨테이너 생성을 거부하며 `Filesystem must be larger than 300MB.` 오류를 출력합니다. XFS는 최소 용량 제한이 있어 64 MiB로는 생성할 수 없습니다. 뒤이어 살펴볼 진단 명령어(`df`, `du`, `lsof`)는 파일 시스템 종류와 관계없이 동일하며, 용량 확장 명령어만 다릅니다.

이제 실습에 사용할 데이터를 채워 넣습니다. 작은 보고서 3개, 아카이브 1개, 그리고 대용량 애플리케이션 로그 1개를 생성합니다.

```bash
sudo mkdir -p /mnt/space-demo/{rapports,exports/2026-07,archives}
for i in 1 2 3; do
  sudo dd if=/dev/zero of=/mnt/space-demo/rapports/rapport-$i.pdf bs=1M count=1 status=none
done
sudo dd if=/dev/zero of=/mnt/space-demo/archives/2026-06.tar bs=1M count=8 status=none
sudo dd if=/dev/zero of=/mnt/space-demo/exports/2026-07/extraction.log bs=1M count=30 status=none
sudo sync
```

### df로 사용량 확인하기

`df`(*disk free*)는 마운트된 각 파일 시스템의 사용량을 요약해 보여 줍니다. `-h`는 크기를 사람이 읽기 쉬운 단위로 표시하고, `-T`는 파일 시스템 유형을 추가하며, `tmpfs`와 `devtmpfs`를 제외하면 가상 파일 시스템의 잡음을 걷어낼 수 있습니다.

```bash
df -hT -x tmpfs -x devtmpfs
```

```text
Filesystem     Type      Size  Used Avail Use% Mounted on
/dev/vda4      xfs        19G  1.9G   17G  10% /
efivarfs       efivarfs  256K   17K  235K   7% /sys/firmware/efi/efivars
/dev/vda3      xfs       960M  237M  724M  25% /boot
/dev/vda2      vfat      200M  9.1M  191M   5% /boot/efi
/dev/loop1     ext4       55M   42M  9.3M  82% /mnt/space-demo
```

`Use%` 열을 보면 포화 상태에 가까운 볼륨을 한눈에 파악할 수 있습니다. "디스크 가득 참" 알림이 왔을 때 가장 먼저 실행해야 할 명령어입니다. 여기서는 `/mnt/space-demo`가 82%로 높고 나머지는 여유로운 상태입니다.

여기서 합이 딱 맞아떨어지지 않는 두 가지 숫자를 눈여겨보세요. 컨테이너 크기는 64 MiB인데 `Size`는 55M으로 표시되며, `Used`와 `Avail`을 더한 값(42 + 9.3 = 51.3M)도 `Size`와 일치하지 않습니다. 이상 현상이 아닙니다. 차액의 일부는 파일 시스템 메타데이터로 쓰이고, 나머지 일부는 **예약 공간**으로 확보되기 때문입니다. 이 예약 공간은 헷갈리기 쉬운 "No space left on device" 메시지의 원인이 되므로 아래에서 다시 살펴보겠습니다.

### 여유 공간이 있는데도 "가득 찬" 디스크: inode

파일 시스템에 여유 공간이 남아 있는데도 쓰기를 거부하는 경우가 있습니다. 각 파일을 설명하는 자료구조인 **inode**가 모두 소진되었기 때문입니다. ext4에서는 inode 총개수가 **파일 시스템 생성 시 고정**되며 이후에 늘어나지 않습니다. 수백만 개의 작은 파일(애플리케이션 세션, 캐시, 메일 등)이 쌓이면 디스크 용량이 차기 훨씬 전에 inode가 먼저 고갈될 수 있습니다.

inode 수를 의도적으로 적게 설정한(`-N 512`) 두 번째 컨테이너를 만들어 이 상황을 직접 재현해 보겠습니다.

```bash
sudo dd if=/dev/zero of=/root/space-demo-inodes.img bs=1M count=64 status=none
sudo losetup --find --show /root/space-demo-inodes.img
sudo mkfs.ext4 -q -F -N 512 -L space-demo-i /dev/loop2
sudo mkdir -p /mnt/space-demo-inodes
sudo mount /dev/loop2 /mnt/space-demo-inodes
df -i /mnt/space-demo-inodes
```

```text
Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/loop2        512    11   501    3% /mnt/space-demo-inodes
```

이제 쓰기가 거부될 때까지 1바이트짜리 아주 작은 파일들을 계속 생성합니다.

```bash
sudo sh -c 'mkdir -p /mnt/space-demo-inodes/sessions
            for i in $(seq 1 2000); do echo x > /mnt/space-demo-inodes/sessions/sess-$i; done'
```

```text
sh: line 1: /mnt/space-demo-inodes/sessions/sess-501: No space left on device
```

오류 메시지는 디스크 공간 부족을 원인으로 지목하지만, `df -h`를 확인해 보면 결과가 정반대입니다.

```bash
df -h /mnt/space-demo-inodes
df -i /mnt/space-demo-inodes
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop2       59M  526K   54M   1% /mnt/space-demo-inodes

Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/loop2        512   512     0  100% /mnt/space-demo-inodes
```

**디스크 공간 사용률은 1%, inode 사용률은 100%입니다.** 반드시 몸에 익혀 두어야 할 대응 습관이 바로 여기에 있습니다. "No space left on device" 오류가 발생했는데 `df -h`에서는 여유 공간이 보인다면 즉시 `df -i`를 실행하세요. 그러면 원인이 명확히 드러나며, 문제가 된 작은 파일들을 삭제하거나 더 많은 inode를 할당해 파일 시스템을 다시 생성하여 해결할 수 있습니다.

이 VM에서 직접 확인해 둘 만한 두 가지 참고 사항이 있습니다.

```bash
df -i /            # XFS 기반 루트 파일 시스템
df -i /boot/efi    # vfat 기반 EFI 파티션
```

```text
Filesystem      Inodes IUsed   IFree IUse% Mounted on
/dev/vda4      9858032 34497 9823535    1% /

Filesystem     Inodes IUsed IFree IUse% Mounted on
/dev/vda2           0     0     0     - /boot/efi
```

루트 파일 시스템은 **XFS**를 사용하며, XFS는 inode를 동적으로 할당하므로 ext4에 비해 inode 고갈이 발생할 가능성이 훨씬 낮습니다. 한편 `vfat`에는 inode 개념 자체가 없기 때문에 모든 수치가 0으로 나오고 `IUse%`에 대시(`-`)가 표시됩니다. 이런 파일 시스템에서는 `df -i`로 얻을 수 있는 정보가 없습니다.

### du로 공간을 차지하는 위치 찾기

`df`가 **얼마나** 쓰였는지 알려 준다면, `du`(*disk usage*)는 **어디서** 쓰였는지 알려 줍니다. 기억해 두어야 할 기본 형태는 1단계 깊이만 나열하고 작은 크기부터 큰 크기 순으로 정렬하는 방식입니다.

```bash
sudo du -h --max-depth=1 /usr | sort -h
```

```text
0	/usr/games
0	/usr/src
4.0K	/usr/local
56K	/usr/include
7.0M	/usr/libexec
38M	/usr/sbin
62M	/usr/bin
171M	/usr/share
181M	/usr/lib64
312M	/usr/lib
769M	/usr
```

`sort -h`(*human-numeric*)는 `K`, `M`, `G` 접미사를 이해해 가장 큰 항목을 맨 아래, 즉 프롬프트 바로 위에 배치합니다. 마지막 줄은 조회한 디렉터리의 전체 합계입니다. 이 합계만 단독으로 보고 싶다면 `du -sh`만으로 충분합니다.

```bash
sudo du -sh /usr/share
```

```text
171M	/usr/share
```

여기서 `sudo`는 형식적으로 붙인 것이 아닙니다. `sudo` 없이 실행하면 `du`가 읽을 수 없는 디렉터리를 만났을 때 해당 경로를 건너뛰어 **전체 합계를 실제보다 적게 계산**합니다. 물론 권한 거부 메시지를 출력하기는 하지만, 대부분 표준 오류를 `/dev/null`로 리다이렉션해 버리기 때문에 이를 놓치기 쉽습니다.

```bash
du -sh /var 2>/dev/null       # 50M
sudo du -sh /var              # 71M
du -sh /var 2>&1 | grep -c 'Permission denied'   # 31
```

읽기 권한이 없는 31개 디렉터리에 흩어져 있던 21 MB가 통째로 누락되었습니다. 즉, 관리자 권한 없이 진단하면 진짜 원인 디렉터리를 무고한 것으로 오판할 수 있습니다.

이제 가득 찬 시연용 컨테이너에 이 방법을 적용해 보겠습니다. 먼저 최상위 1단계입니다.

```bash
sudo du -h --max-depth=1 /mnt/space-demo | sort -h
```

```text
12K	/mnt/space-demo/lost+found
3.1M	/mnt/space-demo/rapports
8.1M	/mnt/space-demo/archives
31M	/mnt/space-demo/exports
42M	/mnt/space-demo
```

전체 42M 중 `exports`가 31M을 차지하고 있습니다. 이제 그 안으로 내려갑니다.

```bash
sudo du -h --max-depth=1 /mnt/space-demo/exports | sort -h
ls -lh /mnt/space-demo/exports/2026-07/
```

```text
31M	/mnt/space-demo/exports
31M	/mnt/space-demo/exports/2026-07

total 31M
-rw-r--r--. 1 root root 31M Jul 22 13:03 extraction.log
```

`du` 두 번과 `ls` 한 번만으로 충분했습니다. 핵심 방법은 간단합니다. **무작정 뒤지지 말고, 매 단계마다 용량이 가장 큰 줄을 따라 아래로 내려가세요.**

> **`ncdu`로 같은 작업을 대화형으로 수행할 수 있습니다.** 연계 가이드에서는 더 빠른 진단을 위해 `ncdu` 사용을 권장합니다. 용량순 정렬, 방향키 탐색, `d` 키를 이용한 삭제 기능을 제공합니다. 단, 이 VM에는 **설치되어 있지 않습니다**(`command -v ncdu`가 아무것도 출력하지 않고 종료 코드 1로 끝남). AlmaLinux에서는 `sudo dnf install ncdu`, Debian과 Ubuntu에서는 `sudo apt install ncdu`로 설치하세요.

### 삭제되었지만 아직 열려 있는 파일의 함정

운영 현장에서 가장 당황스럽고 시험에서도 자주 출제되는 증상입니다. `du`로 찾아낸 대용량 파일을 삭제했는데도 `df`의 사용량이 전혀 줄어들지 않는 경우입니다.

이 로그 파일에 계속 기록하는 프로세스를 하나 띄워 보겠습니다. `exec >>`는 스크립트 시작 시 파일을 **딱 한 번만 열고** 그 파일 디스크립터를 계속 유지합니다.

```bash
sudo tee /root/space-demo-writer.sh >/dev/null <<'EOF'
#!/bin/sh
exec >> /mnt/space-demo/exports/2026-07/extraction.log
while true; do echo "space-demo ligne"; sleep 5; done
EOF
sudo chmod +x /root/space-demo-writer.sh
sudo setsid /root/space-demo-writer.sh </dev/null >/dev/null 2>&1 &
```

이제 원인 파일을 삭제한 뒤 용량을 확인합니다.

```bash
sudo rm -f /mnt/space-demo/exports/2026-07/extraction.log
sync
df -h /mnt/space-demo
sudo du -sh /mnt/space-demo
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   42M  9.3M  82% /mnt/space-demo

12M	/mnt/space-demo
```

**`df`는 42M을, `du`는 12M을 표시합니다.** `du`에서는 30 MB가 사라졌는데 `df`에서는 공간이 전혀 돌아오지 않았습니다. 이유는 한 문장으로 요약됩니다. `rm`은 파일 자체를 지우는 것이 아니라 **이름**을 지웁니다. 실제 데이터 블록은 그 inode를 붙잡고 있는 프로세스가 하나도 남지 않을 때 비로소 반환되는데, 앞서 띄운 프로세스가 열린 파일 디스크립터를 통해 해당 inode를 여전히 붙잡고 있기 때문입니다. 파일에 이름이 사라졌으므로 디렉터리 트리를 순회하는 `du`에는 더 이상 보이지 않지만, 파일 시스템은 그 블록을 여전히 사용 중으로 집계합니다.

`lsof +L1`은 바로 이런 파일, 즉 링크 수가 1 미만으로 떨어진 열린 파일 목록을 출력합니다.

```bash
sudo lsof +L1
```

```text
COMMAND     PID USER   FD   TYPE DEVICE SIZE/OFF NLINK NODE NAME
space-dem 39645 root    1w   REG    7,1 31457314     0   14 /mnt/space-demo/exports/2026-07/extraction.log (deleted)
sleep     39783 root    1w   REG    7,1 31457314     0   14 /mnt/space-demo/exports/2026-07/extraction.log (deleted)
```

네 개의 열에 필요한 정보가 모두 담겨 있습니다. `PID`는 조치해야 할 프로세스 번호를, `SIZE/OFF`는 붙잡혀 있는 용량(31,457,314바이트, 즉 사라진 30 MiB)을 알려 줍니다. `NLINK`가 `0`인 것은 더 이상 어떤 파일 이름도 이 inode를 가리키지 않는다는 뜻이며, `(deleted)` 접미사가 이를 한 번 더 확인해 줍니다.

이 출력에서 반드시 한 번은 짚고 넘어가야 할 두 가지 세부 사항이 있습니다.

- **파일 디스크립터는 자식 프로세스로 상속됩니다.** 반복문 안의 `sleep` 프로세스도 같은 inode 번호를 물고 있는 것을 볼 수 있습니다. 자식 프로세스는 부모의 파일 디스크립터 사본을 물려받기 때문입니다. 따라서 부모 프로세스만 종료한다고 해서 공간이 항상 즉시 반환되지는 않습니다.
- **마운트 지점을 인자로 넘겨도 필터링되지 않습니다.** 이 VM에서 `sudo lsof +L1 /mnt/space-demo`를 실행하면 다른 파일 시스템의 항목까지 포함해 `sudo lsof +L1`과 완전히 똑같은 목록이 반환됩니다. 특정 경로만 추려 보려면 `sudo lsof +L1 | grep /mnt/space-demo`처럼 출력을 파이프로 필터링하세요.

가장 정석적인 해결책은 **파일에 기록 중인 서비스를 정상적으로 재시작하는 것**(`sudo systemctl restart <service>`)입니다. 서비스가 재시작되면 기존 디스크립터를 닫고 새 파일에 대한 디스크립터를 다시 엽니다. 서비스 형태가 아닌 프로세스라면 `lsof`에서 확인한 `PID`를 지정해 프로세스를 종료합니다.

```bash
sudo kill 39645
sleep 7
df -h /mnt/space-demo
sudo du -sh /mnt/space-demo
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   12M   40M  22% /mnt/space-demo

12M	/mnt/space-demo
```

공간이 반환되면서 두 명령어의 수치가 다시 일치합니다. 양쪽 모두 12M이며 사용률도 82%에서 22%로 떨어졌습니다.

> **패턴이 아니라 PID로 종료하세요.** `pkill -f space-demo-writer`가 더 편해 보일 수 있지만, `-f` 옵션은 모든 프로세스의 **전체 명령줄**을 대상으로 패턴을 대조합니다. 이 VM에서도 해당 패턴이 포함된 명령줄을 실행하던 SSH 세션 자체가 끊어지는 일이 발생했습니다. `lsof`가 보여 주는 `PID`를 직접 지정하면 이런 위험이 없습니다.

#### 서비스를 중단하지 않고 공간 확보하기

서비스를 재시작하는 비용이 너무 클 때 쓸 수 있는 우회 방법도 있습니다. `/proc/<PID>/fd/<FD>` 경로를 통해 **열린 파일 디스크립터의 내용을 직접 비우는 것**입니다. `lsof`의 `FD` 열에서 번호를 확인할 수 있으며, 여기서는 `1w`이므로 디스크립터 번호는 1입니다.

```bash
sudo sh -c ': > /proc/39645/fd/1'
df -h /mnt/space-demo
ps -o pid,comm,etime -p 39645
sudo lsof +L1 | grep extraction.log
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   12M   40M  22% /mnt/space-demo

    PID COMMAND             ELAPSED
  39645 space-demo-writ       00:23

space-dem 39645 root    1w   REG    7,1        0     0   14 /mnt/space-demo/exports/2026-07/extraction.log (deleted)
sleep     39961 root    1w   REG    7,1        0     0   14 /mnt/space-demo/exports/2026-07/extraction.log (deleted)
```

디스크 공간은 확보되었고 프로세스는 **계속 실행 중**입니다. `lsof`에는 삭제된 파일이 여전히 표시되지만 `SIZE/OFF`가 `0`으로 바뀌어 더 이상 용량을 점유하지 않습니다. 이 방법은 긴급 알림이 울린 서버에서 대응 시간을 벌 때 유용하지만, 근본 원인(로그 로테이션 누락, 서비스 재시작 필요 등)을 해결하는 작업을 대신하지는 않습니다.

### ext4 예약 공간: 일반 사용자에게는 가득 차도 root에게는 여유가 남는 이유

사용률이 22%로 내려온 첫 번째 컨테이너로 돌아가 보겠습니다. 이번에는 일반 사용자가 이 볼륨을 끝까지 채우도록 해 봅니다.

```bash
sudo mkdir -p /mnt/space-demo/bac-a-sable
sudo chmod 0777 /mnt/space-demo/bac-a-sable
sudo -u student dd if=/dev/zero of=/mnt/space-demo/bac-a-sable/space-demo-fill bs=1M count=100
df -h /mnt/space-demo
```

```text
dd: error writing '/mnt/space-demo/bac-a-sable/space-demo-fill': No space left on device
40+0 records in

Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   51M  3.0K 100% /mnt/space-demo
```

`Use%`는 100%, `Avail`은 3 KB입니다. 그런데도 root는 여전히 쓰기에 성공합니다.

```bash
sudo dd if=/dev/zero of=/mnt/space-demo/bac-a-sable/space-demo-root.bin bs=1M count=3 status=none
df -h /mnt/space-demo
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   54M     0 100% /mnt/space-demo
```

3 MB가 추가로 기록되었습니다. `tune2fs`를 실행하면 그 이유를 확인할 수 있습니다.

```bash
sudo tune2fs -l /dev/loop1 | grep -Ei '^Block count|^Reserved block count|^Block size|^Reserved blocks uid'
```

```text
Block count:              65536
Reserved block count:     3276
Block size:               1024
Reserved blocks uid:      0 (user root)
```

1 KB 블록 3,276개, 즉 약 3.2 MiB(파일 시스템 전체의 5%)가 **root 전용으로 예약**되어 있습니다. 디스크가 포화 상태에 빠져도 시스템 서비스와 로그가 계속 기록할 수 있도록 해 관리 불능 상태를 막으려는 설계입니다. 실무에서 꼭 기억해 두어야 할 점은, 100%로 표시된 ext4 파일 시스템에서 애플리케이션은 쓰기에 실패하는데 `sudo`로 실행한 명령은 성공하는 일이 생길 수 있다는 것입니다. 공간이 확보된 것이 아니라 예약 공간을 갉아먹고 있는 상태입니다.

### 정리만으로 부족할 때: 용량 확장

더 이상 지울 파일이 없는 경우도 있습니다. 이때는 볼륨 자체를 확장해야 하며, 구체적인 절차는 아래쪽 스토리지 계층에 따라 달라집니다. 시연용 ext4 루프백 컨테이너에서는 파일 시스템이 마운트된 채로 **온라인** 확장을 수행할 수 있습니다.

```bash
sudo rm -f /mnt/space-demo/bac-a-sable/space-demo-root.bin
df -h /mnt/space-demo
sudo truncate -s 128M /root/space-demo.img   # 컨테이너 이미지 크기 확장
sudo losetup -c /dev/loop1                   # loop 장치가 변경된 용량을 다시 읽도록 갱신
sudo resize2fs /dev/loop1                    # 파일 시스템이 늘어난 공간을 인식하도록 확장
df -h /mnt/space-demo
```

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1       55M   51M  3.0K 100% /mnt/space-demo

resize2fs 1.47.1 (20-May-2024)
Filesystem at /dev/loop1 is mounted on /mnt/space-demo; on-line resizing required
old_desc_blocks = 1, new_desc_blocks = 1
The filesystem on /dev/loop1 is now 131072 (1k) blocks long.

Filesystem      Size  Used Avail Use% Mounted on
/dev/loop1      115M   51M   58M  47% /mnt/space-demo
```

작업 순서를 절대 바꾸면 안 됩니다. **먼저 그릇(컨테이너)을 키우고, 그다음 파일 시스템을 확장하세요.** `resize2fs`에 크기 인자를 주지 않으면 가용 공간을 전부 사용하도록 자동으로 확장합니다. 하위 계층별 확장 방법은 다음과 같습니다.

| 계층 | 확장 명령어 |
|---|---|
| LVM 논리 볼륨(LV) | `sudo lvextend -r -L +<size> <vg>/<lv>` (`-r` 옵션이 파일 시스템 확장을 함께 수행) |
| ext4 파티션 | 파티션을 먼저 확장한 뒤 `sudo resize2fs <partition>` 실행 |
| XFS 파티션 | 파티션을 먼저 확장한 뒤 `sudo xfs_growfs <mount-point>` 실행 |

이 표와 함께 반드시 기억해야 할 규칙이 하나 있습니다. **XFS는 절대 축소할 수 없으며** 확장만 가능합니다. 또한 디스크가 찬 뒤에 뒤늦게 쫓아가며 정리하는 대신 사전에 사용량을 제한하려면 디스크 쿼터(disk quota)를 설정해야 합니다.

### systemd 저널

systemd 저널은 시간이 지남에 따라 점점 커지며, 뚜렷한 이유 없이 `/var` 용량이 불어나는 흔한 원인입니다. 현재 저널이 차지하는 크기는 바로 확인할 수 있습니다.

```bash
journalctl --disk-usage
```

```text
Archived and active journals take up 12.7M in the file system.
```

두 가지 명령어로 시스템에 영향을 주지 않고 저널 크기를 안전하게 줄일 수 있습니다. `sudo journalctl --vacuum-size=200M`은 최대 200 MB까지만 보관하고, `sudo journalctl --vacuum-time=2weeks`는 최근 2주 치 로그만 남깁니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `df -h`에는 여유 공간이 보이는데 "No space left on device" 발생 | inode 고갈: `df -i`로 확인 |
| `rm` 실행 후 `du` 사용량은 줄었지만 `df`는 여전히 가득 참 | 삭제된 파일이 아직 열려 있음: `sudo lsof +L1`로 확인 후 서비스 재시작 또는 PID 종료 |
| 프로세스를 종료했는데도 `df`가 여전히 가득 참 | 자식 프로세스가 디스크립터를 상속함: `lsof +L1`을 다시 확인해 남은 PID 조치 |
| `du`가 실제보다 작은 합계를 반환함 | `sudo` 없이 실행하여 읽기 권한이 없는 디렉터리가 누락됨 |
| 애플리케이션에는 "디스크 가득 참"이 뜨지만 `sudo`로는 쓰기 가능 | ext4 root 예약 공간(기본 5%): `sudo tune2fs -l`로 확인 가능 |
| `mkfs.xfs`가 `Filesystem must be larger than 300MB` 오류로 거부함 | XFS 최소 요구 크기보다 컨테이너가 작음: ext4 사용 또는 용량 확장 |
| `resize2fs`가 늘어난 크기를 인식하지 못함 | loop 장치가 변경된 용량을 다시 읽지 않음: `sudo losetup -c /dev/loopN` 실행 |
| 눈에 띄는 큰 파일이 없는데 `/var` 용량이 계속 증가함 | systemd 저널 누적: `journalctl --disk-usage` 확인 후 `--vacuum-size` 실행 |
| 정리 작업 도중 SSH 세션이 끊어짐 | `pkill -f`가 자기 자신의 명령줄까지 일치시켜 종료함: 반드시 PID로 종료 |

모든 시연 구성을 원복하고 처음부터 다시 시작하려면 다음 명령어를 실행하세요.

```bash
sudo kill <PID-of-the-writer>             # 필요하면 lsof +L1에서 다시 확인
sudo umount /mnt/space-demo /mnt/space-demo-inodes
sudo losetup -d /dev/loop1 /dev/loop2
sudo rm -f /root/space-demo.img /root/space-demo-inodes.img /root/space-demo-writer.sh
sudo rmdir /mnt/space-demo /mnt/space-demo-inodes
```

아무것도 남아 있지 않은지 확인하세요. `losetup -a` 출력에 시연용 이미지 파일이 더 이상 보이지 않아야 하며, `df -h`에도 마운트 지점이 표시되지 않아야 합니다.
