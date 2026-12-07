# 실습 — 원격 서버의 NFS 공유 영구 마운트

## 핵심 복습

[**NFS 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/nfs/) (영문)

서버는 `/etc/exports`를 통해 디렉터리를 내보내고, 클라이언트는 `mount -t nfs <server>:/path <mount-point>` 명령으로 이를 마운트합니다. 수동으로 연결한 마운트는 재부팅하면 사라지므로, 재부팅 후 유지(영속성)를 보장하려면 `/etc/fstab`에 항목을 추가해야 합니다. RHEL 계열 배포판에서는 `nfs-utils` 패키지가 클라이언트를 제공하며, `showmount -e <server>` 명령으로 서버가 내보내는 공유 목록을 조회할 수 있습니다.

## 개념 및 실습 강의

아래 예제에서는 `/srv/partage-demo` 공유를 `/mnt/depot`에 마운트해 실습합니다. 실제 챌린지에서는 다른 내보내기 경로, 다른 마운트 지점, 다른 파일을 확인하도록 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 절차와 원리를 익히는 것입니다.

아래에 수록된 모든 출력 결과는 `nfs-utils` 2.8.3이 설치되고 SELinux가 강제(`Enforcing`) 모드이며 `firewalld`가 활성화된 AlmaLinux 10.2 머신(커널 6.12)에서 직접 실행해 얻은 것입니다.

### 실습 환경 구성: 한 머신에 서버와 클라이언트 함께 두기

학습을 위해 머신 두 대가 꼭 필요한 것은 아닙니다. 작은 NFS 서버를 직접 띄우고 `127.0.0.1`을 통해 접속하면 됩니다. 먼저 서버 측 구성을 준비합니다.

```bash
sudo mkdir -p /srv/partage-demo /srv/archives-demo
echo "inventaire du depot" | sudo tee /srv/partage-demo/bienvenue.txt
echo "note archivee"       | sudo tee /srv/archives-demo/lisez-moi.txt
sudo chown -R nobody:nobody /srv/partage-demo /srv/archives-demo
```

```text title="/etc/exports"
/srv/partage-demo  127.0.0.0/8(rw,sync,no_subtree_check)
/srv/archives-demo 127.0.0.0/8(ro,sync,no_subtree_check)
```

```bash
sudo systemctl enable --now nfs-server
systemctl status nfs-server
```

```text
     Active: active (exited) since Wed 2026-07-22 14:36:32 UTC; 7s ago
```

`active (exited)` 상태는 오류가 아닙니다. NFS 서버는 커널 스레드에서 동작하며, systemd 유닛은 이 스레드들을 시작시킨 뒤 종료되기 때문입니다.

> **자기 자신에게 마운트해도 실제로 네트워크를 거치나요?** 그렇습니다. 공유를 마운트하고 나면 원격 서버에 연결할 때와 똑같이 `ss` 출력에 2049번 포트의 수립된 TCP 연결이 표시됩니다.
>
> ```bash
> ss -tn state established '( sport = :2049 or dport = :2049 )'
> ```
>
> ```text
> Recv-Q Send-Q Local Address:Port Peer Address:Port
> 0      0          127.0.0.1:967     127.0.0.1:2049
> 0      0          127.0.0.1:2049    127.0.0.1:967
> ```
>
> 커널은 네트워크 스택을 우회하지 않습니다. 따라서 아래에서 관찰하는 옵션, 버전 협상, 연결 끊김 동작은 모두 실제 NFS 마운트와 동일합니다. 다만 지연 시간만 실제 원격 환경과 다를 뿐입니다.

### 서버가 공개하는 공유 목록 확인하기

혼동해서는 안 되는 두 가지 관점이 있습니다. **서버** 측에서는 `exportfs -v`를 통해 기본 옵션까지 포함된 실제 적용 구성을 확인합니다.

```bash
sudo exportfs -ra     # /etc/exports를 다시 읽고 적용
sudo exportfs -v
```

```text
/srv/partage-demo
		127.0.0.0/8(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squash)
/srv/archives-demo
		127.0.0.0/8(sync,wdelay,hide,no_subtree_check,sec=sys,ro,secure,root_squash,no_all_squash)
```

