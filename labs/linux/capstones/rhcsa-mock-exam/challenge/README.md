# 실전 시험 조건의 RHCSA EX200

## 상황

**새롭게 프로비저닝된 RHEL 계열 머신 2대**와 **180분**의 시간이 주어집니다. 이 캡스톤은
실제 EX200 시험을 그대로 재현합니다. 입력한 명령어 자체가 아니라 시스템의 최종 상태를
기준으로 채점하며, 모든 실기 과제의 결과는 **재부팅 후에도 유지**되어야 합니다.

- **`alma-rhcsa-1.lab`** (서버)에서는 15개 과제를 수행합니다. 파티셔닝과 LVM, XFS,
  스왑, 셸 스크립트, 사용자/그룹 및 ACL, 정적 네트워크, systemd 유닛과 타이머,
  SELinux(컨텍스트, 불리언, 포트), 소프트웨어 설치가 포함됩니다.
- **`alma-rhcsa-2.lab`** (클라이언트)에서는 서버와 연동되는 5개 과제를 수행합니다.
  NFS 공유 마운트, 시간 서버 동기화, 서버로의 키 전용 SSH 접속, 그리고 알 수 없는
  root 비밀번호 복구입니다.

두 가지 영역은 의도적으로 **채점 대상에서 제외**했습니다. 바로 NFS 공유 내보내기(export)와
시간 서버 구축입니다. EX200 공식 출제 목표는 공유 마운트와 시간 **클라이언트** 구성만
요구하므로, 두 서버 측 서비스는 실습 환경에서 미리 제공됩니다.

합격 기준은 **70/100점**이며 힌트는 제공되지 않습니다. 실제 시험 당일과 마찬가지로
`man`, `--help`, `/usr/share/doc/`만 활용할 수 있습니다.

## RHCSA 캡스톤 — EX200 모의시험

**형식**: 20개 과제, 100점 만점, VM 2대, 180분.
**합격 기준**: 70/100점. **힌트**는 제공되지 않습니다.

## 실습 머신 2대

| 호스트 | 초기 IP | 역할 |
|---|---|---|
| `alma-rhcsa-1.lab` | DHCP (가변) | 주 서버, 15개 과제 |
| `alma-rhcsa-2.lab` | DHCP (가변) | 클라이언트, 서버 연동 5개 과제 |

`dsoxlab ssh alma-rhcsa-1.lab` (클라이언트는 `alma-rhcsa-2.lab`) 명령으로 접속하세요.
기본 계정은 비밀번호 없이 sudo를 사용할 수 있는 `student`입니다.

모든 변경 사항은 **재부팅 후에도 영구적으로 유지**되어야 합니다. 영속성 설정 없이
일회성 런타임 명령으로만 적용되어 `reboot` 이후 유지되지 않는 구성은 인정되지 않습니다.

---

## 섹션 A — 스토리지 및 파일 시스템

### 과제 1 — 추가 디스크 파티셔닝 (4 pts)

`alma-rhcsa-1`에 `/dev/vdb` 디스크(10 GiB)가 연결되어 있습니다. GPT 파티션 테이블과
파티션 2개를 생성하세요.

- `/dev/vdb1`: 4 GiB, 레이블 `lvm-data`
- `/dev/vdb2`: 4 GiB, 레이블 `swap-extra`

### 과제 2 — LVM 생성 및 `/data` 마운트 (6 pts)

`/dev/vdb1`에 다음을 구성하세요.

- 볼륨 그룹(VG) `vgapp` 생성
- **3 GiB** 크기의 논리 볼륨(LV) `lvdata` 생성
- **XFS** 파일 시스템으로 포맷
- 장치 경로가 아닌 **UUID** 기준으로 부팅 시 `/data`에 마운트되도록 설정

### 과제 3 — `lvdata` 3.5 GiB 온라인 확장 (5 pts)

`lvdata` 크기를 **3.5 GiB**로 확장하세요. **마운트 해제나 재부팅 없이** XFS 파일 시스템에
새 크기가 즉시 반영되어야 합니다.

### 과제 4 — 512 MiB 스왑 파일 구성 (4 pts)

512 MiB 크기의 `/swapfile`을 생성해 스왑으로 활성화하고, 부팅 시에도 유지되도록
구성하세요. 전체 스왑 크기(`free -m`)가 약 512 MiB 증가해야 합니다.

