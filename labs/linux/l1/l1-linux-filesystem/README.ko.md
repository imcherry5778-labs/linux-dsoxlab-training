# 실습 — 표준 파일 시스템 계층 구조(FHS)

## 핵심 복습

[**Linux 파일 시스템 계층 구조: 각 디렉터리의 역할**](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/filesystem-hierarchy/) (영문)

**FHS**(Filesystem Hierarchy Standard)는 Linux에서 각 유형의 파일을 어느 위치에 보관할지 정해 놓은 표준 규약입니다. 연계 가이드에서는 이를 건물의 층별 안내도에 비유합니다. 층마다 용도가 정해져 있어 안내도를 알고 있으면 원하는 곳을 한 번에 찾을 수 있습니다. 이 실습은 디렉터리 목록을 통째로 암기하는 것이 아니라, 실제 시스템 관리 현장에서 "이 파일은 어디에 두어야 하는가?"와 "이 파일은 어디에서 찾아야 하는가?"를 명확히 판단해 주는 핵심 **구분 기준**을 익히는 데 초점을 맞춥니다.

경로 표기법은 `l1-paths-absolute-relative`에서, `ls -l`·`file`·`stat` 출력 읽는 법은 `l1-navigate-filesystem`에서 다루므로 여기서는 반복하지 않습니다.

## 개념 및 실습 강의

아래 예제에서는 실제 시스템 디렉터리를 **읽기 전용**으로 탐색합니다. 실제 챌린지에서는 다른 위치를 다루므로 아래 예제가 정답을 그대로 옮겨 적는 내용은 아닙니다. 이 강의의 어떤 명령도 `sudo`가 필요하지 않으며, 디스크에 아무것도 쓰지 않습니다.

여기에 수록된 모든 출력 결과는 **Ubuntu 24.04.2 LTS**, 커널 `6.8.0-134-generic`, `ls (GNU coreutils) 9.4` 환경에서 기록했습니다. 이 환경 정보가 중요한 이유는 FHS가 표준이기는 해도 배포판과 버전에 따라 실제 적용 방식이 조금씩 다르기 때문입니다. 여러분의 머신에서는 날짜, 크기, 일부 항목이 다르게 보일 수 있습니다. 같은 명령을 직접 실행해 비교해 보세요.

### 루트 디렉터리(`/`)와 그 출력이 말해 주는 것

모든 경로는 `/`에서 시작합니다. 명령 하나면 전체 지도를 한눈에 볼 수 있습니다.

```bash
ls -l /
```

```text
lrwxrwxrwx   1 root root          7 avril 22  2024 bin -> usr/bin
drwxr-xr-x   2 root root       4096 févr. 26  2024 bin.usr-is-merged
drwxr-xr-x   5 root root       4096 juil. 18 06:31 boot
drwxr-xr-x  20 root root       4660 juil. 21 12:33 dev
drwxr-xr-x 128 root root      12288 juil. 22 06:25 etc
[...]
lrwxrwxrwx   1 root root          7 avril 22  2024 lib -> usr/lib
drwxr-xr-x   2 root root       4096 août  27  2024 media
drwxr-xr-x   6 root root       4096 juil.  2 19:19 mnt
drwxr-xr-x   8 root root       4096 juil.  2 18:34 opt
dr-xr-xr-x 975 root root          0 janv.  1  2022 proc
drwx------  13 root root       4096 juil.  6 08:15 root
drwxr-xr-x  42 root root       1380 juil. 22 18:03 run
lrwxrwxrwx   1 root root          8 avril 22  2024 sbin -> usr/sbin
drwxr-xr-x  13 root root       4096 févr.  5 18:12 snap
drwxr-xr-x   2 root root       4096 août  27  2024 srv
-rw-------   1 root root 4294967296 juil. 11  2025 swap.img
dr-xr-xr-x  13 root root          0 janv.  1  2022 sys
drwxrwxrwt 200 root root      36864 juil. 22 18:04 tmp
drwxr-xr-x  12 root root       4096 août  27  2024 usr
drwxr-xr-x  14 root root       4096 févr. 28 09:05 var
```

세 가지 특징이 눈에 띄며, 어느 하나도 사소한 세부 사항이 아닙니다.