직접 적지 않은 세 가지 옵션(`sec=sys`, `root_squash`, `secure`)이 함께 표시됩니다. 이들은 기본값으로 자동 적용되는 옵션이며 실무에서 매우 중요한 역할을 합니다(아래에서 자세히 다룹니다).

**클라이언트** 측에서는 `showmount -e`로 네트워크 너머의 서버에 직접 질의합니다.

```bash
showmount -e 127.0.0.1
```

```text
Export list for 127.0.0.1:
/srv/archives-demo 127.0.0.0/8
/srv/partage-demo  127.0.0.0/8
```

마운트가 실패했을 때 가장 먼저 실행해야 할 명령어가 바로 이것입니다. `showmount`가 응답하지 않는다면 문제는 서버나 네트워크에 있으므로 `fstab`을 들여다볼 필요가 없습니다.

### 수동으로 마운트하기

```bash
sudo mkdir -p /mnt/depot
sudo mount -t nfs 127.0.0.1:/srv/partage-demo /mnt/depot
findmnt /mnt/depot
```

```text
TARGET     SOURCE                      FSTYPE OPTIONS
/mnt/depot 127.0.0.1:/srv/partage-demo nfs4   rw,relatime,vers=4.2,rsize=131072,wsize=131072,namlen=255,hard,fatal_neterrors=none,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=127.0.0.1,local_lock=none,addr=127.0.0.1
```

이 한 줄에서 세 가지 정보를 읽어 낼 수 있습니다.

- `-t nfs`로 요청했지만 커널은 **`nfs4`** 유형과 **`vers=4.2`** 버전으로 응답합니다. 클라이언트와 서버가 공통으로 지원하는 가장 높은 버전이 자동으로 협상되었기 때문입니다.
- NFSv4에서는 `proto=tcp`와 2049번 포트만으로 충분하며, 더 이상 별도의 보조 데몬 포트를 열어 둘 필요가 없습니다.
- `hard`, `timeo=600`, `retrans=2`는 장애 발생 시의 기본 동작을 정하는 옵션입니다. 이에 대해서는 아래에 별도 절을 할애해 살펴보겠습니다.

`nfsstat -m` 명령은 마운트별로 같은 정보를 출력하며, **실제로 협상된 버전**을 확인할 때 꼭 기억해 두어야 하는 명령어입니다.

```bash
nfsstat -m
```

```text
/mnt/depot from 127.0.0.1:/srv/partage-demo
 Flags:	rw,relatime,vers=4.2,rsize=131072,wsize=131072,namlen=255,hard,...
```

이제 서버가 제공하는 파일 내용도 정상적으로 읽을 수 있습니다.

```bash
cat /mnt/depot/bienvenue.txt
```

```text
inventaire du depot
```

### 클라이언트가 요청하는 옵션과 서버가 강제하는 정책

이번에는 `ro`로 내보낸 두 번째 공유를 마운트하고 클라이언트 측 옵션을 확인해 보겠습니다.

```bash
sudo mkdir -p /mnt/archives
sudo mount -t nfs 127.0.0.1:/srv/archives-demo /mnt/archives
findmnt -no OPTIONS /mnt/archives
```

```text
rw,relatime,vers=4.2,rsize=131072,wsize=131072,namlen=255,hard,...
```

클라이언트 출력에는 **`rw`** 옵션이 표시됩니다. 하지만 실제로 쓰기를 시도해 보면 다음과 같이 거부됩니다.

```bash
echo test | sudo tee /mnt/archives/interdit.txt
```

```text
tee: /mnt/archives/interdit.txt: Read-only file system
```

중요한 교훈을 기억하세요. `findmnt`나 `mount`가 보여 주는 옵션은 **클라이언트**가 요청한 옵션일 뿐, **서버**가 실제로 강제하는 권한이 아닙니다. 서버에서 `ro`로 내보낸 공유는 클라이언트 마운트 정보에 `rw`로 표시되더라도 쓰기를 거부합니다. 실제 적용 상태를 알려면 서버에서 `exportfs -v`를 확인해야 합니다.

