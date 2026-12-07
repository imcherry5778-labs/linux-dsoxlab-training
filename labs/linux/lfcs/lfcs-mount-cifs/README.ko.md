# 실습 — SMB/CIFS 영구 마운트

## 핵심 복습

[**SMB 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/smb/) (영문)

CIFS 마운트에는 `cifs-utils` 패키지와 인증된 공유가 필요합니다. 기본 형식은
`mount -t cifs //<server>/<share> <mountpoint> -o credentials=<file>`입니다.

운영 환경 수준으로 안전하고 안정적인 마운트를 만들려면 두 가지가 필요합니다.

- `/etc/fstab`에 **`_netdev`** 옵션을 지정하여 네트워크 마운트로 분류합니다.
- `/etc/fstab`은 모든 사용자가 읽을 수 있어 비밀번호를 절대 기록하면 안 되므로,
  `0600` 권한의 **인증 정보 파일(credentials 파일)** (`username=` / `password=` 항목)을 사용합니다.

## 개념 및 실습 강의

아래 예제에서는 SMB 계정 `archiviste`로 `documents` 공유를 `/mnt/documents`에
마운트합니다. 실제 챌린지에서는 다른 공유, 다른 마운트 지점, 다른 계정을 다루게 됩니다.
명령어 한 줄을 그대로 복사하지 말고 전체 절차와 원리를 익히세요. 아래의 모든 출력 결과는
실습 환경과 동일한 이미지인 **Ubuntu 24.04.4** VM(커널 **6.8.0-134-generic**),
**Samba 4.19.5**, **cifs-utils 2:7.0** 환경에서 직접 실행해 얻은 것입니다.

### 환경 구성: 한 머신에 서버와 클라이언트 배치하기

학습할 때는 머신 한 대만으로 충분합니다. 같은 머신에 소규모 Samba 서버를 띄우고
`127.0.0.1`을 통해 접속합니다. `samba` 패키지는 서버를, `cifs-utils`는
클라이언트를 제공하며(여기 포함된 `/sbin/mount.cifs` 헬퍼가 없으면 `mount -t cifs`가
`cannot mount //127.0.0.1/documents read-only.`라는 오해하기 쉬운 오류를 내며 실패합니다.
실제 환경에서 확인된 메시지입니다), `smbclient`는 공유 탐색 도구를 제공합니다.

```bash
sudo apt-get install -y samba cifs-utils smbclient
sudo mkdir -p /srv/documents-demo/rapports
echo "inventaire des documents de l atelier" | sudo tee /srv/documents-demo/note.txt
sudo useradd --system --no-create-home --shell /usr/sbin/nologin archiviste
sudo chown -R archiviste:archiviste /srv/documents-demo   # uid 999, gid 987
```

```ini title="/etc/samba/smb.conf"
[global]
   workgroup = ATELIER
   security = user
   server min protocol = SMB3
   restrict anonymous = 2
[documents]
   path = /srv/documents-demo
   read only = no
   valid users = archiviste
```

SMB 계정은 Unix 계정이 아닙니다. 비밀번호는 `/etc/shadow`가 아니라 Samba 데이터베이스에
저장되며, `smbpasswd`로 설정합니다.

```bash
(echo "Demo-Cifs-2026"; echo "Demo-Cifs-2026") | sudo smbpasswd -a -s archiviste
sudo systemctl restart smbd && ss -tlnp | grep :445
```

```text
Added user archiviste.
LISTEN 0      50           0.0.0.0:445       0.0.0.0:*
```

> **자기 자신에게 마운트해도 실제로 네트워크를 거치나요?** 그렇습니다. 공유가 마운트된
> 상태에서 `ss -tn state established '( sport = :445 or dport = :445 )'`를 실행하면
> `127.0.0.1:445`와 `127.0.0.1:51892` 사이에 실제 TCP 연결이 맺어져 있음을 확인할 수
> 있습니다. 따라서 이어지는 모든 내용은 원격 서버에도 그대로 적용됩니다. 한 가지 한계만
> 있는데, 단일 머신에서는 부팅 시 네트워크가 항상 준비된 상태이므로 이 구성만으로는
> `_netdev`의 효과를 직접 재현할 수 없습니다. 이 부분은 systemd 종속성에서 직접 확인해
> 보겠습니다.

### 공유 목록 확인 후 수동으로 마운트하기

