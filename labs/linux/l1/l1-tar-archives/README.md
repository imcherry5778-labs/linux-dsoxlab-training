# 실습 — tar, gzip, bzip2

## 핵심 복습

[**아카이브 및 압축 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/archive-compress/) (영문)

`tar`는 여러 파일을 하나의 아카이브로 묶으며, 압축은 별도의 옵션으로 지정합니다(`z`는 gzip, `j`는 bzip2). 자주 쓰는 핵심 동작은 `c`(생성), `t`(목록 조회), `x`(추출)입니다. `-f`로 아카이브 파일 이름을 지정하고 `-C`로 추출 대상 디렉터리를 설정하며, 뒤에 특정 항목 이름을 지정하면 해당 파일 하나만 선택 추출합니다.

## 개념 및 실습 강의

아래 예제에서는 `stock.csv`, `fournisseurs.json`, `historique.log`가 들어 있는 `inventaire/` 디렉터리를 대상으로 실습합니다. 실제 챌린지에서는 다른 파일, 다른 아카이브, 다른 이름을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 여기에 실린 모든 출력 결과는 GNU tar 1.35가 설치된 AlmaLinux 10에서 직접 실행해 얻은 것입니다.

### 아카이빙과 압축은 다릅니다

연계 가이드에서도 두 개념을 명확히 구분합니다. **아카이빙**은 여러 파일을 하나로 묶는 작업이고, **압축**은 데이터 크기를 줄이는 작업입니다. 서로 다른 두 작업이며, `tar`만 단독으로 실행하면 첫 번째 작업만 수행합니다. 네 줄의 명령어로 이를 바로 확인할 수 있습니다.

```bash
du -sb inventaire
tar cf stock.tar inventaire
tar czf stock.tar.gz inventaire
ls -l stock.tar stock.tar.gz
```

```text
162	inventaire
-rw-r--r--. 1 ansible ansible 10240 Jul 22 14:20 stock.tar
-rw-r--r--. 1 ansible ansible   338 Jul 22 14:20 stock.tar.gz
```

162바이트짜리 데이터를 묶었더니 **10,240바이트** 크기의 `tar` 아카이브가 만들어졌습니다. 원본 내용보다 60배나 큽니다. `tar`는 항목마다 512바이트 헤더를 기록하고 남는 공간을 0으로 채워 넣기 때문입니다. 최종 크기는 항상 10,240바이트의 배수로 올림 처리되며, 파일 수가 다른 디렉터리를 아카이빙해 보면 이를 확인할 수 있습니다.

```text
  1 file      -> 10240 bytes
  5 files     -> 10240 bytes
 30 files     -> 40960 bytes
```

여기에 `z` 옵션을 추가하면 파일 크기가 338바이트로 줄어듭니다. 크기를 줄이는 것은 아카이빙이 아니라 압축입니다.

단일 파일에서도 비슷한 의외의 결과가 나타납니다.

```bash
ls -l historique.log
gzip -k historique.log
ls -l historique.log.gz
```

```text
-rw-r--r--. 1 ansible ansible 55 Jul 22 14:16 historique.log
-rw-r--r--. 1 ansible ansible 78 Jul 22 14:16 historique.log.gz
```

55바이트 파일이 압축 후 오히려 78바이트가 되었습니다. 아주 작은 데이터에서는 `gzip` 형식의 헤더가 절약되는 크기보다 더 크기 때문입니다. 압축 효과는 최소 몇 킬로바이트 이상일 때부터 본격적으로 나타납니다.

`gzip -k`는 원본 파일을 보존하지만, **`-k` 없이는 `gzip`이 원본 파일을 대체하며** 원본이 사라집니다. 연계 가이드에서도 강조하는 핵심 주의 사항이며, `bzip2`, `xz`, `zstd`에도 똑같이 적용됩니다. 원래대로 되돌리려면 `gunzip fichier.gz` 또는 `gzip -d fichier.gz`를 실행합니다.

### 세 가지 핵심 동작과 아카이브의 실제 내용