이번에는 읽기-쓰기 공유에서 두 번째로 놀라운 동작을 확인해 보겠습니다.

```bash
echo "ligne ajoutee depuis le client" | sudo tee /mnt/depot/essai.txt
ls -l /mnt/depot
```

```text
total 8
-rw-r--r--. 1 nobody nobody 20 Jul 22 14:36 bienvenue.txt
-rw-r--r--. 1 nobody nobody 31 Jul 22 14:36 essai.txt
```

`sudo`를 통해 `root` 권한으로 파일을 생성했는데도 소유자가 `nobody`로 표시됩니다. 기본 활성화되어 있는 `root_squash` 기능 때문입니다. 서버는 클라이언트의 UID 0을 익명 사용자로 매핑합니다. NFS는 **숫자 형태의 UID와 GID**를 기준으로 동작하며, 클라이언트가 스스로 주장하는 신원을 서버가 그대로 신뢰하지 않습니다.

### `hard` 대 `soft`: 서버 연결이 끊어졌을 때의 동작

NFS에서 가장 오해가 많은 부분이지만 확인 방법은 아주 간단합니다. 마운트가 활성화된 상태에서 서버 서비스를 중지해 보면 됩니다.

#### 기본값 `hard`: 끝없이 대기하기

```bash
sudo mount -t nfs -o hard,timeo=30,retrans=2,actimeo=0 \
  127.0.0.1:/srv/partage-demo /mnt/depot
sudo systemctl stop nfs-server
```

백그라운드에서 파일을 읽는 프로세스를 실행하면 20초가 지나도 아무런 결과를 출력하지 않습니다.

```text
  PID STAT CMD
18530 D    cat /mnt/depot/bienvenue.txt
```

**`D`** 상태는 *인터럽트 불가 대기*(uninterruptible sleep)를 의미합니다. 프로세스가 오지 않는 응답을 기다리며 커널 안에서 잠들어 있는 상태입니다. 아무것도 출력하지 않고 오류도 내지 않은 채 그저 기다립니다. 이제 서버를 다시 시작해 보겠습니다.

```bash
sudo systemctl start nfs-server
```

```text
14:38:17      <- read starts
inventaire du depot
rc=0
14:38:38      <- end, 21 seconds later
```

읽기 작업이 올바른 내용과 반환 코드 0으로 **정상** 완료되었습니다. 바로 이것이 `hard` 마운트의 목적입니다. 대기 시간이 제한 없이 길어질 수 있다는 대가를 치르는 대신, 데이터 손실도 없고 애플리케이션에 오류가 전파되지도 않습니다.

> **응답이 막힌 `hard` 마운트는 거기에 접근하는 모든 작업을 멈추게 만듭니다.** 대기하는 동안 `df`, `ls`, `umount`는 물론 해당 마운트 지점을 탐색하는 셸 자동 완성까지 줄줄이 멈춰 버립니다. 운영 서버에서는 연결이 끊긴 NFS 항목 하나 때문에 해당 공유를 직접 쓰지 않는 서비스까지 마비될 수 있습니다.

서버를 다시 시작할 수 없을 때는 어떻게 빠져나와야 할까요? 서버가 중지되어 있고 읽기 프로세스가 마운트를 붙잡고 있는 상태에서 두 가지 방법을 시험해 보겠습니다. 먼저 `umount -f`는 프로세스가 여전히 마운트 지점을 점유하고 있기 때문에 즉시 실패합니다.

```bash
sudo umount -f /mnt/depot
```

```text
umount.nfs4: /mnt/depot: device is busy
```

```text
real	0m0.019s      (return code 16)
```

반면 `umount -l`(*lazy*)은 프로세스가 끝나기를 기다리지 않고 디렉터리 트리에서 마운트 지점을 분리하며, 18초 뒤에 제어를 반환합니다.

```bash
sudo umount -l /mnt/depot
```

```text
real	0m18.077s     (return code 0)
```