- **루트에는 디렉터리만 있는 것이 아닙니다.** `bin`, `lib`, `sbin`은 첫 번째 열이 `l`로 시작하는 심볼릭 링크입니다. `swap.img`는 `-`로 시작하는 4 GiB 크기의 일반 파일입니다.
- **루트에 있는 모든 항목이 FHS 표준은 아닙니다.** `snap`과 `swap.img`는 Ubuntu가 추가한 항목이고, `bin.usr-is-merged`는 마이그레이션 흔적입니다. FHS는 공통 기반을 정의할 뿐, 시스템에 보이는 모든 항목을 규정하는 것은 아닙니다.
- **`proc`과 `sys`는 크기가 0으로 표시되며** 날짜도 2022년 1월 1일로 고정되어 있습니다. 디스크에 저장된 디렉터리가 아니기 때문입니다. 이 내용은 아래에서 자세히 살펴보겠습니다.

혼동하기 쉬운 이름에 주의하세요. **`/root`는 `/`가 아닙니다.** `/root`는 관리자(root)의 홈 디렉터리이며, `drwx------` 권한 덕분에 관리자 본인만 접근할 수 있습니다.

### usr-merge: `/bin`, `/sbin`, `/lib`은 더 이상 독립 디렉터리가 아닙니다

온라인에 남아 있는 문서의 절반 가까이가 이미 시대에 뒤처져 있는 부분이 바로 여기입니다. 과거에는 `/usr`가 마운트되기 전 부팅 단계에 필요한 바이너리를 `/bin`과 `/sbin`에 두고, 나머지를 `/usr/bin`과 `/usr/sbin`에 나누어 두었습니다. 하지만 이제는 그 분리가 더 이상 필요하지 않아 최신 배포판에서는 이를 통합했습니다. 직접 확인해 보세요.

```bash
ls -ld /bin /sbin /lib /lib64
```

```text
lrwxrwxrwx 1 root root 7 avril 22  2024 /bin -> usr/bin
lrwxrwxrwx 1 root root 7 avril 22  2024 /lib -> usr/lib
lrwxrwxrwx 1 root root 9 avril 22  2024 /lib64 -> usr/lib64
lrwxrwxrwx 1 root root 8 avril 22  2024 /sbin -> usr/sbin
```

네 경로 모두 심볼릭 링크입니다. 이 머신에서 `/bin`과 `/usr/bin`은 **완전히 같은 디렉터리**입니다. 연계 가이드에 따르면 usr-merge로 불리는 이 통합은 Debian 12+, Ubuntu 22.04+, RHEL 9+, Fedora, Arch에 적용되었으며, 반면 Alpine은 기존 분리를 유지하고 있습니다.

따라서 오늘날에도 **여전히 유효한** 구분은 `/` 대 `/usr`가 아니라 `bin` 대 `sbin`입니다. `/usr/bin`에는 모든 사용자가 쓰는 명령이, `/usr/sbin`에는 시스템 관리용 명령(연계 가이드 기준 `fdisk`, `useradd`, `iptables` 등)이 들어 있습니다. 일반 사용자 계정에서 어떤 명령을 찾을 수 없다면, 그 바이너리가 현재 `PATH`에 포함되지 않은 `sbin` 안에 있는 경우가 많습니다.

런타임 상태 디렉터리도 같은 흐름을 거쳤습니다. `/var/run`은 `/run`으로 대체되었으며, 지금은 그저 `/run`을 가리키는 심볼릭 링크일 뿐입니다.

```bash
ls -ld /var/run /var/lock
```

```text
lrwxrwxrwx 1 root root 9 août  27  2024 /var/lock -> /run/lock
lrwxrwxrwx 1 root root 4 août  27  2024 /var/run -> /run
```

오래된 문서의 안내대로 `/var/run`에 PID 파일을 기록하더라도 이 링크 덕분에 동작은 합니다. 하지만 오늘날 직접 지정해야 할 올바른 경로는 `/run`입니다.

### `/usr`, `/usr/local`, `/opt`: 소프트웨어를 설치하는 세 가지 위치

`/usr`는 애플리케이션의 핵심 영역으로, 패키지 관리자가 설치하는 모든 파일이 여기에 배치됩니다.

| 경로 | 용도 (연계 가이드 기준) |
|---|---|
| `/usr/bin/` | 일반 사용자 명령어 |
| `/usr/sbin/` | 시스템 관리 명령어 |
| `/usr/lib/` | 공유 라이브러리 및 지원 파일 |
| `/usr/share/` | 문서 및 아키텍처 독립 데이터 |
| `/usr/local/` | 패키지 관리자 밖에서 **수동으로** 설치한 소프트웨어 |