`c`는 생성, `t`는 목록 조회, `x`는 추출입니다. 이 세 동작은 상호 배타적이므로 하나의 `tar` 명령어에는 반드시 하나만 들어가야 합니다. `-f`는 아카이브 파일 이름을 지정하며, 바로 뒤에 해당 파일 이름이 이어져야 합니다.

목록 조회는 디스크에 아무런 변경도 가하지 않으므로, 어떤 아카이브든 추출하기 **전에** 반드시 먼저 수행해야 할 작업입니다.

```bash
tar tf stock.tar
```

```text
inventaire/
inventaire/stock.csv
inventaire/fournisseurs.json
inventaire/historique.log
```

`v`를 추가하면 `ls -l`과 유사한 상세 목록이 출력됩니다.

```bash
tar tvf stock.tar.gz
```

```text
drwxr-xr-x ansible/ansible   0 2026-07-22 14:20 inventaire/
-rw-r--r-- ansible/ansible  57 2026-07-22 14:20 inventaire/stock.csv
-rw-r--r-- ansible/ansible  50 2026-07-22 14:20 inventaire/fournisseurs.json
-rw-r--r-- ansible/ansible  55 2026-07-22 14:20 inventaire/historique.log
```

목록은 일반 텍스트로 표준 출력에 표시되므로 파일로 리다이렉션하거나 `grep`으로 필터링할 수 있습니다.

GNU tar에는 짐작하기 어려운 두 가지 동작이 있습니다. 첫째, 위 명령어는 **`z`를 쓰지 않고도** gzip 아카이브를 문제없이 읽었습니다. 읽기 작업에서는 `tar`가 압축 형식을 자동으로 감지하므로 `z`, `j`, `J`가 선택 사항입니다. 반면 생성할 때는 아무것도 추측하지 않습니다.

```bash
tar cf archive.tar.gz inventaire && file archive.tar.gz
```

```text
archive.tar.gz: POSIX tar archive (GNU)
```

이름은 `.gz`로 끝나지만 실제로는 **압축되지 않은** tar 파일이 만들어졌습니다. 다른 사람은 물론 본인까지 헷갈리게 만드는 대표적인 실수입니다. 따라서 생성할 때는 압축 옵션을 직접 지정하거나, 확장자에서 압축 도구를 자동 추론하는 `-a`(`--auto-compress`) 옵션을 사용해야 합니다.

```bash
tar caf archive.tar.gz inventaire && file archive.tar.gz
```

```text
archive.tar.gz: gzip compressed data, from Unix, original size modulo 2^32 10240
```

### 절대 경로의 함정

제대로 쓸 수 있는 아카이브와 함정이 숨은 아카이브를 가르는 핵심 지점입니다. `tar`는 경로를 **입력받은 그대로** 기록합니다. 절대 경로를 넘기면 경고 메시지를 출력합니다.

```bash
tar czf absolu.tar.gz /srv/inventaire
```

