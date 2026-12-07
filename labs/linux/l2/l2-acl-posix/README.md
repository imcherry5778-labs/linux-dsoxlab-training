# 실습 — POSIX ACL

## 핵심 복습

[**ACL 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/acl/) (영문)

`setfacl -m u:<user>:<perms> <path>`는 지정 사용자 항목을, `g:<group>:`은 지정 그룹 항목을 추가합니다. 디렉터리에 `d:`(또는 `-d`)를 지정하면 새로 생성되는 파일이 상속받는 **기본(default)** ACL이 설정됩니다. `getfacl <path>`는 모든 항목을 출력하고, `setfacl -b`는 모든 ACL 항목을 제거하며, `ls -l`은 ACL이 설정된 파일의 권한 끝에 `+` 기호를 표시합니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 디렉터리 `/srv/atelier`와 사용자 `bruno`, 그룹 `relecteurs`를 사용합니다. 실제 챌린지에서는 다른 경로, 다른 계정, 다른 권한을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다.

### ACL 사용 가능 여부 확인하기

두 가지 조건이 필요합니다. ACL 관리 도구와, ACL을 저장할 수 있는 파일 시스템입니다.

```bash
command -v setfacl getfacl      # 패키지가 없으면 아무것도 출력되지 않음
sudo dnf -y install acl         # 최소 설치 AlmaLinux 이미지에는 포함되어 있지 않음
findmnt -no FSTYPE,OPTIONS /
```

이 실습의 VM에서 `findmnt`는 다음과 같이 응답합니다.

```text
xfs rw,relatime,seclabel,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

**`acl` 옵션이 전혀 보이지 않지만** 뒤에서 실행할 모든 작업은 정상적으로 동작합니다. **XFS**에서는 ACL이 항상 활성화되어 있으므로 마운트 옵션을 따로 추가할 필요가 없기 때문입니다. 따라서 `/etc/fstab`에서 `acl` 옵션을 찾지 마세요. 해당 옵션이 없다고 해서 ACL이 비활성화된 것은 아닙니다. 이 실습 VM은 XFS만 사용하므로(`lsblk -f`로 확인 가능) 여기서는 문제가 되지 않습니다. 반면 구형 **ext3**에서는 `acl` 마운트 옵션이 반드시 필요했습니다.

### 시연 환경 구성

```bash
sudo useradd -m bruno
sudo groupadd relecteurs
sudo mkdir -p /srv/atelier
echo "compte rendu de la reunion" | sudo tee /srv/atelier/notes.md
sudo chown -R root:root /srv/atelier
sudo chmod 0750 /srv/atelier
sudo chmod 0640 /srv/atelier/notes.md
```

파일의 소유권은 `root:root`이고 디렉터리 권한은 `0750`이므로 `bruno`는 전혀 접근할 수 없습니다. 소유자나 소유 그룹, 기존 ugo 권한을 건드리지 **않고** 특정 접근만 허용하려는 상황, 바로 이것이 ACL이 필요한 전형적인 출발점입니다.

### 사용자 ACL 설정과 첫 번째 뜻밖의 결과

```bash
sudo setfacl -m u:bruno:r /srv/atelier/notes.md
sudo getfacl -p /srv/atelier/notes.md
```

`-m`은 *modify*(수정)의 약자로, 항목이 없으면 새로 추가하고 이미 있으면 덮어씁니다. `-p`는 `getfacl`이 경로 앞의 `/`를 유지하도록 지시하며, 뒤에서 살펴볼 모호함을 미리 방지합니다. 출력은 다음과 같습니다.

```text
# file: /srv/atelier/notes.md
# owner: root
# group: root
user::rw-
user:bruno:r--
group::r--
mask::r--
other::---
```

`ls -l`은 권한 문자열 끝에 `+`를 붙여 ACL이 존재함을 알립니다.

```text
-rw-r-----+ 1 root root 27 Jul 22 12:01 /srv/atelier/notes.md
```

그런데도 `bruno`는 여전히 파일을 읽지 못합니다.

```bash
sudo -u bruno cat /srv/atelier/notes.md
# cat: /srv/atelier/notes.md: Permission denied
```

이것이 이론 공부에서 자주 놓치는 함정입니다. 파일에 ACL을 설정해도 그 파일로 가는 **경로**에 대한 권한은 생기지 않습니다. 파일을 열려면 경로상의 **모든** 디렉터리에 `x`(탐색) 권한이 있어야 합니다. 여기서는 `/srv/atelier`가 `0750 root:root`이므로 `bruno`는 디렉터리 안으로 들어갈 수조차 없습니다.

### 디렉터리에 그룹 ACL을 설정해 경로 열기

```bash
sudo usermod -aG relecteurs bruno
sudo setfacl -m g:relecteurs:rwx /srv/atelier
sudo getfacl -p /srv/atelier
```

```text
# file: /srv/atelier
# owner: root
# group: root
user::rwx
group::r-x
group:relecteurs:rwx
mask::rwx
other::---
```

이번에는 읽기에 성공합니다.

```bash
sudo -u bruno cat /srv/atelier/notes.md
# compte rendu de la reunion
id bruno
# uid=1003(bruno) gid=1004(bruno) groups=1004(bruno),1005(relecteurs)
```

`sudo -u bruno`는 새 프로세스를 시작하면서 그 시점에 그룹 목록을 다시 읽어 오므로 그룹 추가가 즉시 반영됩니다. 반면 이미 실행 중인 프로세스는 시작 당시의 그룹 목록을 그대로 유지합니다. 열려 있는 세션에서 테스트할 때 `usermod -aG` 실행 후 다시 로그인하는 습관이 필요한 이유가 바로 여기에 있습니다.

### 마스크(mask): 단순한 `chmod`에도 바뀌는 권한 상한선

이제 `bruno`에게 쓰기 권한을 부여하고 실제로 쓸 수 있는지 확인해 보겠습니다.

```bash
sudo setfacl -m u:bruno:rw /srv/atelier/notes.md
sudo -u bruno sh -c 'echo ligne-ajoutee >> /srv/atelier/notes.md'   # OK
```

이제 흔히 발생하는 사고 상황을 재현해 보겠습니다. 누군가 파일 권한을 "정리"하려고 `chmod`를 실행합니다.

```bash
sudo chmod g=r /srv/atelier/notes.md
sudo getfacl -p /srv/atelier/notes.md
```

```text
user::rw-
user:bruno:rw-	#effective:r--
group::r--
mask::r--
other::---
```

```bash
sudo -u bruno sh -c 'echo deuxieme-ligne >> /srv/atelier/notes.md'
# sh: line 1: /srv/atelier/notes.md: Permission denied
```

`bruno`의 항목 자체는 변하지 않았고 여전히 `rw-`로 표시됩니다. 바뀐 것은 `r--`로 낮아진 **마스크**(mask)이며, 마스크는 모든 지정 항목(`user:<name>:`, `group:<name>:`)과 소유 그룹에 적용되는 **상한선** 역할을 합니다. `#effective:` 열은 실제로 적용되는 유효 권한을 보여 줍니다. ACL이 설정된 파일에서는 `chmod g=…`가 소유 그룹을 바꾸지 않고 마스크를 덮어씁니다.