실제 관리자가 자주 맞닥뜨리는 질문은 *방금 바이너리를 하나 내려받았는데 어디에 두어야 할까?* 하는 것입니다. 해답은 단 하나의 규칙으로 요약됩니다. **절대 `/usr/bin`에는 넣지 마세요.** 다음 패키지 업데이트 때 패키지 관리자가 덮어쓸 수 있기 때문입니다. 대신 서로 다른 관례를 가진 두 위치가 마련되어 있습니다.

- `/usr/local/`은 `/usr`의 구조(`bin`, `sbin`, `lib`, `etc`, `share`)를 그대로 따르며, 단독 바이너리를 배치할 때 사용합니다.
- `/opt/<product>/`는 관련 파일을 자체 디렉터리 하나에 모두 묶어 두는 **독립형(self-contained)** 서드파티 애플리케이션을 배치할 때 사용합니다.

실무에서는 두 위치를 함께 조합해 쓰는 경우가 많으며, 테스트 머신에서도 깔끔한 사례를 볼 수 있습니다.

```bash
ls -l /opt/opentofu ; ls -l /usr/local/bin/tofu
```

```text
total 110740
[...]
-rwxr-xr-x 1 student  student  113348792 janv. 21 17:10 tofu
lrwxrwxrwx 1 root root        18 janv. 31 20:10 /usr/local/bin/tofu -> /opt/opentofu/tofu
```

제품 전체는 `/opt` 아래에 모아 두고, `/usr/local/bin`에 심볼릭 링크 하나만 두어 바로 실행할 수 있게 구성했습니다. 왜 하필 `/usr/local/bin`일까요? 이 디렉터리가 `PATH`에 포함되어 있을 뿐 아니라 시스템 기본 디렉터리보다 **앞에** 놓이기 때문입니다. 이 머신에서 `echo "$PATH"`를 보면 `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin` 순서로 되어 있습니다. `/usr/local/bin`이 `/usr/bin`보다 먼저 검색되므로 직접 설치한 버전이 패키지로 설치된 버전보다 우선 실행됩니다. 이는 의도된 설계이지만, 동시에 전형적인 트러블슈팅 함정이 되기도 합니다.

### `/etc`, `/var`, `/srv`: 설정, 상태, 서비스 데이터

이 세 디렉터리는 서로 다른 세 가지 질문에 답하며, 이를 뒤섞어 쓰는 것이 가장 흔한 분류 실수입니다.

**`/etc`: 관리자가 결정하는 영역입니다.** 편집 가능한 텍스트 형식의 설정 파일만 보관하며, 서비스마다 하위 디렉터리를 하나씩 둡니다. `ls -d /etc/*/`로 목록을 확인할 수 있고, 테스트 머신에서 `ls -d /etc/*/ | wc -l`을 실행하면 `/etc/apache2/`, `/etc/apt/`, `/etc/cron.d/`, `/etc/ssh/`, `/etc/systemd/`를 포함해 총 126개의 디렉터리가 집계됩니다.

연계 가이드의 황금률은 토씨 하나 빼지 말고 기억해 둘 가치가 있습니다. **`/usr/lib/`나 `/usr/share/` 안의 파일은 절대 직접 수정하지 마세요.** 대신 `/etc/` 아래에 복사하거나 재정의(override)해야 합니다. 이 메커니즘의 실제 사례는 다음과 같습니다.

```bash
ls -l /usr/lib/systemd/system/containerd.service /etc/systemd/system/containerd.service.d/
```

```text
-rw-r--r-- 1 root root 1242 déc.  18  2025 /usr/lib/systemd/system/containerd.service

/etc/systemd/system/containerd.service.d/:
total 4
-rw-r--r-- 1 root root 78 janv. 23 10:36 override.conf
```

패키지는 기본 유닛을 `/usr/lib`에 제공하고, 관리자는 이를 `/etc` 아래에서 재정의합니다. 이렇게 두면 패키지 업데이트가 `/usr/lib`의 파일을 교체하더라도 `/etc`의 설정은 손상되지 않고 그대로 유지됩니다.