```text
tar: Removing leading `/' from member names
```

이 경고는 단순한 안내가 아닙니다. `tar`가 맨 앞의 `/`를 제거하고 **상대** 경로로 저장했다는 뜻입니다.

```bash
tar tf absolu.tar.gz
```

```text
srv/inventaire/
srv/inventaire/fournisseurs.json
srv/inventaire/historique.log
srv/inventaire/stock.csv
```

이로 인해 복원 과정에서 흔한 사고가 일어납니다. 추출 시 원래 위치가 아니라 **현재 디렉터리 아래에** 그 디렉터리 구조가 그대로 만들어집니다.

```bash
mkdir -p restauration
tar xzf absolu.tar.gz -C restauration
find restauration | sort
```

```text
restauration
restauration/srv
restauration/srv/inventaire
restauration/srv/inventaire/fournisseurs.json
restauration/srv/inventaire/historique.log
restauration/srv/inventaire/stock.csv
```

원치 않았던 `srv/` 디렉터리가 끼어들었습니다. 데이터 자체는 복원되었지만 기대한 위치가 아니며, `/srv/inventaire`를 복원했다고 생각한 관리자는 실제로는 자기 작업 디렉터리만 파일로 채워 넣은 셈이 됩니다.

**해결책은 옵션 하나로 충분합니다**. `-C`는 추출할 때뿐만 아니라 **생성**할 때도 사용할 수 있습니다. 파일을 읽기 전에 `tar`의 작업 디렉터리를 지정한 경로로 옮겨 주므로 깔끔한 상대 경로만 아카이빙할 수 있습니다.

```bash
tar czf propre.tar.gz -C /srv inventaire
tar tf propre.tar.gz
```

```text
inventaire/
inventaire/fournisseurs.json
inventaire/historique.log
inventaire/stock.csv
```

경고가 사라졌고 경로도 알맞은 위치에서 시작합니다. 이제 복원 시에도 `-C`로 기준 루트 디렉터리를 명확하게 지정할 수 있습니다.

```bash
sudo tar xzf propre.tar.gz -C /srv
ls -l /srv/inventaire
```

```text
-rw-r--r--. 1 root root 50 Jul 22 14:20 fournisseurs.json
-rw-r--r--. 1 root root 55 Jul 22 14:20 historique.log
-rw-r--r--. 1 root root 57 Jul 22 14:20 stock.csv
```

> **`-P` 옵션은 존재하지만, 바로 쓰지 말아야 할 옵션입니다**. `-P`(`--absolute-names`)는 `tar`가 맨 앞의 `/`를 유지하게 합니다. 생성할 때는 조용해지지만 문제가 뒤로 옮겨갈 뿐입니다. 이제는 추출 시 일어날 동작을 경고하기 위해 **목록 조회** 단계에서 경고가 출력됩니다.
>
> ```bash
> tar cPzf absolu-P.tar.gz /srv/inventaire   # 메시지 없음
> tar tf absolu-P.tar.gz
> ```
>
> ```text
> tar: Removing leading `/' from member names
> /srv/inventaire/
> /srv/inventaire/fournisseurs.json
> /srv/inventaire/historique.log
> /srv/inventaire/stock.csv
> ```
>
> 따라서 다음과 같이 판독하세요. **생성 시 `Removing leading '/'` 경고**가 뜨면 아카이브가 상대 경로로 저장되었다는 뜻입니다. 반면 **목록 조회 시 같은 경고**가 뜨면 아카이브 안에 실제 절대 경로가 들어 있다는 뜻이며, 이런 아카이브를 `-P`로 추출하면 아카이브 제작자가 정한 시스템 파일 시스템 위치에 그대로 덮어쓰게 됩니다. 본인이 직접 만들지 않은 아카이브에는 절대 `-P`를 쓰지 마세요.

### tar가 보존하는 것과 잃어버리는 것

연계 가이드에서는 `tar`가 "디렉터리 구조, 권한, 타임스탬프"를 보존한다고 설명합니다. 맞는 말이지만 전부는 아닙니다. 실제로 무엇이 복원되는지는 옵션**과 추출을 실행하는 사용자의 권한**에 따라 달라집니다. 막연히 추측하는 대신 의도적으로 까다롭게 구성한 파일 묶음으로 직접 검증해 보겠습니다.

```bash
ls -l src
```

```text
-rwxr-x---. 1 root    root     7 Jul 22 14:17 deploie.sh
-rw-------. 2 ansible ansible 16 Jan 15  2020 lien-dur
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 14:17 lien-sym -> secret.conf
-rw-rw-rw-. 1 ansible ansible  8 Jul 22 14:17 partage.txt
-rw-------. 2 ansible ansible 16 Jan 15  2020 secret.conf
```

`0750` 권한의 root 소유 파일, 2020년 날짜가 찍힌 `0600` 파일, 느슨한 `0666` 파일, 심볼릭 링크, 하드 링크가 섞여 있습니다.