`smbclient -L`은 서버가 제공하는 공유 목록을 출력합니다. 마운트가 실패할 때 가장 먼저
실행해야 하는 명령어입니다. 이 명령이 응답하지 않는다면 서버나 네트워크 쪽 문제이므로
`fstab`을 뒤져 봐야 소용이 없습니다.

```bash
smbclient -L //127.0.0.1 -U archiviste
```

```text
	Sharename       Type      Comment
	---------       ----      -------
	documents       Disk
	IPC$            IPC       IPC Service (Samba 4.19.5-Ubuntu)
```

이제 마운트를 진행해 보겠습니다. 첫 번째 인자의 형식을 기억하세요. 슬래시 두 개로 시작하는
**`//server/share`** 형식이며, 시스템 경로는 **쓰지 않습니다**. `server:/exported/path`처럼
내보낸 경로를 적는 NFS와 달리 CIFS는 공유 이름만 인식합니다.

```bash
sudo mkdir -p /mnt/documents
sudo mount -t cifs //127.0.0.1/documents /mnt/documents \
  -o username=archiviste,password=Demo-Cifs-2026
findmnt /mnt/documents
```

```text
TARGET         SOURCE                FSTYPE OPTIONS
/mnt/documents //127.0.0.1/documents cifs   rw,relatime,vers=3.1.1,[...],username=archiviste,
uid=0,noforceuid,gid=0,noforcegid,addr=127.0.0.1,file_mode=0755,dir_mode=0755,soft,nounix,[...]
```

이 옵션 줄에는 세 가지 핵심 정보가 담겨 있습니다. 협상된 프로토콜 버전(`vers=3.1.1`),
파일에 강제 적용된 소유자 신원(`uid=0`, `gid=0`), 그리고 표시되는 권한(`file_mode=0755`)입니다.
아래에서 각각 자세히 살펴보겠습니다.

### `/etc/fstab`에 비밀번호를 두면 안 되는 이유

이 주제의 핵심 보안 포인트는 명령어 한 줄로 설명됩니다.
`stat -c "%a %U:%G" /etc/fstab` 명령을 실행하면 **`644 root:root`** 결과가 반환됩니다.

`/etc/fstab`은 **모든 사용자**가 읽을 수 있으며, 실제로 그렇게 되어 있어야 합니다.
`mount`, `findmnt` 및 여러 시스템 도구가 별도 권한 없이 이 파일을 읽기 때문입니다.
따라서 `password=` 옵션을 직접 적어 두면 머신의 모든 사용자에게 SMB 계정 비밀번호가
그대로 노출됩니다. 일반 계정으로 확인해 보면 다음과 같습니다.

```bash
sudo -u stagiaire grep -o 'password=[^,]*' /etc/fstab
```

```text
password=Demo-Cifs-2026 0 0
```

실무의 모범 사례이자 시험에서 요구하는 방식은 `man mount.cifs`에 정의된 형식(`username=`,
`password=`, 선택적으로 `domain=`)으로 **인증 정보 파일(credentials 파일)** 을 작성하고
`0600` 권한으로 보호하는 것입니다.

```bash
printf 'username=archiviste\npassword=Demo-Cifs-2026\ndomain=ATELIER\n' \
  | sudo tee /etc/atelier-smb.cred > /dev/null
sudo chmod 0600 /etc/atelier-smb.cred && ls -l /etc/atelier-smb.cred
sudo -u stagiaire cat /etc/atelier-smb.cred
```

```text
-rw------- 1 root root 59 Jul 22 18:30 /etc/atelier-smb.cred
cat: /etc/atelier-smb.cred: Permission denied
```

이제 `/etc/fstab`에는 `credentials=/etc/atelier-smb.cred`만 기록하면 됩니다. 파일 경로는
공개되어도 파일 내용은 보호됩니다. 작성할 때 주의해야 할 함정이 두 가지 있습니다. 값 주변에
**따옴표를 쓰지 마세요** (`password="Demo-Cifs-2026"`처럼 쓰면 따옴표까지 비밀번호 문자로
인식되어 `mount error(13): Permission denied` 오류가 발생합니다). 또한 `=` 기호 앞뒤에
**공백을 넣지 마세요**.

### 파일의 소유자는 누구일까요? `uid`, `gid`, `file_mode`, `dir_mode`

가장 헷갈리기 쉬우면서도 CIFS와 NFS를 근본적으로 갈라놓는 부분입니다. 앞에서 마운트한
동일한 파일을 서버 측에서 볼 때와 마운트를 통해 볼 때 어떻게 다른지 비교해 보겠습니다.