대응 순서를 기억해 두세요. 가능하다면 서버를 재시작하고, 안 되면 `umount -f`, 최후의 수단으로 `umount -l`을 사용합니다. `-l`은 문제를 해결하는 것이 아니라 감추기만 하므로, 이미 막혀 있던 프로세스들은 여전히 대기 상태로 남습니다.

#### 연계 가이드와 실제 머신의 차이: `kill -9` 동작 여부

연계 가이드에서는 `hard` 마운트 때문에 `D` 상태로 막힌 프로세스는 종료할 수 없으며 "`kill -9`도 효과가 없다"고 설명합니다. 그러나 이 머신에서는 다르게 동작합니다.

```bash
sudo kill -9 18756
```

```text
process gone after 1s
```

두 번 테스트해도 결과는 같았습니다. 프로세스가 아무것도 출력하지 않은 채 약 1초 만에 종료됩니다. 최신 NFS 클라이언트의 RPC 대기는 *killable* 속성을 가져 치명적 시그널로 중단될 수 있기 때문입니다. 다만 모든 연산이나 모든 커널에서 항상 그런 것은 아니며, 이번 테스트는 루프백 인터페이스에서 서버를 중지해 깔끔한 연결 거부가 발생한 상황이지 네트워크가 패킷을 조용히 삼켜 버리는 상황이 아니었습니다. 따라서 신중한 결론을 기억하세요. `kill -9`가 작동할 **수도** 있지만 거기에 의존해서는 안 되며, 특히 이를 근거로 `hard` 옵션을 가볍게 선택해서는 안 됩니다.

#### `soft`: 일정 시간 후 오류 반환

```bash
sudo mount -t nfs -o soft,timeo=30,retrans=2,actimeo=0 \
  127.0.0.1:/srv/partage-demo /mnt/depot
sudo systemctl stop nfs-server
time cat /mnt/depot/bienvenue.txt
```

```text
cat: /mnt/depot/bienvenue.txt: Input/output error

real	0m18.085s
```

이번에는 호출이 **제어를 반환**하며 18초 만에 입출력 오류를 출력합니다. 단순 계산과의 차이에 주목하세요. `timeo=30`은 3초(단위가 **0.1초**)이고 `retrans=2`는 재전송 2회를 의미하므로 단순 계산으로는 9초가 될 것 같지만, 실제로는 NFSv4 클라이언트가 이 값들 위에 자체 재시도 로직을 추가로 적용합니다. 추정하지 말고 직접 측정해 확인하세요.

마운트 해제 역시 같은 지연 시간 뒤에 정상적으로 완료됩니다.

```bash
time sudo umount /mnt/depot
```

```text
real	0m18.130s
```

#### 어떤 옵션을 선택해야 하는가

| 옵션 | 서버 장애 시 동작 | 용도 |
|---|---|---|
| `hard` (기본값) | 무기한 대기, 서버 복구 시 손실 없이 재개 | 쓰기 작업이 있는 모든 환경, 운영 환경 |
| `soft` | 제한 시간 초과 후 입출력 오류 반환 | 중요도가 낮은 읽기 작업, 반드시 응답을 반환해야 하는 스크립트 |
| `timeo=n` | 재전송 전 대기 시간(**0.1초** 단위) | `soft`로 바꾸기 전에 먼저 조정 |
| `retrans=n` | 포기 또는 경고 전 재전송 횟수 | 위와 동일 |

연계 가이드의 입장은 명확하며 `nfs(5)` 매뉴얼도 이를 뒷받침합니다. `soft`는 쓰기가 실제로 실패했는데도 애플리케이션은 성공했다고 믿게 되는 **조용한 데이터 손상(silent corruption)** 위험을 안고 있습니다. 기본값인 `hard`를 유지하고, 대기 시간이 우려된다면 `timeo`와 `retrans`를 조정하세요. 반면 장애 시뮬레이션 테스트를 할 때는 나중에 정리조차 못 하고 묶이는 상황을 피하기 위해 `soft`를 쓰면 유용합니다.

### 마운트를 영구적으로 유지하기

수동으로 실행한 `mount`는 재부팅 후 유지되지 않습니다. `/etc/fstab` 항목은 로컬 디스크와 동일한 문법을 따르며, 첫 번째 필드만 원격 리소스라는 점이 다릅니다.