---

## 섹션 A 추가 — 셸 스크립트

### 과제 5 — `/usr/local/bin/rapport-groupe.sh` 작성 (6 pts)

`alma-rhcsa-1`에서 **첫 번째 인자로 그룹 이름을 받아** 해당 그룹 구성원들의 홈 디렉터리
존재 여부를 보고하는 스크립트를 작성하세요.

- 정확한 경로: `/usr/local/bin/rapport-groupe.sh` (실행 권한 부여)
- **인자가 없는 경우**: 표준 출력에 아무것도 출력하지 않고 종료 코드 **2**를 반환합니다.
- **존재하지 않는 그룹인 경우**: 표준 출력에 아무것도 출력하지 않고 종료 코드 **3**을 반환합니다.
- **존재하는 그룹인 경우**: 표준 출력에 **구성원당 한 줄씩** 출력합니다. 홈 디렉터리가
  존재하면 `user:OK`, 존재하지 않으면 `user:ABSENT` 형식으로 출력하고 종료 코드 **0**을
  반환합니다.

동작을 검증할 수 있도록 구성원 3명이 속한 `evaluation` 그룹이 미리 준비되어 있습니다.
출력 줄의 순서는 채점하지 않으며, 각 줄의 내용만 검증합니다.

구현 방식에는 제약이 없습니다. 스크립트 작성 방식이 아니라 출력 결과와 종료 코드만으로
채점합니다.

---

## 섹션 B — 사용자, 그룹, 권한

### 과제 6 — `appuser` 계정 생성 및 비밀번호 만료 정책 설정 (5 pts)

다음 조건으로 `appuser` 계정을 생성하세요.

- UID: 정확히 **1500**
- 셸: `/bin/bash`
- 비밀번호 만료 정책(password aging): 만료 주기 **60일**, 만료 전 경고 **7일**
- 초기 비밀번호 없음 (키 기반 로그인 전용)

### 과제 7 — 공유 `developers` 그룹 구성 (5 pts)

GID가 2000인 `developers` 그룹을 생성하세요.

- `devuser` 사용자(UID 자동 할당)를 생성하고, `devuser`와 `appuser`를 `developers`
  그룹에 추가하세요.
- 다음 조건으로 `/srv/shared` 디렉터리를 생성하세요.
  - 소유자 `root`, 소유 그룹 `developers`
  - 권한 `2775` (setgid 활성화 → 새로 생성되는 모든 파일이 그룹을 상속)
  - 그룹 구성원은 누구나 쓰기 가능하며, 모든 사용자가 읽기 가능

### 과제 8 — `/var/log/myapp.log` POSIX ACL 설정 (4 pts)

`/var/log/myapp.log` 파일이 이미 존재합니다(`root:root`, 모드 `0600`). 파일의 기본
소유자/그룹/모드는 **변경하지 않은 채**, POSIX ACL을 통해 `appuser`에게 **rwx** 권한을
부여하세요.

`getfacl /var/log/myapp.log` 출력에 `user:appuser:rwx` 줄이 표시되어야 합니다.

---

## 섹션 C — 네트워킹

### 과제 9 — `srv-1` 정적 IP, 호스트명, firewalld 포트 설정 (6 pts)

`alma-rhcsa-1`에서 다음을 구성하세요.

- **네트워크 설정 고정**: 관리 연결이 아직 DHCP 상태입니다. **머신이 현재 할당받은 IP
  주소를 그대로 유지한 채** **영구 정적** 구성(`manual`)으로 전환하세요. 이때 현재 IP
  주소, 게이트웨이 **`10.10.30.1`**, 네트워크 DNS **`10.10.30.1`** 설정을 명시해야 하며,
  재부팅 후에도 유지되어야 합니다.

  > 현재 주소를 그대로 유지하세요. 주소를 변경하면 본인의 접속은 물론 채점기의 연결도
  > 끊어집니다. 실제 서버에서도 기존 주소를 그대로 고정합니다. 여기서도 똑같은 작업이며
  > 똑같은 함정이 있습니다. 적용하지 않은 `nmcli con mod` 설정이나 수동으로 입력한
  > `ip addr` 명령은 재부팅 후 유지되지 않습니다.
- 영구 호스트명: **`srv-rhcsa-1.lab`**
- firewalld public 영역에서 **8080/tcp** 포트를 영구적으로 개방