마스크를 명시적으로 다시 올려 주어야 합니다.

```bash
sudo setfacl -m m::rw /srv/atelier/notes.md
```

함께 알아 두어야 할 중요한 사실이 있습니다. **`ls -l`은 `group::`이 아니라 마스크를 표시합니다.** 복구한 뒤 `getfacl`에서는 `group::r--`로 나오지만 `ls -l`은 다음과 같이 표시합니다.

```text
-rw-rw----+ 1 root root 57 Jul 22 12:01 /srv/atelier/notes.md
```

가운데 보이는 `rw`는 소유 그룹 권한이 아니라 마스크입니다. `+`가 붙어 있다면 `ls -l`로 그룹 권한을 판단하지 말고 반드시 `getfacl`로 확인하세요.

### 새 파일이 권한을 상속받게 하는 기본 ACL

기본(default) ACL은 디렉터리 자체에 어떤 접근 권한도 주지 않습니다. 그 대신 앞으로 그 안에 생성되는 모든 항목에 복사되는 **템플릿** 역할을 합니다.

```bash
sudo setfacl -d -m g:relecteurs:rw /srv/atelier
sudo getfacl -p /srv/atelier
```

```text
user::rwx
group::r-x
group:relecteurs:rwx
mask::rwx
other::---
default:user::rwx
default:group::r-x
default:group:relecteurs:rw-
default:mask::rwx
default:other::---
```

항목은 하나만 요청했지만 `default:` 줄이 다섯 개 생성되었습니다. 기본 ACL 세트는 완전한 구성을 갖추어야 하므로, 커널이 디렉터리의 ugo 권한을 바탕으로 필수 항목을 자동으로 채워 넣기 때문입니다. `-d -m g:…`와 `-m d:g:…`는 같은 작업을 수행하는 두 가지 표기 방식입니다.

새 파일과 하위 디렉터리에서 상속이 어떻게 이루어지는지 확인해 보겠습니다.

```bash
sudo touch /srv/atelier/herite.txt
sudo getfacl -p /srv/atelier/herite.txt
```

```text
user::rw-
group::r-x	#effective:r--
group:relecteurs:rw-
mask::rw-
other::---
```

`relecteurs` 항목이 제대로 상속되었습니다. 참고로 아무도 수동으로 건드리지 않은 항목에 `#effective:`가 표시되어 있습니다. `group::`이 `r-x`를 상속받았지만 파일 생성 시 계산된 마스크 `rw-`로 상한이 제한되었기 때문입니다. 따라서 `#effective:`가 보인다고 해서 항상 실수가 있었다는 뜻은 아닙니다.

```bash
sudo mkdir /srv/atelier/sous-dossier
sudo getfacl -p /srv/atelier/sous-dossier
```