**추출을 시작하기도 전에 배워야 할 첫 번째 교훈은 불완전한 아카이브가 그대로 만들어진다는 점입니다**. `deploie.sh`를 읽을 권한이 없는 일반 사용자 `ansible`로 실행해 보겠습니다.

```bash
tar cf src.tar src
```

```text
tar: src/deploie.sh: Cannot open: Permission denied
tar: Exiting with failure status due to previous errors
```

`tar`는 0이 아닌 종료 코드를 반환하지만, 읽지 못한 파일만 빠진 채 **아카이브 파일 자체는 그대로 생성합니다**. 따라서 종료 코드를 확인하지 않고 돌린 백업은 정작 복구가 필요한 날 쓸모없어질 수 있습니다. 시스템 디렉터리 백업은 반드시 `root`로 수행하고 `$?`를 확인하세요.

이제 `sudo tar cf src.tar src`로 다시 만든 뒤 아카이브에 무엇이 담겼는지 확인해 보겠습니다.

```bash
tar tvf src.tar
```

```text
drwxr-xr-x ansible/ansible   0 2026-07-22 14:17 src/
-rw------- ansible/ansible  16 2020-01-15 08:30 src/secret.conf
-rwxr-x--- root/root         7 2026-07-22 14:17 src/deploie.sh
lrwxrwxrwx ansible/ansible   0 2026-07-22 14:17 src/lien-sym -> secret.conf
hrw------- ansible/ansible   0 2020-01-15 08:30 src/lien-dur link to src/secret.conf
-rw-rw-rw- ansible/ansible   8 2026-07-22 14:17 src/partage.txt
```

링크의 성격까지 모두 기록되어 있습니다. 심볼릭 링크는 `l`과 대상 경로로, 하드 링크는 `h`와 `link to` 표기로 나타납니다. 하드 링크는 내용을 **두 번 저장하지 않고** 데이터를 한 번만 기록한 뒤 연결 관계만 기록합니다.

이제 이 동일한 아카이브를 세 가지 방식으로 추출해 비교해 보겠습니다.

**일반 사용자, `-p` 미사용**:

```bash
tar xf src.tar -C sans-p && ls -l sans-p/src
```

```text
-rwxr-x---. 1 ansible ansible  7 Jul 22 14:17 deploie.sh
-rw-------. 2 ansible ansible 16 Jan 15  2020 lien-dur
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 14:17 lien-sym -> secret.conf
-rw-r--r--. 1 ansible ansible  8 Jul 22 14:17 partage.txt
-rw-------. 2 ansible ansible 16 Jan 15  2020 secret.conf
```

`partage.txt`가 `0666`에서 `0644`로 바뀌었습니다. 세션의 `umask`(여기서는 `0022`)가 권한을 걸러냈기 때문입니다. 소유자도 전부 `ansible`로 바뀌었습니다.

**일반 사용자, `-p` 사용**:

```bash
tar xpf src.tar -C avec-p && ls -l avec-p/src
```

```text
-rwxr-x---. 1 ansible ansible  7 Jul 22 14:17 deploie.sh
-rw-------. 2 ansible ansible 16 Jan 15  2020 lien-dur
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 14:17 lien-sym -> secret.conf
-rw-rw-rw-. 1 ansible ansible  8 Jul 22 14:17 partage.txt
-rw-------. 2 ansible ansible 16 Jan 15  2020 secret.conf
```

`0666` 권한이 그대로 복원되었습니다. `-p`(`--preserve-permissions`) 옵션이 `umask` 필터링을 우회하기 때문입니다. 반면 **소유자는 여전히 복원되지 않습니다**. 아카이브에는 `root/root`로 기록되어 있지만 `deploie.sh`는 `ansible:ansible`로 남습니다. 이는 `tar`의 한계가 아니라 커널의 보안 정책 때문입니다. 일반 사용자는 파일 소유권을 다른 사용자에게 넘길 수 없습니다.

**root 권한 실행**:

```bash
sudo tar xf src.tar -C as-root && ls -l as-root/src
```

