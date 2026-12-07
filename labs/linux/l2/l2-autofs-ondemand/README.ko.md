# 실습 — autofs로 온디맨드 마운트 구성

## 핵심 복습

[**autofs 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/autofs/) (영문)

autofs는 경로에 접근할 때만 파일 시스템을 마운트하고, 지정한 `--timeout` 동안 유휴 상태가 지속되면 자동으로 마운트 해제합니다. **마스터 맵**(`/etc/auto.master` 또는 `/etc/auto.master.d/` 내의 파일)은 마운트 지점을 **마운트 맵**에 연결하며, 마운트 맵은 키와 마운트 방식을 `key  -options  source` 형식으로 나열합니다. `systemctl restart autofs` 명령으로 맵을 다시 불러옵니다.

## 개념 및 실습 강의

아래 예제에서는 `/srv/autofs-demo`에 둔 시연용 XFS 이미지와 `/mnt/autofs-demo` 경로를 사용합니다. 실제 챌린지에서는 다른 마운트 지점, 다른 맵 파일, 다른 소스를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다.

아래의 모든 출력 결과는 이 실습의 VM(AlmaLinux 10, `autofs-5.1.9-13.el10.x86_64`)에서 직접 실행해 얻은 것입니다.

### 현재 머신의 상태 확인하기

설정을 작성하기 전에 먼저 머신에 이미 무엇이 있는지 확인하세요.

```bash
rpm -q autofs                 # Debian/Ubuntu에서는 dpkg -l autofs
systemctl is-active autofs
cat /etc/auto.master
ls -la /etc/auto.master.d/
```

초기 상태의 AlmaLinux에는 `/etc/auto.master`가 이미 존재하며, 패키지가 기본으로 제공하는 **두 개의 마운트 지점**(`/misc`와 `/net`)과 해당 디렉터리의 모든 `*.autofs` 파일을 읽어 들이는 포함 구문 `+dir:/etc/auto.master.d`가 들어 있습니다. 이 기본 항목을 직접 작성한 설정으로 착각하지 마세요.

`automount -m`은 마스터 맵과 마운트 맵을 모두 포함해 autofs가 실제로 불러온 설정을 보여 줍니다.

```bash
sudo automount -m
```

```text
Mount point: /misc

source(s):

  instance type(s): file
  map: /etc/auto.misc

  cd | -fstype=iso9660,ro,nosuid,nodev	:/dev/cdrom
```

맵이 "적용되지 않을" 때 가장 먼저 실행해야 할 명령어입니다. 이 출력에 원하는 마운트 지점이 보이지 않는다면 autofs가 해당 설정을 읽지 못한 것입니다.

### 마운트할 소스 준비하기

시연을 위해 XFS로 포맷한 파일 이미지를 디스크처럼 사용합니다. `mkfs.xfs`는 300 MB 미만의 이미지를 거부하므로 512 MiB 크기로 만듭니다.

```bash
sudo mkdir -p /srv/autofs-demo
sudo truncate -s 512M /srv/autofs-demo/archives.img
sudo mkfs.xfs -q /srv/autofs-demo/archives.img
ls -lh /srv/autofs-demo/
```

```text
total 65M
-rw-r--r--. 1 root root 512M Jul 22 13:00 archives.img
```

표시된 크기(`512M`)와 실제 디스크 점유량(`total 65M`)의 차이에 주목하세요. `truncate`는 실제로 데이터가 기록된 공간만 차지하는 희소(sparse) 파일을 생성합니다.

나중에 자동 마운트가 실제로 이 내용을 제공하는지 확인할 수 있도록, 이미지를 수동으로 한 번 마운트해 표시용 파일을 넣어 둡니다.

```bash
sudo mkdir -p /mnt/autofs-demo-seed
sudo mount -o loop /srv/autofs-demo/archives.img /mnt/autofs-demo-seed
echo "inventaire 2026" | sudo tee /mnt/autofs-demo-seed/inventaire.txt
sudo umount /mnt/autofs-demo-seed && sudo rmdir /mnt/autofs-demo-seed
```