### 과제 17 — 클라이언트 `srv-2` 네트워크 설정 (4 pts)

`alma-rhcsa-2`에서 다음을 구성하세요.

- 머신이 현재 할당받은 IP 주소를 그대로 유지한 채, 게이트웨이 **`10.10.30.1`** 및
  네트워크 DNS **`10.10.30.1`** 설정과 함께 **네트워크 설정을 영구 정적(`manual`)으로
  고정**하세요.
- 영구 호스트명: **`srv-rhcsa-2.lab`**

---

## 섹션 D — 서비스 및 작업 예약

### 과제 10 — systemd 유닛 `myapp.service` 구성 (5 pts)

`alma-rhcsa-1`에서 무한 루프를 실행하는 `/usr/local/bin/myapp.sh` 스크립트를 작성하세요
(`/usr/local/bin/myapp.sh`에 bash 셔뱅(shebang)과 `while true; do sleep 30; done` 작성).

다음 조건으로 `myapp.service` 유닛을 생성하세요.

- `Type=simple`
- `ExecStart=/usr/local/bin/myapp.sh`
- `Restart=on-failure`
- `User=appuser`
- **부팅 시 자동 시작** 설정
- 검증 시점에 서비스가 활성(running) 상태여야 함

### 과제 11 — systemd 타이머 `weekly-backup.timer` 구성 (4 pts)

`alma-rhcsa-1`에서 다음 유닛을 생성하세요.

- `/usr/local/bin/weekly-backup.sh`를 실행하는 `weekly-backup.service` (이 스크립트도
  직접 작성하며, 단순히 `date >> /var/log/backup.log`를 실행하도록 구성하면 됩니다)
- 매주 **일요일 03:00**에 해당 서비스를 트리거하는 영구적인(persistent) `weekly-backup.timer`
- 타이머는 **활성(active)** 상태이며 **부팅 시 활성화(enabled)** 상태여야 함

### 과제 12 — `srv-2` 시간 동기화 클라이언트 설정 (4 pts)

`alma-rhcsa-1`은 이미 실습 네트워크에 시간 서비스를 제공하고 있습니다. `alma-rhcsa-2`가
이 서버와 시간을 동기화하도록 구성하세요.

- `chronyd`가 **`alma-rhcsa-1.lab`을 시간 소스로 사용**하도록 설정
- 서비스 **활성(active) 및 부팅 시 활성화(enabled)**
- `chronyc sources` 실행 시 빈 목록이 아니라 해당 시간 소스가 표시되어야 함

---

## 섹션 E — SELinux 및 보안

### 과제 13 — `/var/www/html/index.html` SELinux 컨텍스트 복원 (4 pts)

`alma-rhcsa-1`의 `/var/www/html/index.html` 파일은 존재하지만 잘못된 SELinux 컨텍스트를
가지고 있습니다. `httpd_t`가 파일을 읽을 수 있도록 표준 컨텍스트(`httpd_sys_content_t`)로
복원하세요.

### 과제 14 — SELinux 불리언 `httpd_can_network_connect` 활성화 (5 pts)

SELinux 불리언(boolean) `httpd_can_network_connect`를 **영구적으로**(재부팅 후에도
유지되도록) 활성화하세요.

### 과제 15 — SELinux 포트 레이블 8888/tcp 지정 (5 pts)

**8888/tcp** 포트에 **`http_port_t`** SELinux 레이블을 영구적으로 추가하세요.

`semanage port -l | grep http_port_t` 출력에 8888이 포함되어야 합니다.

### 과제 19 — SSH 키 전용 인증 `srv-2 → srv-1/appuser` (7 pts)

`alma-rhcsa-2`에서 다음을 구성하세요.

- `appuser` 계정의 ed25519 키를 `~/.ssh/id_ed25519`에 암호 문구 없이(NoPass) 생성하세요
  (과제 6에서 `srv-2`에도 계정을 만들었다면 그대로 사용하고, 없다면 UID 1500으로 로컬에
  생성하세요).
- 공개 키를 `appuser@alma-rhcsa-1.lab:~/.ssh/authorized_keys`에 등록하세요.
- `srv-2`에서 `ssh appuser@<srv-1> hostname` 실행 시 **비밀번호 프롬프트 없이**
  `srv-rhcsa-1.lab`이 출력되어야 합니다.