```text
-rwxr-x---. 1 root    root     7 Jul 22 14:17 deploie.sh
-rw-------. 2 ansible ansible 16 Jan 15  2020 lien-dur
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 14:17 lien-sym -> secret.conf
-rw-rw-rw-. 1 ansible ansible  8 Jul 22 14:17 partage.txt
-rw-------. 2 ansible ansible 16 Jan 15  2020 secret.conf
```

`root`로 실행하면 `-p`를 쓰지 않아도 정확한 권한**과** 원래 소유자가 모두 복원됩니다. `root` 계정에서는 `-p`와 소유자 복원이 기본 동작이기 때문입니다.

세 경우 모두 2020년 타임스탬프가 유지되었고 심볼릭 링크도 링크 상태로 남아 있습니다. 하드 링크 역시 그대로 유지되며, 추출 후 `ls -li`로 확인하면 두 파일 이름이 같은 아이노드(inode) 번호를 공유하고 있습니다.

```text
25672526 -rw-------. 2 ansible ansible 16 Jan 15  2020 lien-dur
25672526 -rw-------. 2 ansible ansible 16 Jan 15  2020 secret.conf
```

| 복원 항목 | 일반 사용자, `-p` 미사용 | 일반 사용자, `-p` 사용 | root |
|---|---|---|---|
| 디렉터리 구조와 내용 | 예 | 예 | 예 |
| 수정 시각 | 예 | 예 | 예 |
| 심볼릭 링크와 하드 링크 | 예 | 예 | 예 |
| 정확한 권한 | 아니요 (`umask` 적용됨) | 예 | 예 (기본값) |
| 소유자와 그룹 | 아니요 | 아니요 | 예 (기본값) |

**가이드에는 빠져 있지만 중요한 사실이 하나 더 있습니다. 기본 설정에서는 SELinux 컨텍스트가 유실됩니다**. SELinux가 `Enforcing` 모드인 이 AlmaLinux 환경에서 `etc_t` 레이블이 붙은 파일을 tar로 묶었다 풀면 대상 디렉터리의 기본 레이블로 바뀌어 버립니다.

```bash
ls -Z src/secret.conf                     # unconfined_u:object_r:etc_t:s0
tar cf ctx.tar src
tar xf ctx.tar -C ctx-defaut
ls -Z ctx-defaut/src/secret.conf
```

```text
unconfined_u:object_r:user_home_t:s0 ctx-defaut/src/secret.conf
```

SELinux가 활성화된 배포판에서 시스템 백업을 수행할 때는 생성과 추출 **양쪽 모두에** 명시적으로 옵션을 지정해야 합니다.

```bash
sudo tar --selinux --xattrs -cf ctx2.tar src
sudo tar --selinux --xattrs -xf ctx2.tar -C ctx-selinux
ls -Z ctx-selinux/src/secret.conf
```

```text
unconfined_u:object_r:etc_t:s0 ctx-selinux/src/secret.conf
```

### 압축 도구 선택하기: 표를 외우지 말고 직접 측정하세요

`z`는 `gzip`, `j`는 `bzip2`, 대문자 `J`는 `xz`, `--zstd`는 `zstd`를 호출합니다. 가장 먼저 해야 할 일은 이 도구들이 머신에 **실제로 설치되어 있는지** 확인하는 것입니다. `tar`는 압축을 직접 수행하지 않고 해당 외부 프로그램을 호출하기 때문입니다.

```bash
for c in gzip bzip2 xz zstd; do printf "%-6s " $c; command -v $c || echo ABSENT; done
```

```text
gzip   /usr/bin/gzip
bzip2  ABSENT
xz     /usr/bin/xz
zstd   ABSENT
```

최소 설치(minimal) 상태의 AlmaLinux 10에는 **`bzip2`와 `zstd`가 설치되어 있지 않으며**, `zip`/`unzip`도 없습니다. 이 상태에서 무작정 `j` 옵션을 쓰면 다음과 같이 실패합니다.