### 두 가지 맵 파일

autofs에는 두 개의 파일이 필요하며, 논리적 구성 순서는 언제나 동일합니다.

1. **마스터 맵**은 *어디에* 마운트할지를 정의합니다. 상위 마운트 지점과 맵 파일을 연결합니다. `/etc/auto.master`를 직접 수정하지 말고 자동으로 포함되는 `/etc/auto.master.d/` 아래에 `*.autofs` 파일을 생성하세요.

   ```text
   /parent-mount-point   /etc/map-file   [options]
   ```

2. **마운트 맵**은 *무엇을* 마운트할지를 정의합니다. 마운트 하나당 한 줄씩 `key  -options  source` 형식으로 작성합니다. 여기서 키는 상위 지점 아래에 생성되는 하위 디렉터리 이름이 됩니다. 소스는 로컬 장치(`:/dev/…`), 이미지 파일, 또는 네트워크 공유(`server:/export`)가 될 수 있습니다.

두 파일을 모두 작성해 보겠습니다.

```bash
echo '/mnt/autofs-demo  /etc/auto.autofs-demo  --timeout=30' \
  | sudo tee /etc/auto.master.d/autofs-demo.autofs
echo 'archives  -fstype=xfs,loop  :/srv/autofs-demo/archives.img' \
  | sudo tee /etc/auto.autofs-demo
sudo systemctl restart autofs
```

`loop` 옵션은 `mount`가 이미지 파일을 루프 장치에 연결하도록 지시하며, 소스가 파일일 때만 의미가 있습니다. `--timeout=30`은 30초 동안 접근이 없으면 마운트를 해제합니다.

서비스를 재시작한 뒤 마운트 테이블이 어떻게 바뀌었는지 확인해 보겠습니다.

```bash
mount | grep autofs
```

재시작 전:

```text
/etc/auto.misc on /misc type autofs (rw,relatime,fd=6,pgrp=38113,timeout=300,...,indirect,...)
-hosts on /net type autofs (rw,relatime,fd=9,pgrp=38113,timeout=300,...,indirect,...)
```

재시작 후:

```text
/etc/auto.misc on /misc type autofs (...)
-hosts on /net type autofs (...)
/etc/auto.autofs-demo on /mnt/autofs-demo type autofs (rw,relatime,fd=12,pgrp=38638,timeout=30,minproto=5,maxproto=5,indirect,pipe_ino=104355)
```

이 한 줄에서 세 가지를 읽어 낼 수 있습니다. 첫째, 파일 시스템 유형이 `xfs`가 아니라 **`autofs`입니다**. 아직 실제 데이터는 마운트되지 않았고 트리거만 배치된 상태입니다. 둘째, **`timeout=30` 항목**을 통해 마스터 맵의 옵션이 정상 적용되었음을 알 수 있습니다. 셋째, **`indirect` 표시**는 autofs가 상위 디렉터리를 관리하면서 그 아래에 키 디렉터리를 동적으로 생성함을 뜻합니다.

`/mnt/autofs-demo` 디렉터리는 직접 만든 적이 없습니다. autofs가 마스터 맵을 읽을 때 스스로 생성해 배치합니다.

### 마운트 트리거와 빈 디렉터리의 함정

많은 사람이 여기서 혼란을 겪습니다. 서비스를 재시작한 직후 상위 디렉터리는 **비어 있는** 것처럼 보입니다.

```bash
ls -la /mnt/autofs-demo
```

```text
total 0
drwxr-xr-x. 2 root root  0 Jul 22 13:01 .
drwxr-xr-x. 4 root root 43 Jul 22 13:01 ..
```

`archives` 키의 흔적이 전혀 보이지 않지만 맵 설정은 올바릅니다. 상위 디렉터리에 `ls`를 실행하는 것만으로는 **아무것도 트리거되지 않으며**, 마운트 테이블도 변하지 않습니다.

실제 마운트가 일어나려면 키 이름을 직접 지정해 접근해야 합니다.