**`/var`: 머신이 실행되면서 생성하는 영역입니다.** 시스템이 가동되는 동안 크기가 커지고, 내용이 바뀌고, 계속 쌓이는 모든 파일이 여기에 모입니다.

| 경로 | 용도 (연계 가이드 기준) |
|---|---|
| `/var/lib/` | 서비스의 영구 상태 데이터(데이터베이스, 패키지 상태 등) |
| `/var/cache/` | 공간 확보를 위해 비울 수 있는 캐시 데이터 |
| `/var/spool/` | 대기열 데이터(인쇄, 메일, cron 작업 등) |
| `/var/tmp/` | 재부팅 후에도 유지되는 임시 파일 |

`/var/lib`은 "이 서비스가 데이터를 어디에 저장하는가?"에 대한 답입니다. 테스트 머신에서는 `apt`, `containerd`, `docker`, `dpkg`, `libvirt`, `kubelet`처럼 설치된 서비스마다 디렉터리가 하나씩 들어 있습니다. 연계 가이드는 `/var`가 루트 파티션을 공유하는 상태에서 가득 차면 시스템 전체가 멈출 수 있다고 경고합니다. 운영 서버에서 `/var`를 별도 파티션으로 분리하고 `df -h /var`로 점검하는 습관이 바로 이 때문입니다.

**`/srv`: 머신이 외부에 제공하는 데이터 영역입니다.** 서버가 외부에 공개하는 콘텐츠(웹사이트, 저장소, 공유 파일 등)를 둡니다. 세 디렉터리 중 내부 구성을 관리자가 자유롭게 정할 수 있는 유일한 곳이며, 일반 워크스테이션에서는 비어 있는 경우가 많습니다. `ls -A /srv`를 실행했을 때 아무 줄도 출력되지 않으면서 종료 코드 0을 반환한다면, 디렉터리는 존재하지만 안에 아무것도 들어 있지 않다는 뜻입니다. 다만 많은 배포판은 관례상 웹사이트를 여전히 `/var/www`에서 서비스한다는 점도 참고하세요.

### `/tmp`와 `/var/tmp`: 재부팅 후 살아남는 곳은 어디인가

두 디렉터리 모두 모든 사용자가 쓸 수 있으며, 맨 끝에 스티키 비트(`t`)가 설정되어 있어 다른 사람의 파일을 삭제하지 못하도록 막아 줍니다.

```bash
ls -ld /tmp /var/tmp
```

```text
drwxrwxrwt 200 root root 36864 juil. 22 18:04 /tmp
drwxrwxrwt  11 root root  4096 juil. 22 17:47 /var/tmp
```

차이는 **보존 수명**에 있습니다. `/tmp`는 재부팅할 때 비워지지만 `/var/tmp`는 유지됩니다. 흔히 `/tmp`가 RAM에 올라가 있기 때문에 비워진다고 알고 있지만, 이 머신에서는 그렇지 않으며 직접 확인할 수 있습니다.

```bash
df -Th /tmp /var/tmp
```

```text
Filesystem                        Type  Size  Used Avail Use% Mounted on
/dev/mapper/ubuntu--vg-ubuntu--lv ext4  914G  537G  339G  62% /
/dev/mapper/ubuntu--vg-ubuntu--lv ext4  914G  537G  339G  62% /
```

두 디렉터리 모두 루트와 같은 `ext4` 파티션에 있습니다. 즉, 이 머신에서 `/tmp`는 `tmpfs`가 아니지만 그래도 재부팅 시 비워집니다. 선언된 규칙에 따라 `systemd`가 정리 작업을 수행하기 때문입니다.

```bash
grep -Ev '^#|^$' /usr/lib/tmpfiles.d/tmp.conf
systemctl cat systemd-tmpfiles-setup.service | grep ExecStart
```

```text
D /tmp 1777 root root 30d
ExecStart=systemd-tmpfiles --create --remove --boot --exclude-prefix=/dev
```

같은 설정 파일에서 `D /tmp` 줄은 활성화되어 있는 반면 `/var/tmp` 관련 줄은 주석 처리되어 있습니다. 그리고 해당 서비스는 부팅 시 `--remove --boot` 옵션으로 실행됩니다. **실무적인 결론은 변하지 않습니다.** 재부팅 뒤에도 남아 있어야 할 파일은 `/tmp`에 두지 마세요. 또한 스크립트에서 임시 파일을 만들 때는 이름 충돌과 심볼릭 링크 공격을 막기 위해 고정 이름 대신 `mktemp`를 사용하세요.