```bash
tar cjf essai.tar.bz2 inventaire ; echo "rc=$?"
```

```text
/bin/sh: line 1: bzip2: command not found
tar: essai.tar.bz2: Cannot write: Broken pipe
tar: Child returned status 127
tar: Error is not recoverable: exiting now
rc=2
```

메시지도 다소 생소하고, 디스크에는 **0바이트**짜리 `essai.tar.bz2` 파일이 남습니다. 해결 방법은 `sudo dnf install bzip2`(Debian과 Ubuntu에서는 `sudo apt install bzip2`)로 패키지를 설치하는 것입니다.

네 가지 도구가 모두 준비되면 반복문 하나로 성능을 비교할 수 있습니다. 아래는 1 vCPU VM에서 각 압축 도구의 기본 옵션으로 60만 줄짜리 웹 로그(비압축 `tar` 아카이브 50,636,800바이트)를 압축해 측정한 결과입니다.

| 옵션 | 파일 | 크기 | tar 대비 비율 | 소요 시간 |
|---|---|---|---|---|
| `-z` (gzip) | `.tar.gz` | 8,215,406 | 16.2% | 0.92초 |
| `-j` (bzip2) | `.tar.bz2` | 4,713,638 | 9.3% | 3.82초 |
| `-J` (xz) | `.tar.xz` | 5,979,348 | 11.8% | 22.92초 |
| `--zstd` | `.tar.zst` | 8,878,856 | 17.5% | 0.15초 |

이번에는 완전히 다른 성격의 데이터인 `/usr/share/doc` 사본(`tar` 아카이브 24,033,280바이트), 즉 수천 개의 작은 문서 파일에 대해 측정한 결과입니다.

| 옵션 | 크기 | tar 대비 비율 | 소요 시간 |
|---|---|---|---|
| `-z` (gzip) | 8,299,696 | 34.5% | 0.72초 |
| `-j` (bzip2) | 7,063,641 | 29.4% | 1.24초 |
| `-J` (xz) | 6,273,336 | 26.1% | 8.76초 |
| `--zstd` | 8,044,571 | 33.5% | 0.10초 |

단순히 표를 암기해서는 알 수 없는 세 가지 교훈이 이 수치에 분명히 드러납니다.

1. **압축률 순위는 데이터 특성에 따라 달라집니다**. 웹 로그에서는 `bzip2`가 `xz`보다 2.5%포인트 더 작게 압축했지만, 문서 파일 묶음에서는 `xz`가 다시 앞섰습니다. 흔히 알려진 "gzip → bzip2 → xz" 순서는 일반적인 경향일 뿐 절대 법칙이 아닙니다.
2. **소요 시간의 차이는 크기 차이와 비교가 되지 않을 만큼 큽니다**. 웹 로그에서 `xz`는 크기를 4%포인트 더 줄이기 위해 `gzip`보다 25배나 긴 시간을 썼습니다. 야간 배치 백업에서는 감수할 수 있겠지만, 대화형 파일 전송에서는 부담이 큽니다.
3. **`zstd`는 판도를 바꿉니다**. 여기서는 `gzip`과 비슷한 압축 크기를 유지하면서도 6배 빠르게 압축했으며, 바로 이 때문에 빠르게 확산되고 있습니다. 이 AlmaLinux의 패키지들도 이미 zstd를 사용합니다. `rpm -q --qf '%{PAYLOADCOMPRESSOR}\n' bash tar gzip`을 실행하면 세 번 모두 `zstd`가 출력됩니다.

압축 해제도 비슷한 양상을 보입니다. 웹 로그 기준 압축 해제 시간은 gzip 0.17초, bzip2 0.97초, xz 0.24초, zstd 0.06초입니다. 압축할 때는 매우 느렸던 `xz`가 해제할 때는 `gzip`과 거의 맞먹는 속도를 낸다는 점에 주목하세요. 한 번 만들어 두고 여러 번 읽는 배포용 아카이브라면 충분히 고려할 만한 장점입니다.