```bash
ls -l /mnt/autofs-demo/archives
```

```text
total 4
-rw-r--r--. 1 root root 16 Jul 22 13:00 inventaire.txt
```

이번에는 마운트 테이블이 달라졌습니다.

```bash
mount | grep autofs-demo
```

```text
/etc/auto.autofs-demo on /mnt/autofs-demo type autofs (rw,relatime,...,timeout=30,...,indirect,...)
/srv/autofs-demo/archives.img on /mnt/autofs-demo/archives type xfs (rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota)
```

이번에는 유형이 `xfs`인 **두 번째 줄**이 나타났습니다. 파일 시스템이 실제로 마운트된 것입니다. 이제 상위 디렉터리도 더 이상 비어 있지 않습니다.

```text
drwxr-xr-x. 3 root root  0 Jul 22 13:01 .
drwxr-xr-x. 4 root root 43 Jul 22 13:01 ..
drwxr-xr-x. 2 root root 28 Jul 22 13:00 archives
```

`lsblk`를 보면 그 과정에서 연결된 루프 장치도 함께 표시됩니다.

```text
loop2    7:2    0  512M  0 loop /mnt/autofs-demo/archives
```

> **`findmnt <path>`는 확인하려는 마운트 자체를 트리거해 버립니다.** 이 VM에서 타임아웃이 지난 뒤 `findmnt /mnt/autofs-demo/archives`를 실행하면 아무것도 반환하지 않지만(`rc=1`, 즉 "마운트되지 않음"), **바로 이어서** `grep autofs-demo /proc/self/mounts`를 실행해 보면 XFS 마운트가 활성화되어 있습니다. 경로를 인자로 지정하는 순간 autofs가 깨어났고, `findmnt`는 그 마운트가 완료되기 직전의 테이블을 읽었기 때문입니다. 결과적으로 첫 번째 명령은 "없음", 두 번째 명령은 "마운트됨"이라고 답해 모순처럼 보입니다. 상태를 건드리지 **않고** 관찰하려면 경로에 직접 접근하지 말고 `mount | grep …` 또는 `grep … /proc/self/mounts`로 마운트 테이블만 읽으세요.

상위 디렉터리가 비어 보이는 점이 불편하다면, 마스터 맵에 **`--ghost` 옵션**을 추가해 마운트 전에도 키들이 빈 디렉터리 형태로 보이게 만들 수 있습니다.

```bash
sudo sed -i 's|--timeout=30|--timeout=30 --ghost|' /etc/auto.master.d/autofs-demo.autofs
sudo systemctl restart autofs
ls -la /mnt/autofs-demo
```

```text
total 0
drwxr-xr-x. 5 root root   0 Jul 22 13:08 .
drwxr-xr-x. 9 root root 173 Jul 22 13:08 ..
drwxr-xr-x. 2 root root   0 Jul 22 13:08 archives
drwxr-xr-x. 2 root root   0 Jul 22 13:08 casse
drwxr-xr-x. 2 root root   0 Jul 22 13:08 nouvelle
```

이 출력은 실습 후반부에 맵에 키가 세 개 들어 있던 시점에 기록한 것입니다(`casse`와 `nouvelle`은 이어지는 절에서 등장합니다). 핵심은 다른 곳에 있습니다. 키 이름은 눈에 보이지만 **실제로는 아무것도 마운트되지 않은 상태**입니다. 해당 디렉터리 안에 들어가지 않는 한 `grep autofs-demo/ /proc/self/mounts`는 여전히 아무것도 반환하지 않습니다. 이 디렉터리들은 맵 구성을 보기 쉽게 해 주는 빈 자리 표시일 뿐 실제 마운트가 아닙니다.

마지막으로 기억해 둘 유용한 습관이 있습니다. 간접(indirect) 맵의 상위 디렉터리에는 **쓰기 권한이 없으며**, 오직 autofs만 그 안에 항목을 생성할 수 있습니다.