```text title="/etc/fstab"
127.0.0.1:/srv/partage-demo /mnt/depot nfs _netdev,nofail,defaults 0 0
```

여섯 개의 필드는 순서대로 원본(`<server>:/<exported path>`), 마운트 지점, 파일 시스템 유형, 옵션, 그리고 dump와 fsck용 `0 0`입니다(네트워크 공유는 로컬에서 백업하거나 파일 시스템 검사를 수행하지 않습니다).

**편집하기 전에 반드시 백업하세요.** `fstab`의 실수는 다음 부팅 시 대가를 치르게 됩니다.

```bash
sudo cp -a /etc/fstab /root/fstab.bak
```

그런 다음 아래 순서대로 검증하고 적용합니다.

```bash
sudo systemctl daemon-reload   # systemd가 fstab을 다시 읽도록 갱신
sudo findmnt --verify          # 구문 검증
sudo mount -a                  # 재부팅 없이 즉시 적용
findmnt -no SOURCE,TARGET,FSTYPE /mnt/depot
```

```text
127.0.0.1:/srv/partage-demo /mnt/depot nfs4
```

`mount -a`는 여러 번 다시 실행해도 안전합니다. 공유가 이미 마운트된 상태에서 한 번 더 실행하면 아무 작업도 하지 않고 0을 반환합니다.

`daemon-reload`를 빼먹으면 `findmnt --verify`가 이를 알려 줍니다.

```text
0 parse errors   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload
, 0 errors, 1 warning
```

> **`findmnt --verify`는 경고만 출력할 뿐 최종 판정을 내리지 않습니다.** 파일 시스템 유형에 오타(`nfs` 대신 `nsf`)가 있어도 `[W] nsf seems unsupported by the current kernel` 경고를 출력할 뿐 **여전히 종료 코드 0으로 종료합니다.** 실제로 오류를 잡아내는 것은 `mount -a`이며, `mount: /mnt/depot: unknown filesystem type 'nsf'.` 메시지와 함께 종료 코드 32로 실패합니다. 경고를 읽을 때는 `findmnt --verify`, 실제 동작을 증명할 때는 `mount -a`를 함께 사용하세요.

### `_netdev`와 `nofail`: 실제로 하는 일

이 두 옵션이 존재하는 이유는 단순합니다. 부팅 시점에 NFS 항목은 외부 머신에 의존하는 마운트 지점이기 때문입니다.

**연결할 수 없는 서버가 초래하는 대기 시간**을 직접 측정해 보겠습니다.

```bash
time sudo mount -t nfs 192.0.2.1:/srv/partage-demo /mnt/injoignable
```

```text
mount.nfs: Connection timed out for 192.0.2.1:/srv/partage-demo on /mnt/injoignable

real	3m2.042s
```

포기하기까지 3분이 걸립니다. `nfs(5)` 매뉴얼에서는 포그라운드 마운트의 기본값을 `retry=2`(2분)라고 안내하지만, 마지막 시도가 재시도 창이 끝난 뒤 자체 타임아웃을 모두 소진하기 때문에 실제로 측정되는 대기 시간은 더 깁니다. `retry=0`을 주면 같은 명령이 9초 만에 종료됩니다.

**`_netdev` 옵션은 해당 마운트를 네트워크 마운트로 분류합니다.** 머신에 설치된 `systemd.mount(5)` 매뉴얼에도 명확히 설명되어 있습니다.

```text
_netdev
    Normally the file system type is used to determine if a mount is a
    "network mount", i.e. if it should only be started after the network is
    available. Using this option overrides this detection and specifies that
    the mount requires network.

    Network mount units are ordered between remote-fs-pre.target and
    remote-fs.target, instead of local-fs-pre.target and local-fs.target.
    They also pull in network-online.target and are ordered after it and
    network.target.
```

재부팅하지 않고도 systemd가 `fstab`에서 생성한 유닛을 읽어 직접 확인할 수 있습니다.

```bash
sudo systemctl daemon-reload
systemctl show mnt-depot.mount -p After -p Wants
```