- `alma-rhcsa-2`의 `/etc/ssh/sshd_config`에서 **`PasswordAuthentication no`** 설정으로
  비밀번호 인증을 영구 비활성화하고 sshd를 다시 불러오세요.

---

## 섹션 F — 클라이언트 네트워크 스토리지

### 과제 18 — `srv-2` 부팅 시 NFS 마운트 구성 (6 pts)

`alma-rhcsa-1`에서 이미 NFS 공유를 내보내고 있습니다. 이를 `alma-rhcsa-2`에 마운트하세요.

- 마운트 지점: `/mnt/share`
- 소스: `alma-rhcsa-1.lab:/srv/nfs-public`
- `/etc/fstab`에 `_netdev` 옵션을 사용해 부팅 시 영구 마운트되도록 설정 (서버가 중단되어도
  부팅이 막히지 않도록 `nofail` 옵션을 함께 지정하는 것을 권장합니다)

`mountpoint /mnt/share` 실행 시 `is a mountpoint`가 반환되어야 하며, 내부 콘텐츠를 읽을 수
있어야 합니다.

---

## 섹션 G — 소프트웨어 및 부팅 복구

### 과제 16 — DNF로 `tree` 설치 및 Flatpak `org.gnome.Calculator` 설치 (5 pts)

`alma-rhcsa-1`에서 다음을 수행하세요.

- `dnf`를 통해 **`tree`** 패키지를 설치하세요 (기본 리포지토리에 없다면 EPEL에서 설치하며,
  필요 시 `epel-release` 리포지토리를 활성화하세요).
- Flatpak **`flathub`** 리포지토리 접근을 구성하세요.
- Flathub에서 **`org.gnome.Calculator`** 앱을 설치하세요 (사용자 단위가 아닌 시스템 전역
  설치).

### 과제 20 — `rd.break`로 `srv-2` root 비밀번호 재설정 (6 pts)

`alma-rhcsa-2`의 root 비밀번호는 초기 설정 시 무작위로 지정되어 **알 수 없는 상태**입니다.
표준 RHCSA 절차에 따라 비밀번호를 재설정하세요.

1. VM 재부팅
2. GRUB 메뉴에서 부팅 중단 (`e` 키 입력)
3. `linux …` 줄 끝에 `rd.break` 추가
4. 부팅 진행 (Ctrl+X)
5. `mount -o remount,rw /sysroot`
6. `chroot /sysroot`
7. `passwd root` → 새 비밀번호 설정: **`SecureP@ss2026!`**
8. `touch /.autorelabel` (생략하면 재부팅 후 SELinux가 비밀번호 파일 접근을 차단함)
9. 셸 종료 후 재부팅

검증 기준: `alma-rhcsa-1` 또는 로컬에서 새 비밀번호로 `ssh root@alma-rhcsa-2.lab` 접속이
성공해야 합니다.

---

## 실전 전략 팁

- **작업 순서**: 먼저 **부팅 시 영속성이 필요한 과제**(1~9, 17번)를 처리한 뒤 서비스를
  구성하세요. root 비밀번호 재설정(과제 20)은 재부팅을 2회 요구하므로 **가장 마지막**에
  수행하세요.
- **임시 설정 금지**: 모든 항목은 재부팅 후에도 유지되도록 구성해야 합니다.
  `/etc/sshd_config`를 수정했다면 `systemctl restart sshd`를 실행하고, `firewalld`를
  수정했다면 `--permanent`를 추가한 뒤 `--reload`를 실행하세요.
- **최종 점검**: `dsoxlab check`를 실행하기 전에 VM 2대를 모두 재부팅해 영속성을 직접
  확인하세요.
- **인터넷 검색 불가**: `dsoxlab check` 테스트는 작업 경로가 아니라 **관찰 가능한 시스템
  상태**를 검증합니다. `man`, `--help`, `/usr/share/doc/`만 활용할 수 있습니다.

---

## 검증

```bash
dsoxlab check rhcsa-mock-exam       # 실시간 점수 확인 (기록에 저장하지 않음)
dsoxlab submit rhcsa-mock-exam       # 최종 제출 (이력에 기록)
```

점수 출력에는 완료한 각 과제의 배점이 표시됩니다. **70/100점 이상이면 합격**입니다.