```bash
sudo mkdir /mnt/autofs-demo/essai
# mkdir: cannot create directory ‘/mnt/autofs-demo/essai’: Permission denied
```

따라서 autofs 마운트 지점에서 `root`로 실행했는데도 `Permission denied`가 발생하더라도 권한 오류가 아닙니다. 지극히 정상적인 동작입니다.

### 자동 마운트 해제

경로에 접근하지 않은 채 타임아웃이 지나기를 기다린 다음, 경로를 직접 언급하지 않고 마운트 테이블만 읽어 보겠습니다.

```bash
sleep 50
grep autofs-demo /proc/self/mounts
```

```text
/etc/auto.autofs-demo /mnt/autofs-demo autofs rw,relatime,fd=12,...,timeout=30,...,indirect,... 0 0
```

`xfs` 줄은 사라지고 `autofs` 줄만 남았습니다. 콘텐츠는 마운트 해제되었고 트리거는 여전히 대기 중입니다. 다시 접근하면 즉시 재마운트됩니다.

단, 정확히 1초 단위까지 맞춰서 마운트 해제될 것이라고 기대하지 마세요. 데몬은 주기적으로 유휴 상태를 검사하며, 그 주기는 상세 출력 모드에서 확인할 수 있습니다.

```text
mounted indirect on /mnt/autofs-demo with timeout 30, freq 8 seconds
```

`--timeout=30` 설정에서는 8초마다 검사가 실행됩니다. 따라서 마지막 접근 이후 30초에서 38초 사이의 어느 시점에 마운트가 해제됩니다.

### 설정 다시 불러오기: `restart` 대신 `reload`

연계 가이드에서는 변경할 때마다 `systemctl restart autofs`를 권장합니다. 하지만 이 VM에서 실제 관찰되는 동작은 더 섬세하며, 그 차이를 알아 두면 큰 도움이 됩니다.

**마운트 맵에 새 키를 추가할 때는 설정을 다시 불러올 필요가 전혀 없습니다.** 한 줄을 추가하고 아무것도 재시작하지 않은 채 바로 접근해 보겠습니다.

```bash
echo 'nouvelle  -fstype=bind  :/srv/autofs-demo/coffres/2025' \
  | sudo tee -a /etc/auto.autofs-demo
ls /mnt/autofs-demo/nouvelle
# bilan.txt
```

데몬이 스스로 맵 파일을 다시 읽습니다. 상세 출력 로그에도 `re-reading map for /mnt/autofs-demo`라고 표시됩니다.

**반면 마스터 맵에 새 마운트 지점을 추가할 때는 반드시 다시 불러오기가 필요합니다.** 새 마운트 지점과 해당 마운트 맵을 추가한 뒤 아무것도 다시 불러오지 않고 접근해 보겠습니다.

```bash
echo '/mnt/autofs-demo-tardif  /etc/auto.autofs-demo-tardif  --timeout=30' \
  | sudo tee -a /etc/auto.master.d/autofs-demo.autofs
echo 'k  -fstype=bind  :/srv/autofs-demo/coffres/2024' \
  | sudo tee /etc/auto.autofs-demo-tardif
ls /mnt/autofs-demo-tardif/k
# ls: cannot access '/mnt/autofs-demo-tardif/k': No such file or directory
```

이때는 `restart`보다 `systemctl reload autofs`로 충분하며 훨씬 안전합니다.

```bash
sudo systemctl reload autofs
ls /mnt/autofs-demo-tardif/k
# bilan.txt
```

두 명령의 차이는 분명합니다. 이미 활성화된 마운트가 있을 때 `reload`는 이를 **유지**하지만, `restart`는 **모두 끊어 버립니다**.

```text
--- avant reload ---
/dev/loop3 /mnt/autofs-demo/archives xfs rw,seclabel,relatime,... 0 0
--- apres reload ---
/dev/loop3 /mnt/autofs-demo/archives xfs rw,seclabel,relatime,... 0 0
--- apres restart ---
(plus rien)
```