```text
Wants=network-online.target
After=network.target -.mount system.slice remote-fs-pre.target nfs-server.service network-online.target systemd-journald.socket
```

> **연계 가이드와의 차이점.** 연계 가이드에서는 `_netdev`가 없으면 "부팅이 멈춰 있을 수 있다"며 필수 옵션처럼 소개합니다. 하지만 이 머신에서는 `_netdev` **없이** 같은 줄을 작성해도 `Wants=network-online.target`, `network-online.target` 이후 및 `remote-fs.target` 이전 순서 지정까지 완전히 동일한 종속성이 생성됩니다. 앞서 인용한 매뉴얼 내용과도 일치합니다. **네트워크 유형으로 이미 알려진** 파일 시스템은 자동 감지만으로 충분하며 `_netdev`는 이를 재확인할 뿐입니다. 그래도 이 옵션은 여전히 유용하며 시험에서도 요구됩니다. systemd가 스스로 유추할 수 없는 **네트워크 전송 계층 위의 로컬 파일 시스템**(예: iSCSI 볼륨 위의 `ext4`)에서는 반드시 필요하고, 설정의 의도를 명확히 문서화해 주기 때문입니다. 무엇이 바뀌고 무엇이 바뀌지 않는지 정확히 이해한 상태에서 작성하세요.

**`nofail` 옵션은 마운트 실패가 치명적인 오류인지 결정합니다.** 부팅 동작을 실제로 바꾸는 것은 `_netdev`가 아니라 바로 이 옵션이며, 그 차이는 `remote-fs.target`의 종속성에서 바로 확인할 수 있습니다. `nofail`이 없을 때는 다음과 같습니다.

```text
Requires=mnt-injoignable.mount
```

`nofail`을 추가하면 다음과 같이 바뀝니다.

```text
Requires=
Wants=... mnt-injoignable.mount ...
```

마운트 유닛이 `Requires`에서 `Wants`로 이동해, 마운트가 실패하더라도 타깃 전체가 실패하지 않게 됩니다. 단, `nofail`은 **대기 시간** 자체를 없애 주지는 않으며 실패의 치명성만 제거합니다. 참고로 단독 `mount` 명령과 달리 systemd는 이 대기 시간에 상한을 둡니다.

```bash
systemctl show mnt-injoignable.mount -p TimeoutUSec
```

```text
TimeoutUSec=1min 30s
```

> **NFS 항목을 절대 재부팅으로 테스트하지 마세요.** `mount -a`와 `findmnt --verify`로 위험 없이 동일한 사항을 검증할 수 있으며, 나머지 부팅 종속성은 `systemctl show <unit>.mount`로 증명할 수 있습니다. 미심쩍은 `fstab`으로 재부팅하면 연결할 수 없는 항목 하나당 1분 30초씩 기다려야 하고, `nofail`이 빠져 있다면 머신이 성능 저하(degraded) 상태로 올라옵니다. 재부팅을 해 봐야 위 명령어들이 더 빠르게 알려 주는 것 이상을 얻을 수는 없습니다.

### 대안: 요청 시 자동 마운트(on-demand)

부팅 시점에 공유가 꼭 필요하지 않다면 부팅 때 마운트하는 대신 최초 접근 시 마운트되도록 구성할 수 있습니다.

```text title="/etc/fstab"
127.0.0.1:/srv/partage-demo /mnt/depot nfs _netdev,noauto,x-systemd.automount 0 0
```

```bash
sudo systemctl daemon-reload
sudo systemctl start mnt-depot.automount
findmnt -no TARGET,FSTYPE /mnt/depot
```

```text
/mnt/depot autofs
```

접근이 일어나기 전에는 마운트 지점이 `autofs` 상태입니다. 아무 연결도 맺지 않으므로 부팅 과정에서 누구도 기다리지 않습니다. 이제 처음 접근해 보겠습니다.

```bash
cat /mnt/depot/bienvenue.txt
findmnt -no SOURCE,TARGET,FSTYPE /mnt/depot
```

```text
inventaire du depot
systemd-1                   /mnt/depot autofs
127.0.0.1:/srv/partage-demo /mnt/depot nfs4
```