```bash
ls -ln /srv/documents-demo      # 서버 측
ls -ln /mnt/documents           # 마운트를 통한 조회
```

```text
-rw-r--r-- 1 999 987   38 Jul 22 18:30 note.txt      <- server
-rwxr-xr-x 1   0   0   38 Jul 22 18:30 note.txt      <- client
```

소유자(999)가 `root`로 바뀌었고, `0644` 권한이 `0755`로 바뀌어 보입니다. 서버에서는
아무것도 바뀌지 않았습니다. 클라이언트 측 표시가 **처음부터 임의로 만들어져** 보여지는
것입니다. 그 결과 비특권 사용자는 아무것도 쓸 수 없게 됩니다(`touch: cannot touch
'/mnt/documents/essai-ansible.txt': Permission denied`).

**이유는 무엇일까요?** SMB 프로토콜은 POSIX 신원 정보를 전달하지 않습니다. 클라이언트는
SMB 계정으로 **인증된 세션**을 열고, 서버는 그 계정에 대해 자체 권한 규칙을 적용할 뿐
클라이언트가 어떤 UID로 표시해야 하는지는 알려 주지 않습니다. 그래서 CIFS 클라이언트가
로컬 신원을 임의로 부여하며, 기본값은 `uid=0`입니다(`man mount.cifs`: "*sets the uid
that will own all files [...] when the server does not provide ownership information.
[...] the default is uid 0*"). 반면 NFS는 정반대로 숫자 UID와 GID를 그대로 전달하므로
반대 현상(`root_squash`로 인해 파일 소유자가 `nobody`로 표시됨)이 나타납니다.
NFS에는 없는 `uid=` / `gid=` / `file_mode=` / `dir_mode=` 옵션이 CIFS에 존재하는 이유가
바로 이것입니다.

이제 표시될 소유자 신원을 지정해 다시 마운트해 보겠습니다.

```bash
sudo umount /mnt/documents
sudo mount -t cifs //127.0.0.1/documents /mnt/documents \
  -o credentials=/etc/atelier-smb.cred,uid=ansible,gid=ansible
ls -l /mnt/documents ; touch /mnt/documents/essai-ansible.txt ; echo "rc=$?"
```

```text
-rwxr-xr-x 1 ansible ansible 38 Jul 22 18:30 note.txt
rc=0
```

쓰기가 정상적으로 성공합니다. 하지만 **서버 측에서** 같은 파일을 확인해 보세요.

```text
-rwxr--r-- 1 999 987 0 Jul 22 18:30 /srv/documents-demo/essai-ansible.txt
```

파일 소유자는 `ansible`이 아니라 SMB 세션 계정인 `archiviste`입니다. 다음 원칙을 반드시
기억하세요. **`uid=` 옵션은 클라이언트 화면에 보이는 값만 바꿀 뿐이며, 서버 측에서는 모든
작업이 인증된 계정으로 수행됩니다.** 이것은 접근 제어가 아니라 겉모습을 입히는 장치이며,
`findmnt` 출력에서도 옵션이 `uid=0,noforceuid`에서 `uid=1001,forceuid`로 바뀐 것을 통해
확인할 수 있습니다. `file_mode=`와 `dir_mode=` 역시 권한을 같은 방식으로 표시합니다.

```bash
sudo mount -t cifs //127.0.0.1/documents /mnt/documents \
  -o credentials=/etc/atelier-smb.cred,uid=ansible,gid=ansible,file_mode=0640,dir_mode=0750
ls -l /mnt/documents ; chmod 0600 /mnt/documents/note.txt ; echo "rc=$?"
ls -l /mnt/documents/note.txt
```

```text
-rw-r----- 1 ansible ansible 38 Jul 22 18:30 note.txt
drwxr-x--- 2 ansible ansible  0 Jul 22 18:30 rapports
rc=0
-rw-r----- 1 ansible ansible 38 Jul 22 18:30 note.txt      <- unchanged
```

`chmod`는 **반환 코드 0으로 끝나면서도 아무것도 바꾸지 않습니다.** Unix 확장이 없는
상태(마운트가 `nounix` 모드)에서는 표시되는 권한이 `file_mode` 값으로 고정되며,
클라이언트와 서버 모두 변경되지 않습니다. 미리 알아 두지 않으면 한 시간은 족히 헤맬 수 있는
조용한 실패 사례입니다.

### 마운트를 영구적으로 설정하기: `_netdev`와 `nofail`

**편집하기 전에 `/etc/fstab`을 반드시 백업하세요** (`sudo cp -a /etc/fstab
/root/fstab.avant-cifs`). 여기서 발생한 실수는 다음 부팅 때 그대로 대가를 치르게 됩니다.

```text title="/etc/fstab"
//127.0.0.1/documents /mnt/documents cifs _netdev,nofail,credentials=/etc/atelier-smb.cred,uid=ansible,gid=ansible,file_mode=0640,dir_mode=0750 0 0
```

로컬 디스크와 마찬가지로 여섯 개의 필드로 구성됩니다. 소스 `//server/share`, 마운트 지점,
유형 `cifs`, 옵션, 그리고 `0 0`(네트워크 공유는 로컬에서 백업하거나 검사하지 않음)입니다.
그런 다음 아래 순서대로 검증하고 적용하세요.

```bash
sudo systemctl daemon-reload    # systemd가 fstab을 다시 읽도록 갱신
sudo findmnt --verify           # 구문 검사
sudo mount -a                   # 재부팅 없이 즉시 적용
findmnt -no SOURCE,TARGET,FSTYPE /mnt/documents
```

```text
Success, no errors or warnings detected
//127.0.0.1/documents /mnt/documents cifs
```

`mount -a`는 여러 번 다시 실행해도 안전합니다. 공유가 이미 마운트된 상태에서 다시 실행하면
아무 작업도 하지 않고 0을 반환합니다.

> **`fstab` 항목을 테스트할 때 절대 재부팅하지 마세요.** `findmnt --verify`로 구문을
> 확인하고, `mount -a`로 실제로 마운트되는지 검증하며, 나머지는 `systemctl show <unit>.mount`로
> 확인할 수 있습니다. 의심스러운 항목을 둔 채 재부팅하면 연결할 수 없는 항목 하나당 1분 30초씩
> 대기해야 하며, `nofail`이 빠져 있으면 머신이 저하 상태(degraded)로 부팅됩니다.

**`nofail`이 바꾸는 동작**은 옵션을 넣었을 때와 뺐을 때 `systemctl show remote-fs.target
-p Requires -p Wants`를 비교해 보면 명확히 드러납니다.

```text
with nofail:     Requires=                       Wants=mnt-documents.mount
without nofail:  Requires=mnt-documents.mount    Wants=
```

마운트가 `Requires`에서 `Wants`로 이동합니다. 덕분에 마운트가 실패해도 해당 타깃까지
연쇄 실패하지 않으므로 부팅이 저하 상태로 빠지지 않습니다. 대기 시간 자체는 남아 있지만
상한이 제한됩니다(`systemctl show mnt-documents.mount -p TimeoutUSec`의 출력은
`TimeoutUSec=1min 30s`).

**`_netdev`가 바꾸는 동작**은 이 머신에서는 측정 가능한 차이가 없습니다. 옵션을 넣었을 때와
뺐을 때 `systemctl show -p Wants -p After`를 비교하면 둘 다 동일하게
`Wants=network-online.target`을 반환하며, `network-online.target`과 `remote-fs-pre.target`
이후로 정렬됩니다. `nfs`와 마찬가지로 systemd가 `cifs`를 이미 네트워크 파일 시스템으로
인식해 자동으로 분류하기 때문입니다. 그럼에도 `_netdev`는 반드시 명시하세요. LFCS 시험에서
이 옵션을 요구하며 설정 의도를 명확히 문서화해 줄 뿐 아니라, 네트워크 전송 계층 위에 **로컬**
파일 시스템이 올라가는 경우(예: systemd가 추측할 수 없는 iSCSI 볼륨 위의 `ext4`)에는
필수적으로 필요합니다.

### 프로토콜 버전(다이얼렉트): `vers=3.0`을 강제하지 마세요

연계 가이드에서는 자동 협상 대신 "SMB3를 강제"하기 위해 `-o vers=3.0`을 권고하고 있습니다.
하지만 이 머신에서는 **그 권고가 오히려 역효과를 냅니다.** `credentials=/etc/atelier-smb.cred,vers=3.0`으로
마운트를 시도하면 실패하며, `dmesg`가 정확한 원인을 알려 줍니다.

```text
mount error(95): Operation not supported
CIFS: VFS: \\127.0.0.1 Dialect not supported by server.
```

이 거부의 원인은 머신에 설치된 두 매뉴얼 페이지에서 확인할 수 있습니다. `man mount.cifs`에는
"*If no dialect is specified on mount `vers=default` is used*"라고 명시되어 있으며, 이는
양쪽이 지원하는 **가장 높은 공통 버전**(여기서는 3.0보다 더 최신인 **3.1.1**)을 자동
협상합니다. 그리고 `man smb.conf`를 보면 `server min protocol`의 `SMB3` 값은 `SMB3_11`,
즉 SMB 3.1.1의 별칭입니다. 따라서 이처럼 보안이 강화된 서버는 SMB 3.0.0을 거부합니다.
`server min protocol = SMB3_00`으로 낮추면 같은 `vers=3.0` 옵션이 정상 통과합니다.

결론은 **버전을 자동 협상하도록 두는 것**입니다. 협상된 다이얼렉트는 마운트 옵션
(`findmnt -no OPTIONS /mnt/documents` 출력의 `vers=3.1.1`)에서 확인하거나, `man mount.cifs`가
안내하는 커널 파일에서 직접 확인할 수 있습니다.

```bash
sudo grep Dialect /proc/fs/cifs/DebugData      # Dialect 0x311 = SMB 3.1.1
```

버전을 강제 지정하는 것은 구형 서버에 맞춰 **낮춰야** 할 때만 사용하며, 높이기 위해 쓰지
마세요. 참고로 `vers=1.0`(역사적인 본래 의미의 "CIFS"이자 EternalBlue 취약점의 대상인
SMB1) 역시 이 서버에서는 동일한 오류 95로 단호히 거부됩니다.

### 문제 해결 (트러블슈팅) 및 초기 상태 원복

`mount error(N)` 오류가 발생하면 `sudo dmesg | tail -3`을 확인하세요. 오류 코드는
모호하지만 커널 메시지는 원인을 정확히 짚어 줍니다.

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `cannot mount ... read-only.` | `/sbin/mount.cifs` 헬퍼 없음(`cifs-utils` 패키지 미설치) | `cifs-utils` 패키지 설치 |
| `mount error(13): Permission denied`, dmesg `STATUS_LOGON_FAILURE` | 잘못된 인증 정보 또는 인증 정보 파일 내 따옴표 포함 | 따옴표 없이 파일 수정 |
| `mount error(2)`, dmesg `BAD_NETWORK_NAME` | 존재하지 않는 공유 이름 | `smbclient -L //<server> -U <user>`로 확인 |
| `error 2 opening credential file ...` | 잘못된 `credentials=` 경로 | 경로 확인(반환 코드 2) |
| `mount error(95)`, dmesg `Dialect not supported` | `vers=`가 `server min protocol`과 호환되지 않음 | `vers=` 제거 후 자동 협상 사용 |
| `mount error(113): could not connect` | 서버에 연결 불가(이 네트워크에서 6초 측정) | 경로, IP 주소, 방화벽, 445 포트 확인 |
| 모든 파일이 `root` 소유로 표시됨 | CIFS 클라이언트 기본값 `uid=0` | `uid=`/`gid=` 옵션 추가 |
| `chmod`가 0을 반환하지만 아무 변화 없음 | `nounix` 마운트: 권한이 `file_mode`에서 결정됨 | `file_mode=`/`dir_mode=` 조정 |
| 재부팅 후 공유가 사라짐 | `/etc/fstab`에 항목 미등록 | 항목 추가 후 `mount -a`로 검증 |
| 일반 사용자가 SMB 비밀번호를 읽을 수 있음 | `/etc/fstab`(권한 644)에 `password=` 직접 기재 | `0600` 권한의 인증 정보 파일 사용 |

모든 실습 구성을 원복할 때는 마운트 해제, 편집 **전** 백업본으로 `/etc/fstab` 복원, 인증
정보 파일 삭제, 서버 중지 순서로 진행하세요. SMB 계정 삭제도 잊지 마세요. `userdel`은
Samba 데이터베이스에서 계정을 지우지 않으므로 `smbpasswd -x`로 직접 제거해야 합니다.

```bash
sudo umount /mnt/documents
sudo cp -a /root/fstab.avant-cifs /etc/fstab && sudo systemctl daemon-reload
sudo shred -u /etc/atelier-smb.cred          # 비밀번호 파일은 단순 rm 대신 완전 삭제
sudo systemctl disable --now smbd nmbd
sudo rm -rf /srv/documents-demo /mnt/documents
sudo smbpasswd -x archiviste && sudo userdel archiviste
findmnt -t cifs ; sudo pdbedit -L            # 아무 출력도 없어야 정상
```