사용자들이 autofs 마운트 안에서 작업 중인 운영 서버에서는 `reload`를 써야 작업 중이던 경로의 연결이 갑자기 끊기는 사고를 막을 수 있습니다. AlmaLinux 10에서 `systemctl show -p CanReload autofs`를 실행하면 `CanReload=yes`를 반환합니다.

### 와일드카드 맵: 한 줄로 모든 키 처리하기

사용자별 또는 연도별로 항목을 일일이 한 줄씩 선언하면 관리가 불가능해집니다. `*` 문자는 어떤 키든 받아들이고, `&` 기호는 그 키 값을 소스 경로에 그대로 치환합니다. 연계 가이드에서는 NFS 홈 디렉터리 사례로 설명하지만, 여기서는 별도 서버가 없으므로 로컬 `bind` 마운트로 동일한 동작 원리를 확인해 보겠습니다.

```bash
sudo mkdir -p /srv/autofs-demo/coffres/2024 /srv/autofs-demo/coffres/2025
echo "bilan 2024" | sudo tee /srv/autofs-demo/coffres/2024/bilan.txt
echo "bilan 2025" | sudo tee /srv/autofs-demo/coffres/2025/bilan.txt
echo '/mnt/autofs-demo-coffres  /etc/auto.autofs-demo-coffres  --timeout=30' \
  | sudo tee -a /etc/auto.master.d/autofs-demo.autofs
echo '*  -fstype=bind  :/srv/autofs-demo/coffres/&' \
  | sudo tee /etc/auto.autofs-demo-coffres
sudo systemctl restart autofs
```

어느 키도 개별 선언하지 않았지만 두 키가 필요할 때 각각 독립적으로 마운트됩니다.

```bash
cat /mnt/autofs-demo-coffres/2025/bilan.txt   # bilan 2025
cat /mnt/autofs-demo-coffres/2024/bilan.txt   # bilan 2024
grep autofs-demo-coffres /proc/self/mounts
```

```text
/etc/auto.autofs-demo-coffres /mnt/autofs-demo-coffres autofs ...,indirect,... 0 0
/dev/vda4 /mnt/autofs-demo-coffres/2025 xfs rw,seclabel,relatime,... 0 0
/dev/vda4 /mnt/autofs-demo-coffres/2024 xfs rw,seclabel,relatime,... 0 0
```

주목할 점이 두 가지 있습니다. 표시되는 소스는 실제 데이터를 보관한 디스크인 `/dev/vda4`입니다. `bind` 마운트는 새 장치를 만드는 것이 아니라 기존 디렉터리 트리를 다른 경로에 다시 노출하기 때문입니다. 또한 대응하는 소스가 없는 키에 접근하면 깔끔하게 실패합니다.

```bash
ls /mnt/autofs-demo-coffres/1999
# ls: cannot access '/mnt/autofs-demo-coffres/1999': No such file or directory
```

### 직접(direct) 맵: 공통 상위 디렉터리 없는 절대 경로

마운트 지점들이 공통 상위 디렉터리를 공유하지 않는 경우, 마스터 맵에는 `/-` 기호를 쓰고 마운트 맵에 절대 경로를 직접 적습니다.

```bash
echo '/-  /etc/auto.autofs-demo-direct  --timeout=30' \
  | sudo tee -a /etc/auto.master.d/autofs-demo.autofs
echo '/mnt/autofs-demo-direct  -fstype=bind  :/srv/autofs-demo/coffres/2024' \
  | sudo tee /etc/auto.autofs-demo-direct
sudo systemctl restart autofs
cat /mnt/autofs-demo-direct/bilan.txt   # bilan 2024
```

마운트 테이블에서는 옵션 끝에 붙는 단어로 두 유형을 구분할 수 있습니다.

```text
/etc/auto.autofs-demo        /mnt/autofs-demo        autofs ...,indirect,... 0 0
/etc/auto.autofs-demo-direct /mnt/autofs-demo-direct autofs ...,direct,...   0 0
```