`autofs` 위에 NFS 마운트가 자동으로 겹쳐졌습니다. 다만 주의할 점이 있습니다. `noauto`가 지정되어 있으므로 누군가 접근하기 전에는 실제로 마운트되지 않습니다. 따라서 `mount -a` 이후 **활성** 마운트 상태를 요구하는 검증 항목은 이 방식으로는 통과할 수 없습니다.

### 내보내기 경로가 예상과 다를 때

서버 측 설정에는 클라이언트 쪽에서 드러나는 함정이 하나 숨어 있습니다. `fsid=0`으로 NFSv4 내보내기 루트를 추가해 보겠습니다.

```text title="/etc/exports"
/srv                127.0.0.0/8(rw,sync,fsid=0,crossmnt,no_subtree_check)
/srv/partage-demo   127.0.0.0/8(rw,sync,no_subtree_check)
```

세 가지 마운트 명령을 실행해 측정한 서로 다른 세 가지 결과입니다.

```bash
sudo mount -t nfs  127.0.0.1:/srv/partage-demo /mnt/depot && nfsstat -m
```

```text
/mnt/depot from 127.0.0.1:/srv/partage-demo
 Flags:	rw,relatime,vers=3,...,mountvers=3,mountport=20048,mountproto=udp,...
```

마운트는 **성공**했지만 **NFSv3** 버전으로 연결되었습니다. 아무런 경고도 뜨지 않으므로 `nfsstat -m`에서 `vers=3`을 직접 읽어 내야만 알 수 있습니다.

```bash
sudo mount -t nfs  127.0.0.1:/partage-demo /mnt/depot && nfsstat -m
```

```text
/mnt/depot from 127.0.0.1:/partage-demo
 Flags:	rw,relatime,vers=4.2,...
```

**`fsid=0` 루트를 기준으로 한 상대 경로**를 지정해야 비로소 NFSv4.2로 마운트됩니다.

```bash
sudo mount -t nfs4 127.0.0.1:/srv/partage-demo /mnt/depot
```

```text
mount.nfs4: mounting 127.0.0.1:/srv/partage-demo failed, reason given by server: No such file or directory
```

전체 경로에 `nfs4`를 강제 지정하면 실패 원인이 명확하게 드러납니다. NFSv4에서는 모든 경로가 `fsid=0`으로 선언한 루트 기준의 상대 경로이므로 해당 전체 경로는 존재하지 않습니다.

꼭 기억해 두세요. `fsid=0`은 **클라이언트**가 내보내기 경로를 지정하는 방식 자체를 바꿉니다. `/etc/exports`에 `fsid=0`이 없을 때(이 강의 초반의 구성)는 전체 경로가 그대로 작동하며 곧바로 NFSv4.2로 연결됩니다. 어떤 경우든 `showmount -e`는 서버의 **시스템** 경로를 나열할 뿐 NFSv4 클라이언트가 요청해야 할 상대 경로를 항상 보여 주는 것은 아니므로, 마운트할 때마다 `nfsstat -m`으로 실제 협상된 버전을 확인하세요.

### 방화벽과 SELinux

시연 머신에서는 루프백 인터페이스를 통해 마운트했기 때문에 방화벽 설정이 필요 없었지만, 활성 영역에는 NFS 서비스가 포함되어 있지 않습니다.

```bash
sudo firewall-cmd --list-services
```

```text
cockpit dhcpv6-client ssh
```

```bash
sudo firewall-cmd --info-service=nfs
```

```text
nfs
  ports: 2049/tcp
```

따라서 **원격** 클라이언트가 접속하려면 서버 측 방화벽에서 해당 서비스를 허용해야 합니다.

```bash
sudo firewall-cmd --add-service=nfs --permanent
sudo firewall-cmd --reload
sudo firewall-cmd --list-services
```

```text
cockpit dhcpv6-client nfs ssh
```

클라이언트 측에서는 아무것도 열 필요가 없습니다. 앞서 관찰한 연결이 클라이언트(출발지 포트 967)에서 서버의 2049번 포트로 나가므로 연결을 시작하는 쪽이 클라이언트이기 때문입니다.