하위 디렉터리는 접근 ACL과 기본 ACL **두 세트를 모두** 상속받으며, 이에 따라 하위 계층으로도 단계적으로 전파됩니다.

기억해야 할 제한 사항이 두 가지 있습니다.

```bash
sudo setfacl -d -m g:relecteurs:r /srv/atelier/notes.md
# setfacl: /srv/atelier/notes.md: Only directories can have default ACLs
```

그리고 무엇보다 중요한 점은 기본 ACL이 **앞으로 생성되는 항목에만** 적용된다는 것입니다. 이미 존재하는 파일은 전혀 변하지 않습니다. 기존 파일까지 일괄 반영하려면 재귀적으로 한 번 적용해야 합니다.

```bash
sudo setfacl -R -m u:bruno:rX /srv/atelier
```

**대문자** `X`는 디렉터리와 이미 실행 권한이 있는 파일에만 `x`를 부여합니다. 시연용 디렉터리 트리에서 이 명령을 실행하면 디렉터리에는 `user:bruno:r-x`, `notes.md`에는 `user:bruno:r--`, 하위 디렉터리에는 `user:bruno:r-x`가 설정됩니다. 소문자 `x`를 썼다면 모든 일반 파일까지 실행 가능해졌을 것입니다.

### 제거, 감사, 백업

```bash
sudo setfacl -x u:bruno /srv/atelier/notes.md   # 지정 항목 하나만 제거
sudo setfacl -k /srv/atelier                    # 기본 ACL만 제거
sudo setfacl -b /srv/atelier                    # 전체 제거, 기본 ugo 권한으로 복원
```

`setfacl -b`를 실행하면 `getfacl`에는 `user::`, `group::`, `other::`만 남고 `ls -l`에서 `+` 기호도 사라집니다. 주의할 점은 `-x`로 항목을 제거하면 마스크가 다시 계산되어 낮아지는 경우가 많다는 것입니다. 제거 후 남은 항목을 반드시 확인하세요.

감사를 수행할 때는 전체 디렉터리 트리에서 기본 항목을 포함한 지정 항목만 추려 확인할 수 있습니다.

```bash
sudo getfacl -pR /srv/atelier 2>/dev/null | grep -E '^(default:)?(user|group):[^:]+:'
```

이 정규식은 기본 ugo 권한을 표현할 뿐인 `user::`, `group::`, `mask::`, `other::`를 제외하고, 사용자나 그룹 이름으로 명시적으로 부여된 항목만 남깁니다.

백업할 때는 `-p` 옵션이 결코 사소한 디테일이 아닙니다.

```bash
sudo sh -c 'getfacl -pR /srv/atelier > /root/acl-atelier.bak'
sudo setfacl --restore=/root/acl-atelier.bak
```

`-p` 없이 실행하면 `getfacl`은 경고(`Removing leading '/' from absolute path names`)를 출력하고 `# file: srv/atelier`처럼 기록합니다. 그러면 복원 시 현재 디렉터리를 기준으로 한 상대 경로가 되어 `/` 이외의 위치에서는 실패하게 됩니다.

```text
setfacl: srv/atelier: No such file or directory
```

마지막으로 파일 복사 시에도 주의해야 합니다. 옵션 없는 `cp`는 조용히 ACL을 유실하며(복사본에 `+`가 사라짐), `cp -a`를 써야 ACL이 보존됩니다. `rsync`도 마찬가지로 `-A` 옵션이 필요합니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `command -v setfacl`이 아무것도 반환하지 않음 | `acl` 패키지가 설치되어 있지 않음 |
| `setfacl: Option -m: Invalid argument near character 3` | 지정한 사용자 또는 그룹이 존재하지 않음 |
| `Only directories can have default ACLs` | 파일에 `-d`(또는 `d:`)를 적용함 |
| 파일 ACL이 올바른데도 `Permission denied` 발생 | 경로상의 상위 디렉터리에 `x` 권한이 없음 |
| `Permission denied`가 발생하고 항목에 `#effective:` 표시됨 | 마스크가 권한을 제한함. `setfacl -m m::rw <path>`로 상한을 높여야 함 |
| ACL을 건드리지 않았는데 권한이 바뀜 | `chmod`가 실행되어 마스크를 덮어씀 |
| 새 파일에 기대한 ACL이 적용되지 않음 | 상위 디렉터리에 기본 ACL이 설정되지 않음 |
| 기존 파일에 기대한 ACL이 적용되지 않음 | 기본 ACL은 앞으로 생성되는 파일에만 적용되므로 `setfacl -R -m` 실행 필요 |
| `--restore` 시 `setfacl: srv/…: No such file or directory` 발생 | `-p` 없이 백업됨. `/`로 이동해 복원하거나 `-p` 옵션으로 다시 백업 필요 |
| ACL과 마스크가 모두 올바른데도 `Permission denied` 발생 | MAC 계층 확인 필요: `sudo ausearch -m AVC -ts recent` (이 VM의 SELinux는 강제(`Enforcing`) 모드임) |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo rm -rf /srv/atelier
sudo userdel -r bruno
sudo groupdel relecteurs
```