상위 디렉터리 아래에 키를 만들어 내는 방식은 `indirect`, 전체 경로를 직접 선언하는 방식은 `direct`로 표시됩니다. 자신이 실제로 어떤 유형의 맵을 작성했는지 가장 빠르게 확인하는 방법입니다.

### NFS 마운트 구성

온디맨드 NFS 마운트는 autofs의 가장 전통적인 용도이자 RHCSA와 LFCS 시험 모두에서 출제되는 핵심 주제입니다. 설정 방식은 완전히 같고 **소스**만 `server:/export` 경로로 바뀝니다.

```bash
echo '/mnt/nfs  /etc/auto.documents  --timeout=120' \
  | sudo tee /etc/auto.master.d/documents.autofs
echo 'documents  -rw,soft  serveur-nfs.exemple:/srv/nfs/documents' \
  | sudo tee /etc/auto.documents
sudo systemctl restart autofs
```

`soft` 옵션은 서버가 사라졌을 때 프로세스가 무한정 멈춰 있는 상황을 방지합니다. 중요도가 낮은 데이터에만 사용하고, 민감한 쓰기 작업에는 기본값인 `hard`를 유지하세요. NFS 클라이언트 패키지도 필요합니다(RHEL 계열은 `nfs-utils`, Debian 및 Ubuntu는 `nfs-common`).

> **로컬 머신의 NFS 서버로는 실제 NFS 마운트가 되지 않습니다.** 소스가 `localhost`나 자기 자신의 호스트 이름을 가리키면 autofs는 자동으로 **로컬 bind 마운트**로 처리합니다. 이때 `findmnt`에는 `nfs4` 대신 로컬 디스크 유형인 `xfs`가 표시됩니다. 진짜 NFS 마운트를 테스트하려면 **원격** 서버가 필요합니다. 이 내용은 연계 가이드에서 다루는 사항이며, 단독으로 구성된 이 VM에서는 직접 검증할 수 없습니다.

### 마운트가 동작하지 않을 때의 트러블슈팅

경로 접근 시 별다른 설명 없이 `No such file or directory`만 반환될 때 `journalctl -u autofs`는 도움이 되지 않습니다. 이 VM에서는 마운트 실패가 저널에 **아무 흔적도 남기지 않으며**, 저널에는 서비스 시작과 중지 기록만 남기 때문입니다.

정확한 원인을 파악하는 유일한 방법은 연계 가이드에 소개된 절차입니다. 서비스를 중지한 뒤 데몬을 **포그라운드 상세 출력 모드**로 직접 실행하고, **다른 터미널에서** 경로 접근을 트리거하세요.

```bash
# 터미널 1
sudo systemctl stop autofs
sudo automount -f -v

# 터미널 2
ls /mnt/autofs-demo/archives
ls /mnt/autofs-demo/inexistante
```

그러면 터미널 1에 실제로 벌어지는 일이 그대로 출력됩니다.

```text
mounted indirect on /mnt/autofs-demo with timeout 30, freq 8 seconds
attempting to mount entry /mnt/autofs-demo/archives
mounted /mnt/autofs-demo/archives
attempting to mount entry /mnt/autofs-demo/inexistante
key "inexistante" not found in map source(s).
failed to mount /mnt/autofs-demo/inexistante
```

맵에 키가 없는 경우와 소스가 마운트를 거부하는 경우는 서로 다른 메시지를 출력합니다. 존재하지 않는 소스를 지정했을 때는 다음과 같이 나옵니다.

```text
attempting to mount entry /mnt/autofs-demo/casse
mount(generic): failed to mount /srv/autofs-demo/absent.img (type xfs) on /mnt/autofs-demo/casse
failed to mount /mnt/autofs-demo/casse
```

하지만 사용자 화면에서는 두 실패가 모두 `rc=2`의 `No such file or directory`로 똑같이 보입니다. 상세 출력 모드가 꼭 필요한 이유가 바로 이것입니다.