위의 모든 테스트 동안 SELinux는 강제(`Enforcing`) 모드를 유지하면서도 아무것도 차단하지 않았습니다. 다만 제한된(confined) 애플리케이션이 NFS 공유를 읽을 때는 SELinux가 개입할 수 있습니다. 이때 유닉스 파일 권한으로는 설명되지 않는 `Permission denied`가 증상으로 나타나며, 가장 먼저 실행해야 할 점검 명령은 여전히 `sudo ausearch -m AVC -ts recent`입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `showmount -e <server>`가 응답하지 않음 | NFS 서비스가 중지되었거나 서버 측에서 2049번 포트가 차단됨 |
| 3분 후 `mount.nfs: Connection timed out` 발생 | 서버에 도달할 수 없음. IP 주소, 라우팅, 방화벽 확인 |
| `mount.nfs: access denied by server` | `/etc/exports` 항목에 클라이언트 주소가 포함되어 있지 않음 |
| `mount.nfs4: ... No such file or directory` | 잘못된 내보내기 경로이거나 `fsid=0` 루트 때문에 상대 경로를 써야 하는 상황 |
| `mount: unknown filesystem type 'nsf'` | `fstab`의 파일 시스템 유형 오타. `mount -a`가 종료 코드 32로 실패 |
| 마운트는 되지만 `vers=3`으로 연결됨 | 버전 협상이 하위 버전으로 내려감. `nfsstat -m`으로 확인하고 `-t nfs4` 또는 `vers=4.2`로 강제 지정 |
| 클라이언트에는 `rw`로 보이지만 쓰기가 거부됨 | 서버 측 내보내기가 `ro`로 설정됨. 서버에서 `exportfs -v` 확인 |
| 생성한 파일 소유자가 `nobody`로 표시됨 | `root_squash`(기본값) 동작: 클라이언트의 UID 0이 익명 사용자로 매핑됨 |
| `df`, `ls`, `umount`가 멈춰 있음 | 서버 응답이 끊긴 `hard` 마운트. 서버 재시작, 불가능하면 `umount -f` 후 `umount -l` 순서로 시도 |
| `umount -f` 실행 시 `device is busy`(코드 16) 반환 | 프로세스가 아직 마운트 지점을 점유 중. `umount -l`로 진행 |
| 네트워크 공유에서 `Input/output error` 발생 | `soft` 마운트 시간 초과. 서버가 응답하지 않음 |
| 재부팅하면 공유가 사라짐 | `/etc/fstab`에 항목이 등록되지 않음 |
| `findmnt --verify`는 통과하지만 `mount -a`가 실패함 | `--verify`는 경고만 출력하고 0으로 종료함. `mount -a`의 반환 코드를 신뢰해야 함 |
| 부팅이 1분 30초 동안 멈춰 있음 | 도달할 수 없는 NFS 항목 존재. systemd가 마운트 대기를 `TimeoutUSec`(기본 1분 30초)으로 제한 |
| 부팅 후 `remote-fs.target`이 실패 상태임 | NFS 항목이 `nofail` **없이** 실패함: 타깃이 해당 마운트를 `Requires`로 선언함 |
| `fstab`을 수정했는데 systemd가 변경을 무시함 | `sudo systemctl daemon-reload` 미실행 |
| `Stale file handle` | `exportfs -ra` 없이 내보내기 설정이 변경됨. 서버에 다시 적용한 뒤 재마운트 |

모든 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo umount /mnt/depot /mnt/archives
sudo cp -a /root/fstab.bak /etc/fstab      # 백업 파일 복원
sudo systemctl daemon-reload
sudo systemctl disable --now nfs-server
sudo rm -rf /srv/partage-demo /srv/archives-demo /mnt/depot /mnt/archives
sudo truncate -s 0 /etc/exports            # 또는 본인의 백업 파일 복원
sudo exportfs -ra
```

남아 있는 항목이 없는지 확인하세요.

```bash
findmnt -t nfs,nfs4     # 아무 출력도 없어야 정상
sudo exportfs -v        # 아무 출력도 없어야 정상
```