### `/proc`, `/sys`, `/run`: 디스크에 존재하지 않는 파일

이들은 커널이 실시간으로 만들어 내는 **가상 파일 시스템**입니다. 내부 파일은 디스크에 저장된 내용을 가지지 않으며, `ls -l`에 표시되는 파일 크기에도 실제 의미가 없습니다.

```bash
ls -l /proc/uptime ; cat /proc/uptime ; wc -c /proc/uptime
```

```text
-r--r--r-- 1 root root 0 juil. 14 18:39 /proc/uptime
728281.78 10823041.61
22 /proc/uptime
```

표시된 크기는 0바이트인데 실제로 읽힌 크기는 22바이트입니다. 파일 내용이 읽는 순간 즉석에서 생성되기 때문입니다. 두 숫자는 각각 부팅 이후 경과한 초(seconds)와 모든 CPU 코어의 누적 유휴 시간입니다. `/sys` 쪽에서는 표시되는 크기가 0이 아니라 메모리 페이지 크기인 4096바이트이지만 역시 실제 내용 길이와는 무관합니다. `ls -l /sys/class/net/lo/mtu`는 4096바이트라고 표시하지만, 같은 파일을 `cat`으로 읽으면 `65536`이 나오고 `wc -c`로 세어 보면 6바이트뿐입니다.

이 경로들이 디스크 공간을 전혀 쓰지 않는다는 사실은 명령 한 줄로 증명할 수 있습니다.

```bash
findmnt -t proc,sysfs,tmpfs -o TARGET,SOURCE,FSTYPE,SIZE
```

```text
TARGET     SOURCE  FSTYPE  SIZE
/sys       sysfs   sysfs      0
/proc      proc    proc       0
/run       tmpfs   tmpfs   4,7G
[...]
```

소스가 블록 장치가 아니라 `proc`과 `sysfs` 자체이며 크기도 0입니다. `df -hT /proc /sys`를 실행해도 `Size`, `Used`, `Avail` 열이 모두 0으로 확인됩니다. `/run`은 `tmpfs`, 즉 RAM 기반 파일 시스템으로 서비스의 런타임 상태(PID 파일, 소켓, 잠금 파일)를 담고 있으며 매 부팅마다 빈 상태로 다시 시작합니다.

여기서 연계 가이드의 핵심 규칙이 도출됩니다. **`/proc`와 `/sys`는 절대 백업하지 않습니다.** 루트 전체를 `tar`나 `rsync`로 백업할 때 이 두 디렉터리를 포함하면 쓸모 있는 데이터는 하나도 복사되지 않고 오류나 무한 루프만 발생합니다. 항상 백업 대상에서 제외하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 확인 방법 |
|---|---|---|
| 문서에서는 `/bin`과 `/usr/bin`을 구분하는데 실제로는 차이가 없음 | usr-merge로 두 경로가 동일한 디렉터리를 가리킴 | `ls -ld /bin /sbin /lib` |
| 관리 명령어 실행 시 `command not found` 발생 | 해당 명령어가 `PATH` 밖의 `sbin`에 위치함 | `echo "$PATH"` |
| 수동 설치한 명령어가 무시되고 기존 버전이 실행됨 | `PATH` 순서 문제(`/usr/local/bin`이 우선) | `type -a <command>` |
| 수정한 설정이 적용되지 않음 | `/usr/lib/`에서 직접 수정해 업데이트 시 덮어씌워짐 | `/etc/` 아래에서 재정의 |
| 재부팅 후 파일이 사라짐 | `/tmp`에 파일을 저장함 | `/var/tmp` 사용 |
| `/proc` 안의 파일 크기가 0바이트로 표시됨 | 가상 파일 시스템의 정상 특성 | `cat` 실행 후 `wc -c` 확인 |
| `/` 백업이 실패하거나 끝나지 않음 | `/proc`와 `/sys`를 제외하지 않음 | `findmnt -t proc,sysfs` |
| `df -h /` 여유 공간은 충분한데 `No space left on device` 발생 | `/var`가 별도 파티션으로 분리되어 가득 참 | `df -h /var` |

이 강의의 어떤 명령도 시스템에 파일을 생성하지 않았으므로 따로 정리할 항목은 없습니다.