점검을 마친 뒤에는 반드시 데몬을 `Ctrl+C`로 종료하고 `sudo systemctl start autofs`를 실행하세요. 그렇지 않으면 머신에서 어떤 자동 마운트도 더 이상 동작하지 않습니다.

> **데몬 실행과 경로 접근은 반드시 서로 다른 세션에서 수행해야 합니다.** 이 VM에서 `automount -f -v`를 백그라운드로 띄운 뒤 **같은** 스크립트 안에서 `ls`를 실행하면, 완전히 유효한 키인데도 `No such file or directory`가 발생하고 데몬 로그에도 한 줄도 남지 않았습니다. 두 번째 접속에서 접근하자마자 같은 키가 문제없이 마운트되었습니다. 연계 가이드의 설명대로 반드시 두 개의 터미널을 사용하세요.

| 증상 | 추정 원인 |
|---|---|
| 맵이 올바른데도 상위 마운트 지점이 비어 있음 | 정상 동작임. **키**에 직접 접근해야 마운트가 트리거됨. 키 목록을 미리 보려면 `--ghost` 추가 |
| `key "…" not found in map source(s)` | 요청한 키가 마운트 맵에 없음(오타 또는 와일드카드 누락) |
| `mount(generic): failed to mount …` | 소스 경로가 잘못되었거나 `-fstype=` 값이 실제 파일 시스템과 일치하지 않음 |
| `mount` 출력에 마운트 지점이 전혀 나타나지 않음 | 마스터 맵을 다시 불러오지 않음: `systemctl reload autofs` 실행 필요 |
| 새로 추가한 마운트 지점에 접근할 수 없음 | **마스터** 맵에 추가한 항목이므로 마운트 맵의 키와 달리 반드시 다시 불러오기 필요 |
| 상위 디렉터리에서 `root`로 `mkdir` 실행 시 `Permission denied` 발생 | 정상 동작임. 간접 맵의 상위 디렉터리에는 쓰기 불가 |
| `findmnt`는 "마운트 안 됨"이라고 하는데 바로 뒤 `mount`는 "마운트됨"으로 표시 | `findmnt <path>`가 마운트를 트리거함. `mount` 또는 `/proc/self/mounts`로 관찰 필요 |
| NFS 마운트인데 `nfs4` 대신 `xfs` 유형으로 마운트됨 | 소스가 로컬 머신을 가리켜 autofs가 로컬 bind 마운트로 처리함 |
| 트러블슈팅 후 어떤 자동 마운트도 동작하지 않음 | `automount -f -v`를 포그라운드에서 실행하며 서비스가 중지된 상태임: `systemctl start autofs` 실행 필요 |

### 실습 환경 원복

마운트 맵만 삭제해서는 충분하지 않습니다. 마스터 맵이 마운트 지점을 선언하고 있는 한 autofs는 트리거를 유지합니다. 따라서 생성한 순서의 역순으로 파일을 삭제한 뒤 서비스를 재시작합니다.

```bash
sudo rm -f /etc/auto.master.d/autofs-demo.autofs
sudo rm -f /etc/auto.autofs-demo /etc/auto.autofs-demo-coffres \
           /etc/auto.autofs-demo-direct /etc/auto.autofs-demo-tardif
sudo systemctl restart autofs
mount | grep autofs-demo          # 아무것도 출력되지 않아야 함
sudo rm -rf /srv/autofs-demo
```

마지막 `restart`가 핵심이며, 생각보다 더 많은 정리 작업을 수행합니다. 이 명령이 끝나면 `/mnt`는 **완전히 비어 있는 상태**가 됩니다.

```text
total 0
drwxr-xr-x.  2 root root   6 Jul 22 13:13 .
dr-xr-xr-x. 20 root root 258 Jul 22 13:13 ..
```

`rmdir`을 따로 실행할 필요가 없습니다. autofs가 직접 생성했던 디렉터리는 스스로 정리합니다. 또한 루프 장치도 함께 해제하므로, 이미지 파일을 삭제하기 전에 `losetup -a`로 이를 확인할 수 있습니다.
