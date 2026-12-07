# 실습 — chmod로 파일 권한 설정(8진수·기호)

## 핵심 복습

[**연계 가이드: 권한 변경**](https://www.stephane-robert.info/en/docs/linux/fundamentals/users-permissions-processes/change-permissions/) (영문)

모든 파일에는 읽기(4), 쓰기(2), 실행(1)으로 구성된 세 개의 권한 묶음(소유자, 그룹, 기타)이 부여됩니다. `chmod`는 이 권한을 8진수(`chmod 664 file`) 또는 기호 표기(`chmod u+x,o-r file`)로 설정합니다. 디렉터리를 통과하려면 `x` 비트가 필요합니다. 최소 권한 원칙에 따라 파일에 꼭 필요한 권한만 부여하고 그 이상은 주지 마세요.

## 개념 및 실습 강의

아래 예제에서는 사용자 `theo`, `nadia`와 그룹 `redaction`을 구성해 `/srv/atelier-droits` 경로에서 작업합니다. 실제 챌린지에서는 다른 파일과 다른 권한 값을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 아래에 수록된 모든 출력 결과는 SELinux 강제(`Enforcing`) 모드가 적용된 AlmaLinux 10 환경에서 직접 실행해 얻은 것입니다.

시작하기 전에 한 가지를 분명히 짚고 넘어가겠습니다. 실제 챌린지는 이미 본인 소유의 파일을 다루므로 `chmod`만으로 충분하며 `sudo`가 필요하지 않습니다. 반면 이 강의에서는 권한을 눈으로 읽기만 하는 대신 직접 **증명**하기 위해 두 번째 계정이 필요하므로, 관리자 권한이 있는 머신에서 진행합니다.

### 시연 환경 구성

```bash
sudo useradd -m theo
sudo useradd -m nadia
sudo groupadd redaction
sudo usermod -aG redaction theo
sudo mkdir -p /srv/atelier-droits
sudo chown theo:redaction /srv/atelier-droits
sudo chmod 0775 /srv/atelier-droits
sudo -u theo sh -c 'umask 002
  echo "brouillon de l article" > /srv/atelier-droits/rapport.txt
  printf "#!/usr/bin/env bash\necho inventaire\n" > /srv/atelier-droits/inventaire.sh
  mkdir /srv/atelier-droits/archives'
```

`theo`는 `redaction` 그룹의 구성원이고, `nadia`는 아직 아닙니다. 이 구성 덕분에 같은 파일에 대해 세 가지 권한 수준을 모두 검증할 수 있습니다.

이어지는 모든 예제에는 한 가지 표기 규칙을 따릅니다. **접두사가 없는** 명령어는 파일 소유자인 `theo`가 실행하는 것입니다(실제로는 `sudo -u theo …`). `sudo -u nadia …`는 제3자 접근을 시험하며, `sudo …` 단독 사용은 root 권한으로 실행합니다.

```bash
id theo
id nadia
```

```text
uid=1002(theo) gid=1002(theo) groups=1002(theo),1004(redaction)
uid=1003(nadia) gid=1003(nadia) groups=1003(nadia)
```

### 권한을 변경하기 전에 먼저 읽기

```bash
ls -l /srv/atelier-droits
```

```text
total 8
drwxrwxr-x. 2 theo theo  6 Jul 22 14:02 archives
-rw-rw-r--. 1 theo theo 36 Jul 22 14:02 inventaire.sh
-rw-rw-r--. 1 theo theo 23 Jul 22 14:02 rapport.txt
```

첫 번째 문자는 유형(`-`은 일반 파일, `d`는 디렉터리)을 나타내고, 뒤따르는 아홉 글자는 세 권한 묶음인 `u`, `g`, `o`를 나타냅니다. 아홉 글자 뒤 **끝에 붙은 점**에 주목하세요. 이 머신에서는 보이지만 연계 가이드 예제에는 나오지 않습니다. 이것은 열 번째 권한이 아니며, `stat` 출력에는 나타나지 않습니다.

`ls -l`은 사람이 읽기 위한 출력입니다. 정확한 값을 확인하려면 8진수 모드를 직접 조회하세요.

```bash
stat -c '%A %a %U %G %n' /srv/atelier-droits /srv/atelier-droits/rapport.txt /srv/atelier-droits/archives
```

```text
drwxrwxr-x 775 theo redaction /srv/atelier-droits
-rw-rw-r-- 664 theo theo /srv/atelier-droits/rapport.txt
drwxrwxr-x 775 theo theo /srv/atelier-droits/archives
```

습관처럼 익혀 두어야 할 명령어입니다. `%A`는 `rwx` 형식을, `%a`는 8진수 값을 보여 주므로 둘을 한눈에 함께 읽을 수 있습니다. 다만 `%a`는 앞자리 `0`을 생략하므로 주의하세요. 권한이 전혀 없는 파일은 `000`이 아니라 `0`으로 표시됩니다.

### 기호 표기법: 대상, 동작, 권한

연계 가이드에서는 기호 표현식의 세 가지 구성 요소를 다음과 같이 정리합니다.

| 대상 | 의미 |
|-----|---------------|
| `u` | User (소유자) |
| `g` | Group (그룹) |
| `o` | Others (기타 사용자) |
| `a` | All (모든 사용자) |

| 동작 | 의미 |
|--------|---------------|
| `+` | 권한 추가 |
| `-` | 권한 제거 |
| `=` | 지정한 권한으로 정확히 설정 |

앞서 구성한 시연 환경에서 각 명령어와 실제 결과를 확인해 보겠습니다.

```bash
chmod u+x /srv/atelier-droits/inventaire.sh
stat -c '%A %a %n' /srv/atelier-droits/inventaire.sh
```

```text
-rwxrw-r-- 764 /srv/atelier-droits/inventaire.sh
```

```bash
chmod go-w /srv/atelier-droits/inventaire.sh
stat -c '%A %a %n' /srv/atelier-droits/inventaire.sh
```

```text
-rwxr--r-- 744 /srv/atelier-droits/inventaire.sh
```

```bash
chmod a=r /srv/atelier-droits/rapport.txt
stat -c '%A %a %n' /srv/atelier-droits/rapport.txt
```

```text
-r--r--r-- 444 /srv/atelier-droits/rapport.txt
```

### `+`는 조정, `=`은 재설정

`+`와 `=`의 차이는 기호 표기법에서 가장 먼저 마주치는 함정입니다. 모든 사용자에게 읽기·쓰기가 열려 있는 파일에서 시작해 보겠습니다.

```bash
chmod 0666 /srv/atelier-droits/rapport.txt
chmod o+r  /srv/atelier-droits/rapport.txt
stat -c '%a %n' /srv/atelier-droits/rapport.txt
```

```text
666 /srv/atelier-droits/rapport.txt
```

아무것도 바뀌지 않았습니다. `o+r`은 이미 있던 읽기 권한을 **추가**할 뿐이며 쓰기 권한은 건드리지 않습니다. 반면 `=`을 사용하면 해당 묶음 전체가 새로 덮어씌워집니다.

```bash
chmod o=r /srv/atelier-droits/rapport.txt
stat -c '%a %n' /srv/atelier-droits/rapport.txt
```

```text
664 /srv/atelier-droits/rapport.txt
```

연계 가이드의 규칙을 기억하세요. 권한 **하나**만 조정할 때는 `+`나 `-`를 쓰고, 정확한 최종 상태가 필요할 때는 `=`이나 8진수를 사용합니다. "이 파일의 권한은 …여야 합니다"라는 요구사항은 정확한 상태를 뜻하므로 절대 `+`가 아니라 `=`이나 8진수를 사용하세요.

### 8진수 표기법: 세 자리 숫자

각 권한에는 고유한 숫자가 배정되어 있으며, 묶음별로 값을 더해서 표현합니다.

| 권한 | 값 |
|------------|--------|
| `r` (읽기) | **4** |
| `w` (쓰기) | **2** |
| `x` (실행) | **1** |

| 권한 조합 | 합계 | 8진수 |
|-------------|--------|-------|
| `rwx` | 4+2+1 | **7** |
| `rw-` | 4+2+0 | **6** |
| `r-x` | 4+0+1 | **5** |
| `r--` | 4+0+0 | **4** |
| `---` | 0+0+0 | **0** |

세 자리 숫자는 왼쪽부터 소유자, 그룹, 기타 사용자 순서로 읽습니다. 초안 파일에 팀 협업 모드를 설정해 보겠습니다. 소유자와 그룹은 읽기와 쓰기가 가능하고, 기타 사용자에게는 아무 권한도 주지 않습니다.

```bash
chgrp redaction /srv/atelier-droits/rapport.txt
chmod 0660 /srv/atelier-droits/rapport.txt
stat -c '%A %a %U %G %n' /srv/atelier-droits/rapport.txt
```

```text
-rw-rw---- 660 theo redaction /srv/atelier-droits/rapport.txt
```

### 권한을 눈으로 읽지 말고 직접 증명하기

`ls -l` 출력을 읽는 것만으로는 아무것도 증명되지 않습니다. 중요한 것은 실제 접근 결과입니다. `sudo -u <계정> <명령어>`를 사용하면 다른 사용자 신분으로 명령어를 실행해 커널의 실제 판단을 확인할 수 있습니다.

```bash
sudo -u theo cat /srv/atelier-droits/rapport.txt
```

```text
brouillon de l article
```

```bash
sudo -u nadia cat /srv/atelier-droits/rapport.txt
```

```text
cat: /srv/atelier-droits/rapport.txt: Permission denied
```

```bash
sudo -u nadia sh -c 'echo ligne-de-nadia >> /srv/atelier-droits/rapport.txt'
```

```text
sh: line 1: /srv/atelier-droits/rapport.txt: Permission denied
```

`nadia`는 권한이 `---`인 "기타 사용자" 묶음에 해당합니다. 이제 `nadia`를 그룹에 추가해 보겠습니다.

```bash
sudo usermod -aG redaction nadia
id nadia
```

```text
uid=1003(nadia) gid=1003(nadia) groups=1003(nadia),1004(redaction)
```

```bash
sudo -u nadia cat /srv/atelier-droits/rapport.txt
```

```text
brouillon de l article
ligne-de-theo
```

파일 권한은 단 1비트도 바뀌지 않았습니다. 바뀐 것은 `nadia`의 그룹 소속이며, 이로 인해 적용되는 권한 묶음이 달라졌습니다. `sudo -u`는 새 프로세스를 시작하면서 그 시점의 그룹 목록을 읽어 들입니다. 반면 이미 열려 있는 세션은 로그인 당시의 그룹 목록을 그대로 유지하므로, `usermod -aG`를 실행한 뒤에는 다시 로그인하는 습관을 들여야 합니다.

### 단 하나의 수준만 적용되며, 항상 가장 관대한 권한은 아닙니다

커널은 소유자, 그룹, 기타 사용자 순서대로 검사해 일치하는 **첫 번째** 수준에서 판단을 멈춥니다. 여러 수준의 권한을 합산하지 않습니다. 일부러 비정상적인 모드를 설정해 이를 확인해 보겠습니다.

```bash
chmod 0466 /srv/atelier-droits/rapport.txt
stat -c '%A %a %U %G %n' /srv/atelier-droits/rapport.txt
```

```text
-r--rw-rw- 466 theo redaction /srv/atelier-droits/rapport.txt
```

```bash
sudo -u theo sh -c 'echo essai-de-theo >> /srv/atelier-droits/rapport.txt'
```

```text
sh: line 1: /srv/atelier-droits/rapport.txt: Permission denied
```

```bash
sudo -u nadia sh -c 'echo ligne-de-nadia >> /srv/atelier-droits/rapport.txt'
```

아무 메시지도 출력되지 않았으므로 쓰기가 성공했습니다. 파일의 **소유자**이자 그룹 구성원인 `theo`는 쓸 수 없는데, 단순 그룹 구성원인 `nadia`는 쓸 수 있습니다. `u` 묶음이 먼저 적용되었고 그 값이 `r--`였기 때문입니다. 실무적 교훈은 분명합니다. `u`를 `g`나 `o`보다 더 제한적으로 설정하는 모드는 아무 실익이 없으며 소유자만 막게 됩니다.

### 디렉터리에서 `r`과 `x`는 역할이 다릅니다

많은 사람이 가장 자주 오해하는 지점입니다. 디렉터리에서 `r`은 **이름 목록을 조회**할 권한이고, `x`는 디렉터리를 **통과**해 그 안의 항목에 접근할 권한입니다. 두 권한은 서로 독립적이므로 네 가지 조합이 존재합니다. `theo`가 소유하고 알려진 파일 하나를 담은 디렉터리를 준비한 뒤, 소유자도 그룹 구성원도 아닌 `nadia`(즉 "기타 사용자" 묶음에 해당)로 테스트해 보겠습니다.

```bash
cd /srv/atelier-droits
umask 002
mkdir -p dossier-test
echo "contenu du fichier" > dossier-test/dedans.txt
```

네 가지 조합에 대한 머신의 실제 응답은 다음과 같습니다.

```bash
chmod o=rx /srv/atelier-droits/dossier-test     # drwxrwxr-x 775
sudo -u nadia ls  /srv/atelier-droits/dossier-test
sudo -u nadia cat /srv/atelier-droits/dossier-test/dedans.txt
sudo -u nadia sh -c 'cd /srv/atelier-droits/dossier-test && pwd'
```

```text
dedans.txt
contenu du fichier
/srv/atelier-droits/dossier-test
```

```bash
chmod o=r /srv/atelier-droits/dossier-test      # drwxrwxr-- 774
```

```text
dedans.txt
cat: /srv/atelier-droits/dossier-test/dedans.txt: Permission denied
sh: line 1: cd: /srv/atelier-droits/dossier-test: Permission denied
```

```bash
chmod o=x /srv/atelier-droits/dossier-test      # drwxrwx--x 771
```

```text
ls: cannot open directory '/srv/atelier-droits/dossier-test': Permission denied
contenu du fichier
/srv/atelier-droits/dossier-test
```

```bash
chmod o= /srv/atelier-droits/dossier-test       # drwxrwx--- 770
```

```text
ls: cannot open directory '/srv/atelier-droits/dossier-test': Permission denied
cat: /srv/atelier-droits/dossier-test/dedans.txt: Permission denied
sh: line 1: cd: /srv/atelier-droits/dossier-test: Permission denied
```

결과를 표로 정리하면 다음과 같습니다.

| 디렉터리 권한 | `ls` | 이름을 아는 파일의 `cat` | `cd` |
|---|---|---|---|
| `r-x` | 가능 | 가능 | 가능 |
| `r--` | 가능(이름만) | 불가 | 불가 |
| `--x` | 불가 | 가능 | 가능 |
| `---` | 불가 | 불가 | 불가 |

`r--` 경우는 한 번 더 살펴볼 가치가 있습니다. `ls -l`을 실행하면 알 수 있는 정보가 전혀 없는데도 요란한 출력을 내놓습니다.

```bash
sudo -u nadia ls -l /srv/atelier-droits/dossier-test
```

```text
ls: cannot access '/srv/atelier-droits/dossier-test/dedans.txt': Permission denied
total 0
-????????? ? ? ? ?            ? dedans.txt
```

파일 이름은 디렉터리 자체에서 읽어 오므로(`r` 권한) 표시되지만, 그 외 모든 메타데이터는 파일에 접근해야 알 수 있는데 디렉터리에 `x`가 없어 `ls`가 도달하지 못합니다. 반대로 `--x`는 이른바 "가려진" 디렉터리 상태입니다. 안에 무엇이 들어 있는지는 알 수 없지만, 정확한 파일 이름을 알고 있다면 정상적으로 열 수 있습니다.

다음 두 가지 결론을 반드시 기억하세요.

- `x`가 없는 디렉터리는 `r`이 있더라도 사실상 사용할 수 없으므로 거의 항상 설정 실수입니다.
- 마지막 디렉터리만이 아니라 경로에 포함된 **모든** 디렉터리에 `x` 권한이 있어야 합니다. 파일 자체의 권한이 완전히 열려 있어도 상위 디렉터리 중 하나가 닫혀 있으면 접근할 수 없습니다.

### 파일 삭제는 디렉터리를 수정하는 작업입니다

직관과 어긋나는 지점이 하나 더 있습니다. 파일을 삭제하는 동작은 파일 내부에 쓰는 것이 아니라 디렉터리에서 그 파일의 이름을 제거하는 것입니다. 따라서 커널이 검사하는 권한은 파일 권한이 아니라 **디렉터리**의 권한(`w`와 `x`)입니다.

```bash
mkdir /srv/atelier-droits/bac-a-sable
echo a > /srv/atelier-droits/bac-a-sable/blinde.txt
chmod 0777 /srv/atelier-droits/bac-a-sable          # drwxrwxrwx
chmod 0000 /srv/atelier-droits/bac-a-sable/blinde.txt   # ----------
sudo -u nadia rm /srv/atelier-droits/bac-a-sable/blinde.txt
```

아무 메시지도 나오지 않았습니다. 읽기도 쓰기도 불가능하고 아무 권한도 없는 파일이 제3자에 의해 삭제되었습니다. 이제 정반대 사례를 보겠습니다.

```bash
mkdir /srv/atelier-droits/verrou
echo b > /srv/atelier-droits/verrou/ouvert.txt
chmod 0555 /srv/atelier-droits/verrou               # dr-xr-xr-x, w 없음
chmod 0777 /srv/atelier-droits/verrou/ouvert.txt    # -rwxrwxrwx
sudo -u nadia rm /srv/atelier-droits/verrou/ouvert.txt
```

```text
rm: cannot remove '/srv/atelier-droits/verrou/ouvert.txt': Permission denied
```

```bash
sudo -u nadia sh -c 'echo intrusion >> /srv/atelier-droits/verrou/ouvert.txt'
```

아무 메시지도 나오지 않았습니다. `nadia`는 파일을 삭제할 수는 없지만 그 안에 내용을 쓸 수는 있습니다. 파일의 권한은 파일의 **내용**을 보호하고, 디렉터리의 권한은 파일의 **존재**를 보호합니다. 따라서 민감한 파일을 잠글 때는 파일 자체뿐 아니라 그 파일을 담고 있는 디렉터리의 권한도 함께 확인해야 합니다.

### `chown`과 `chgrp`: 소유자와 그룹

파일이 잘못된 계정에 속해 있다면 권한 비트를 아무리 정확히 맞춰도 소용없습니다. `theo`가 만들어 `theo:theo` 소유가 된 `planning.txt` 파일로 확인해 보겠습니다.

```bash
sudo -u theo chown nadia /srv/atelier-droits/planning.txt
```

```text
chown: changing ownership of '/srv/atelier-droits/planning.txt': Operation not permitted
```

연계 가이드에 나와 있듯 파일 소유권을 다른 사람에게 넘기는 작업은 root만 할 수 있습니다. 그렇지 않으면 누구나 문제가 되는 파일을 남에게 떠넘겨 버릴 수 있기 때문입니다. 반면 그룹 변경에는 가이드가 자세히 다루지 않은 조금 더 세밀한 규칙이 적용됩니다. 파일의 **소유자**라면 본인이 소속된 그룹에 한해 그룹을 직접 바꿀 수 있습니다.

```bash
sudo -u theo chgrp redaction /srv/atelier-droits/planning.txt   # theo는 구성원이므로 허용됨
sudo -u theo chgrp nadia     /srv/atelier-droits/planning.txt   # 구성원이 아님
```

```text
chgrp: changing group of '/srv/atelier-droits/planning.txt': Operation not permitted
```

root 권한이 있으면 연계 가이드의 두 방식이 모두 동작하며, `chown`은 소유자와 그룹을 한 번에 바꿀 수도 있습니다.

```bash
sudo chown nadia:nadia /srv/atelier-droits/planning.txt   # 소유자와 그룹
sudo chown :redaction  /srv/atelier-droits/planning.txt   # 그룹만 변경
stat -c '%U %G %n' /srv/atelier-droits/planning.txt
```

```text
nadia redaction /srv/atelier-droits/planning.txt
```

마지막으로 기억해 둘 사실이 있습니다. `chmod` 역시 소유자(또는 root)여야 실행할 수 있습니다. 일단 파일 소유권이 `nadia`로 넘어가면 `theo`는 더 이상 그 파일의 권한을 바꿀 수 없습니다.

```bash
sudo -u theo chmod 0664 /srv/atelier-droits/planning.txt
```

```text
chmod: changing permissions of '/srv/atelier-droits/planning.txt': Operation not permitted
```

### 재귀 적용과 8진수 `-R`이 거의 항상 잘못되는 이유

디렉터리는 `775`, 파일은 `664`인 작은 트리에 선의로 `chmod -R`을 적용하면 어떤 일이 벌어지는지 보겠습니다.

```bash
cd /srv/atelier-droits
umask 002
mkdir -p projet/config
touch projet/lisezmoi.md projet/config/app.conf
chmod -R 775 /srv/atelier-droits/projet
find /srv/atelier-droits/projet -printf '%m %M %p\n' | sort -k3
```

```text
775 drwxrwxr-x /srv/atelier-droits/projet
775 drwxrwxr-x /srv/atelier-droits/projet/config
775 -rwxrwxr-x /srv/atelier-droits/projet/config/app.conf
775 -rwxrwxr-x /srv/atelier-droits/projet/lisezmoi.md
```

설정 파일까지 실행 가능 파일이 되어 버렸습니다. 같은 숫자라도 파일과 디렉터리에서는 의미가 다른데, `-R`은 둘을 구분하지 않습니다. 연계 가이드에서 제시하는 해법은 두 유형을 나누어 처리하는 것입니다.

```bash
find /srv/atelier-droits/projet -type d -exec chmod 775 {} +
find /srv/atelier-droits/projet -type f -exec chmod 664 {} +
find /srv/atelier-droits/projet -printf '%m %M %p\n' | sort -k3
```

```text
775 drwxrwxr-x /srv/atelier-droits/projet
775 drwxrwxr-x /srv/atelier-droits/projet/config
664 -rw-rw-r-- /srv/atelier-droits/projet/config/app.conf
664 -rw-rw-r-- /srv/atelier-droits/projet/lisezmoi.md
```

`chmod`는 기호 표기법으로 더 짧은 두 번째 해법도 제공합니다. **대문자** `X`는 디렉터리와 이미 실행 권한이 있는 파일에만 `x`를 부여합니다. 기타 사용자에게 닫혀 있던 트리(`770`과 `660`)를 읽기용으로 열어 비교해 보겠습니다.

```bash
chmod -R o+rx /srv/atelier-droits/projet    # 소문자 x
```

```text
775 drwxrwxr-x /srv/atelier-droits/projet
775 drwxrwxr-x /srv/atelier-droits/projet/config
665 -rw-rw-r-x /srv/atelier-droits/projet/config/app.conf
665 -rw-rw-r-x /srv/atelier-droits/projet/lisezmoi.md
```

```bash
chmod -R o+rX /srv/atelier-droits/projet    # 대문자 X
```

```text
775 drwxrwxr-x /srv/atelier-droits/projet
775 drwxrwxr-x /srv/atelier-droits/projet/config
664 -rw-rw-r-- /srv/atelier-droits/projet/config/app.conf
664 -rw-rw-r-- /srv/atelier-droits/projet/lisezmoi.md
```

디렉터리는 통과 가능해졌고 일반 파일은 비실행 상태로 그대로 유지되었습니다. 명령어 하나로 정확히 원하던 결과를 얻었습니다.

검증할 때 혼동하기 쉬운 세부 사항도 하나 있습니다. `find` 역시 파일 권한의 제약을 받습니다. 해당 트리에 `x` 권한이 없는 계정으로 실행하면 루트 디렉터리와 오류 메시지만 출력하므로 마치 빈 디렉터리처럼 보일 수 있습니다.

```text
find: '/srv/atelier-droits/projet': Permission denied
770 drwxrwx--- /srv/atelier-droits/projet
```

### `umask`: 아직 만들지 않은 파일의 기본 권한

새로 만든 파일은 결코 `rwxrwxrwx` 상태로 태어나지 않습니다. 생성 시점에 `umask`라는 마스크가 특정 비트를 제거합니다.

```bash
umask
```

```text
0022
```

```bash
cd /srv/atelier-droits
umask 007
touch u007.txt && mkdir u007.d
stat -c '%a %A %n' u007.txt u007.d
```

```text
660 -rw-rw---- u007.txt
770 drwxrwx--- u007.d
```

기준점은 파일이 `666`, 디렉터리가 `777`입니다. 일반 파일은 생성 시점에 **절대** `x` 비트를 받지 않으며, 방금 작성한 스크립트에 직접 실행 권한을 부여해야 하는 이유가 바로 여기에 있습니다.

자주 쓰이는 값에서는 차이가 드러나지 않지만, `umask`는 뺄셈이 아니라 **마스크**입니다.

```bash
umask 013
touch u013.txt && stat -c '%a %A %n' u013.txt
```

```text
664 -rw-rw-r-- u013.txt
```

단순 뺄셈이었다면 `666 - 013 = 653`이 되었겠지만 실제 결과는 `664`입니다. 커널은 **비트** 단위로 권한을 제거하기 때문입니다. 마스크의 `1`은 `x` 비트를 겨냥하지만 파일에는 애초에 `x` 비트가 없었습니다.

마지막으로 `umask`는 현재 셸에만 적용되며 기존 파일에는 영향을 주지 않습니다. 위 명령을 실행한 뒤 새 세션을 열면 다시 `0022`로 시작합니다. 영구적으로 적용하려면 프로파일 파일에 설정해야 합니다.

### 디렉터리에서의 세 자리 숫자 함정

디렉터리에는 **네 번째** 자리를 차지하는 특수 비트(set-GID, sticky bit)가 붙을 수 있습니다. 이때 `chmod`는 예상과 다르게 동작합니다.

```bash
mkdir /srv/atelier-droits/partage
chmod 2775 /srv/atelier-droits/partage     # set-GID 설정
chmod 775  /srv/atelier-droits/partage     # 일반 모드로 돌아갔다고 착각
stat -c '%a %A %n' /srv/atelier-droits/partage
```

```text
2775 drwxrwsr-x /srv/atelier-droits/partage
```

`s` 비트가 그대로 남아 있으며, 앞에 `0`을 하나 붙인 `chmod 0775` 역시 아무 변화가 없습니다. `man chmod`에도 이 동작이 명시되어 있습니다. "For directories chmod preserves set-user-ID and set-group-ID bits unless you explicitly specify otherwise"(디렉터리의 경우 명시적으로 지정하지 않는 한 `chmod`는 set-user-ID와 set-group-ID 비트를 유지합니다). 이 비트를 실제로 제거하는 세 가지 표기법은 모두 검증되었으며 다음과 같습니다.

```bash
chmod g-s   /srv/atelier-droits/partage    # 기호 표기
chmod 00775 /srv/atelier-droits/partage    # 앞에 0 두 개
chmod =775  /srv/atelier-droits/partage    # 등호(=) 사용
```

```text
775 drwxrwxr-x /srv/atelier-droits/partage
```

반면 **파일**에서는 규칙이 다릅니다. 세 자리 숫자만으로 set-UID 비트가 제거됩니다.

```bash
cd /srv/atelier-droits
touch bin-demo
chmod 4755 bin-demo && stat -c '%a %A' bin-demo
chmod 755  bin-demo && stat -c '%a %A' bin-demo
```

```text
4755 -rwsr-xr-x
755 -rwxr-xr-x
```

바로 이런 미묘한 차이 때문에 자동 검증이 실패하곤 합니다. 명령어가 오류 없이 끝났는데도 실제 모드는 요구한 값과 달라져 있기 때문입니다. 권한을 바꾼 뒤에는 항상 `stat -c '%a'`로 결과를 확인하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `chmod: … Operation not permitted` | 파일 소유자도 root도 아님 |
| `chown: … Operation not permitted` | 파일 소유권 이전은 root만 가능 |
| `chgrp: … Operation not permitted` | 대상 그룹의 구성원이 아님 |
| 권한이 열려 있는 파일을 읽는데 `Permission denied` 발생 | 경로상의 디렉터리 중 하나에 `x` 권한 누락 |
| `ls`는 되지만 `cat`은 실패 | 디렉터리에 `r`만 있고 `x`가 없음 |
| `cat`은 되지만 `ls`는 실패 | 디렉터리에 `x`만 있고 `r`이 없음 |
| `ls -l` 출력에 `?`가 가득 표시됨 | `r`은 있고 `x`가 없어 이름은 읽지만 메타데이터는 읽지 못함 |
| 그룹은 접근되는데 소유자가 차단됨 | 한 수준만 적용되며 `u`가 `g`보다 더 제한적임 |
| `777` 권한의 파일을 삭제할 수 없음 | 파일 삭제 여부는 디렉터리 권한(`w`와 `x`)이 결정 |
| 모든 파일이 실행 가능 상태가 됨 | 8진수로 `chmod -R` 실행; `find -type f/-type d` 또는 대문자 `X` 사용 필요 |
| 결과 모드 앞에 숫자가 한 자리 더 붙어 있음 | set-UID 또는 set-GID가 유지됨; `g-s`, `00…` 또는 `=…` 사용 필요 |
| 새 파일에 기대한 권한이 적용되지 않음 | 셸의 `umask` 설정 영향; `umask` 명령으로 확인 필요 |

### 실습 환경 원복

```bash
sudo rm -rf /srv/atelier-droits
sudo userdel -r theo
sudo userdel -r nadia
sudo groupdel redaction
```