각 압축 도구는 압축을 미리 풀지 않고도 내용을 바로 읽고 검색할 수 있는 전용 유틸리티를 함께 제공합니다.

```bash
zgrep -c " 500 " frontal.log.gz
```

```text
100030
```

`zcat`, `zgrep`, `zless`는 `gzip`에 포함되어 있고, `bzcat`은 `bzip2`, `xzcat`은 `xz`, `zstdcat`은 `zstd`에 포함되어 있습니다(각 명령어에 `rpm -qf`를 실행하면 확인할 수 있습니다). 50 MiB 크기의 압축 로그에서는 즉각 결과를 얻느냐, 디스크에 풀었다가 다시 읽느냐의 차이로 이어집니다.

### 아카이브에서 단일 파일만 추출하기

실무 복구 작업은 대부분 전체 디렉터리가 아니라 특정 파일 하나만 되살리는 일입니다. 아카이브 파일 이름 뒤에 항목 경로를 지정하면 해당 파일만 추출합니다.

```bash
tar xzf propre.tar.gz -C cible inventaire/stock.csv
find cible | sort
```

```text
cible
cible/inventaire
cible/inventaire/stock.csv
```

세 가지 점을 기억하세요. 첫째, 추출할 항목은 **`tar tf`가 출력하는 이름 그대로** 지정해야 합니다(여기서는 `stock.csv`가 아니라 `inventaire/stock.csv`). 둘째, 아카이브에 기록된 디렉터리 구조가 대상 경로 아래 그대로 재현되므로 중간 경로인 `cible/inventaire/`가 생깁니다. 셋째, `-C`에 넘기는 대상 디렉터리는 미리 존재해야 하며, 없으면 다음과 같이 실패합니다.

```text
tar: /tmp/pas-la: Cannot open: No such file or directory
tar: Error is not recoverable: exiting now
```

항목 이름을 잘못 적었을 때는 다행히 조용히 넘어가지 않고 오류를 알려 줍니다.

```bash
tar xzf propre.tar.gz -C cible inventaire/absent.txt ; echo "rc=$?"
```

```text
tar: inventaire/absent.txt: Not found in archive
tar: Exiting with failure status due to previous errors
rc=2
```

다음 세 가지 옵션을 추가로 익혀 두면 도구 상자가 완성됩니다.

```bash
tar xzf propre.tar.gz -C cible2 --wildcards "inventaire/*.json"
tar xzf propre.tar.gz -C cible3 --strip-components=1
tar cf sans-log.tar -C /srv --exclude="*.log" inventaire
```

`--wildcards`는 패턴과 일치하는 파일만 꺼냅니다. 이때 셸이 아니라 `tar`가 패턴을 해석하도록 반드시 따옴표로 감싸야 합니다. `--strip-components=1`은 경로의 첫 번째 단계를 제거해 주므로 중간의 `inventaire/` 없이 세 파일이 `cible3/` 바로 아래에 풀립니다. `--exclude`는 생성과 추출 모두에서 사용할 수 있으며, 위처럼 생성 시 적용하면 결과 목록은 다음과 같습니다.

```text
inventaire/
inventaire/stock.csv
inventaire/fournisseurs.json
```

> **추출은 묻지 않고 기존 파일을 덮어씁니다**. 아카이브 안의 항목이 기존 파일과 이름이 같으면 아무 경고 없이 교체합니다. `-k`(`--keep-old-files`) 옵션을 주면 이 동작이 반대가 되어, `tar`가 해당 항목 추출을 거부하고 오류로 종료하면서 로컬 파일은 안전하게 보존합니다.
>
> ```text
> tar: marqueur.txt: Cannot open: File exists
> tar: Exiting with failure status due to previous errors
> ```
>
> 추출하기 전에 먼저 목록을 확인하고, 조금이라도 의심스러우면 빈 디렉터리에 추출해야 하는 이유가 바로 여기에 있습니다.

### 아카이브 무결성 검증하기

`tar df`(`--diff` 또는 `--compare`)는 아카이브를 다시 읽어 디스크의 실제 파일과 비교합니다. 아무 출력 없이 종료 코드 0이 나오면 완전히 일치한다는 뜻입니다.

```bash
tar df propre.tar.gz -C /srv ; echo "rc=$?"
```

```text
rc=0
```

원본 파일 하나를 수정한 뒤 다시 비교해 보겠습니다.

```bash
sudo sh -c 'echo modif >> /srv/inventaire/stock.csv'
tar df propre.tar.gz -C /srv ; echo "rc=$?"
```

```text
inventaire/stock.csv: Mod time differs
inventaire/stock.csv: Size differs
rc=1
```

대부분의 백업 스크립트에서 빠뜨리기 쉬운 바로 이 검증 단계를 거치면, 디스크에 아무것도 쓰지 않고도 아카이브를 정상적으로 다시 읽을 수 있으며 원본과 일치한다는 사실을 입증할 수 있습니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 생성 시 `tar: Removing leading '/' from member names` 발생 | 절대 경로를 지정함. 아카이브는 상대 경로로 저장되므로 추출 시 `-C`를 고려하거나 처음부터 `-C`로 생성 필요 |
| **목록 조회** 시 같은 메시지 발생 | `-P`로 만들어져 실제 절대 경로가 담긴 아카이브임. 신중하게 추출하며 절대 `-P`를 붙이지 말 것 |
| 추출 후 원치 않는 `srv/`, `home/`, `etc/` 생성됨 | 절대 경로로 만든 아카이브임. `-C`로 올바른 기준 디렉터리 지정 필요 |
| `Cannot open: Permission denied` 후 `Exiting with failure status` 발생 | 읽기 권한 없이 아카이브 생성함. 파일은 생성되었지만 **불완전**하므로 root 권한으로 다시 생성 필요 |
| `bzip2: command not found` 후 `Child returned status 127` 발생 | 압축 도구 미설치. `sudo dnf install bzip2`(또는 `zstd`, `xz`)로 설치 필요 |
| `gzip: stdin: not in gzip format` 발생 | 잘못된 압축 옵션 지정(예: bzip2 아카이브에 `z` 지정). 압축 옵션을 빼면 GNU tar가 자동 감지함 |
| 확장자는 `.tar.gz`인데 `file` 명령이 비압축으로 보고함 | `tar cf`는 확장자로 압축을 추론하지 않음. `tar czf` 또는 `tar caf` 사용 필요 |
| 터미널 화면에 바이너리 데이터가 쏟아짐 | `-f` 옵션 누락으로 `tar`가 표준 출력에 기록함 |
| `Not found in archive` 발생 | `tar tf`에 표시되는 전체 항목 경로 그대로 지정하지 않음 |
| `-C` 대상 경로에서 `Cannot open: No such file or directory` 발생 | 대상 디렉터리가 존재하지 않음(`tar`는 디렉터리를 자동 생성하지 않음) |
| 추출 후 기존 로컬 파일이 덮어써짐 | 기본 동작임. 덮어쓰기를 금지하려면 `-k` 옵션 사용 필요 |
| 복원된 파일 권한이 아카이브와 다름 | 일반 사용자가 `-p` 없이 추출해 `umask`가 적용됨 |
| `-p`를 썼는데도 소유자가 복원되지 않음 | 소유자 복원은 `root`만 가능함 |
| 복원 후 SELinux 컨텍스트가 변경됨 | 생성할 때 **및** 추출할 때 모두 `--selinux --xattrs` 지정 필요 |
| `gzip: fichier already has .gz suffix -- unchanged` 발생 | 이미 압축된 파일임 |
| `gzip` 실행 후 원본 파일이 사라짐 | `gzip`은 기본적으로 원본을 대체함. 원본을 유지하려면 `gzip -k` 사용 필요 |

모든 구성을 원복하고 처음부터 다시 시작하려면 다음 명령어를 실행하세요.

```bash
rm -rf ~/cours
sudo rm -rf /srv/inventaire
```
