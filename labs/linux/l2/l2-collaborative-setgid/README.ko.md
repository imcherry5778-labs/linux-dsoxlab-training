# 실습 — set-GID 비트로 협업 디렉터리 구성

## 핵심 복습

[**권한 및 소유권 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/permissions-ownership/) (영문)

디렉터리에 **set-GID** 비트(`chmod g+s`, 또는 네 자리 8진수 모드의 맨 앞 숫자 `2`)를 설정하면 새로 생성되는 파일이 해당 디렉터리의 그룹을 상속받습니다. 여기에 올바른 그룹 소유권과 `g+w` 권한을 결합하면 협업 디렉터리가 완성됩니다. 연계 가이드에서는 공유 디렉터리에서의 그룹 협업을 실제로 동작하게 만드는 요소이므로, 적절히 조정된 UMASK의 자연스러운 짝으로 설명합니다. `ls -ld` 출력에서는 그룹 실행 비트 자리에 `s`가 표시됩니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 디렉터리 `/srv/chantier`와 `redaction` 그룹, 그리고 `nadia` 및 `pierre` 계정을 사용합니다. 실제 챌린지에서는 다른 경로, 다른 그룹, 다른 계정을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다.

### 시연 환경 구성

```bash
sudo groupadd redaction
sudo useradd -m -G redaction nadia
sudo useradd -m -G redaction pierre
sudo mkdir -p /srv/chantier
sudo chown root:root /srv/chantier
sudo chmod 0755 /srv/chantier
```

권한을 바꾸기 전에 먼저 현재 상태를 확인해 보겠습니다.

```bash
ls -ld /srv/chantier
stat -c '%n %a %U:%G' /srv/chantier
id nadia
```

```text
drwxr-xr-x. 2 root root 6 Jul 22 12:20 /srv/chantier
/srv/chantier 755 root:root
uid=1005(nadia) gid=1008(nadia) groups=1008(nadia),1007(redaction)
```

`id` 출력에서 두 가지를 확인할 수 있습니다. `nadia`에게는 본인 이름과 같은 **기본 그룹**(`gid=1008(nadia)`)이 있고, `redaction`은 **보조** 그룹일 뿐입니다. 이어서 살펴볼 모든 문제가 바로 여기서 비롯됩니다.

`drwxr-xr-x.` 끝에 붙은 점(`.`)은 일반 권한과는 무관하며, 이 VM에서 활성화된 SELinux 컨텍스트가 설정되어 있음을 나타냅니다(`getenforce`는 강제(`Enforcing`) 모드를 반환합니다).

### 문제 상황: 모든 파일이 작성자의 그룹을 유지함

먼저 set-GID 비트 **없이** 디렉터리에 올바른 그룹 소유권과 그룹 쓰기 권한만 부여해 보겠습니다.

```bash
sudo chgrp redaction /srv/chantier
sudo chmod 0770 /srv/chantier
ls -ld /srv/chantier
```

```text
drwxrwx---. 2 root redaction 6 Jul 22 12:20 /srv/chantier
```

디렉터리의 그룹도 올바르고, 두 계정 모두 디렉터리 안에 쓸 수 있습니다. 그런데도 협업은 이루어지지 않습니다.

```bash
sudo -u nadia touch /srv/chantier/plan.md
sudo ls -l /srv/chantier/plan.md
```

```text
-rw-r--r--. 1 nadia nadia 0 Jul 22 12:20 /srv/chantier/plan.md
```

파일이 `redaction`이 아니라 **`nadia` 그룹**으로 생성되었습니다. 기본적으로 새 파일은 **작성자의 기본 그룹**을 그대로 따르기 때문입니다. 그 결과는 바로 드러납니다.

```bash
sudo -u pierre sh -c 'echo revision >> /srv/chantier/plan.md'
```

```text
sh: line 1: /srv/chantier/plan.md: Permission denied
```

`pierre`는 `redaction` 그룹의 구성원이지만, 정작 파일이 `redaction` 그룹 소속이 아닙니다. 다른 사람의 작업을 아무도 이어서 수정할 수 없는 공유 디렉터리는 진정한 협업 디렉터리가 아닙니다.

참고로 `0770` 권한이 설정된 디렉터리에서는 본인의 관리자 계정이 해당 그룹 구성원이 아니므로, 일반 `ls -l /srv/chantier` 명령은 `Permission denied`로 실패합니다. 디렉터리가 고장 났다고 오해하지 않도록 반드시 `sudo ls -l`을 사용하세요.

### set-GID 비트 설정하기

```bash
sudo chmod g+s /srv/chantier
sudo ls -ld /srv/chantier
sudo stat -c '%a' /srv/chantier
```

```text
drwxrws---. 2 root redaction 21 Jul 22 12:20 /srv/chantier
2770
```

그룹의 `x` 자리가 **`s`로** 바뀌고, 8진수 모드 앞에도 한 자리가 추가되어 `770`이 `2770`이 되었습니다. 다음 두 표기는 완전히 동일합니다.

```bash
sudo chmod g+s /srv/chantier      # 심볼릭 표기
sudo chmod 2770 /srv/chantier     # 8진수 표기, 맨 앞의 2가 set-GID
```

이제 새로 생성하는 파일은 디렉터리의 그룹을 상속받습니다.

```bash
sudo -u nadia touch /srv/chantier/note.md
sudo ls -l /srv/chantier
```

```text
-rw-r--r--. 1 nadia redaction 0 Jul 22 12:20 note.md
-rw-r--r--. 1 nadia nadia     0 Jul 22 12:20 plan.md
```

비트를 설정한 뒤에 만든 `note.md`는 `redaction` 그룹을 가졌습니다. 그 이전에 만들었던 `plan.md`는 바뀌지 않았으며, 이 부분은 뒤에서 다시 다루겠습니다.

### 소문자 `s`와 실수를 드러내는 대문자 `S`

set-GID 비트는 그룹의 `x` 자리에 표시됩니다. 만약 해당 `x` 권한이 빠져 있으면 `ls`는 이를 **대문자**로 표시해 알려 줍니다.

```bash
sudo chmod g-x /srv/chantier
sudo stat -c '%a %A' /srv/chantier
```

```text
2760 drwxrwS---
```

set-GID 비트는 분명 설정되어 있지만(`2`가 있음), 그룹이 디렉터리를 **탐색**할 수 없습니다. 아무도 디렉터리 안으로 들어갈 수 없으므로 그룹 상속 기능도 쓸모가 없어집니다. 대문자 `S`가 보인다면 거의 언제나 `g+x`를 빼먹었다는 신호입니다.

```bash
sudo chmod g+x /srv/chantier
sudo stat -c '%a %A' /srv/chantier
```

```text
2770 drwxrws---
```

### 숫자 모드 `chmod`의 함정

**디렉터리**에서는 일반적인 숫자 모드를 지정해도(네 자리 숫자라도) `chmod`가 set-GID 비트를 지우지 않습니다.

```bash
sudo chmod g+s /srv/chantier  ; sudo stat -c '%a %A' /srv/chantier
sudo chmod 755 /srv/chantier  ; sudo stat -c '%a %A' /srv/chantier
sudo chmod 0755 /srv/chantier ; sudo stat -c '%a %A' /srv/chantier
```

```text
2755 drwxr-sr-x
2755 drwxr-sr-x
2755 drwxr-sr-x
```

두 번의 "초기화" 시도 이후에도 비트가 그대로 남아 있습니다. 이것은 오류가 아니라 `man chmod`의 *SETUID AND SETGID BITS* 절에 명시된 동작입니다.

> 디렉터리의 경우, 명시적으로 해제하도록 지정하지 않는 한 `chmod`는 set-user-ID 및 set-group-ID 비트를 유지합니다. `u+s`나 `g-s` 같은 심볼릭 모드로 이 비트를 설정하거나 해제할 수 있습니다. 숫자 모드로 디렉터리의 이 비트를 해제하려면 `00755`처럼 선행 0을 하나 더 붙이거나, `-6000`처럼 선행 마이너스 기호를 쓰거나, `=755`처럼 선행 등호 기호를 사용해야 합니다.

안내된 세 가지 방식 모두 실제로 정상 동작함을 확인할 수 있습니다.

```bash
sudo chmod g-s /srv/chantier   ; sudo stat -c '%a %A' /srv/chantier   # 755 drwxr-xr-x
sudo chmod 00755 /srv/chantier ; sudo stat -c '%a %A' /srv/chantier   # 755 drwxr-xr-x
sudo chmod =755 /srv/chantier  ; sudo stat -c '%a %A' /srv/chantier   # 755 drwxr-xr-x
```

set-GID를 제거할 때는 **`g-s` 옵션**을 쓰는 습관을 들이세요. 그리고 숫자 `chmod`를 실행한 뒤에도 감사 도구에서 디렉터리에 여전히 set-GID가 남아 있다고 보고한다면, 감사 도구가 틀린 것이 아닙니다.

### 그룹 상속만으로는 부족함: UMASK

디렉터리를 다시 `2770`으로 되돌린 뒤 앞서 그룹을 상속받은 파일을 살펴보겠습니다. 분명 `redaction` 그룹 소속인데도 결과는 다음과 같습니다.

```bash
sudo -u pierre sh -c 'echo revision >> /srv/chantier/note.md'
```

```text
sh: line 1: /srv/chantier/note.md: Permission denied
```

원인은 파일 권한 모드 `-rw-r--r--`에 있습니다. 그룹에게 **읽기** 권한은 있지만 **쓰기** 권한이 없습니다. set-GID는 올바른 그룹 소유권만 지정해 줄 뿐 접근 권한까지는 부여하지 않습니다. 새 파일의 권한은 작성자의 **UMASK**에 의해 결정되며, 연계 가이드에서는 이를 "새 파일에서 제거할 권한을 정의하는 값"으로 설명합니다. 기본값은 **022**입니다.

```bash
sudo -u nadia sh -c 'umask'
```

```text
0022
```

`022`는 그룹의 쓰기 권한을 제거하므로 `-rw-r--r--`가 됩니다. 그룹 권한을 전혀 제거하지 않는 UMASK를 적용하면 파일이 처음부터 두 사람이 함께 편집할 수 있는 상태로 생성됩니다.

```bash
sudo -u nadia sh -c 'umask 007; touch /srv/chantier/agenda.md'
sudo ls -l /srv/chantier/agenda.md
sudo -u pierre sh -c 'echo revision >> /srv/chantier/agenda.md'
sudo ls -l /srv/chantier/agenda.md
```

```text
-rw-rw----. 1 nadia redaction 0 Jul 22 12:20 /srv/chantier/agenda.md
-rw-rw----. 1 nadia redaction 9 Jul 22 12:20 /srv/chantier/agenda.md
```

이번에는 `pierre`가 정상적으로 쓸 수 있고 파일 크기도 늘어났습니다. `007`은 "기타 사용자(others)"의 모든 권한을 제거하고 그룹 권한은 그대로 둡니다. `002`도 그룹에 쓰기 권한을 남기지만 모든 사용자에게 읽기 권한을 허용하며, 실제 생성된 권한 모드에서 그 차이를 확인할 수 있습니다.

```bash
sudo -u nadia sh -c 'umask 002; touch /srv/chantier/essai-002.md'
sudo ls -l /srv/chantier/essai-002.md
```

```text
-rw-rw-r--. 1 nadia redaction 0 Jul 22 12:23 /srv/chantier/essai-002.md
```

> **연계 가이드에서 권장하는 보안 강화(하드닝) 값 `027`에 주의하세요.** 연계 가이드는 이 값을 "기타 사용자는 차단, 그룹은 읽기 전용"으로 설명하며 정확히 그대로 동작합니다.
>
> ```bash
> sudo -u nadia sh -c 'umask 027; touch /srv/chantier/essai-027.md'
> sudo ls -l /srv/chantier/essai-027.md
> sudo -u pierre sh -c 'echo x >> /srv/chantier/essai-027.md'
> ```
>
> ```text
> -rw-r-----. 1 nadia redaction 0 Jul 22 12:20 /srv/chantier/essai-027.md
> sh: line 1: /srv/chantier/essai-027.md: Permission denied
> ```
>
> `027` 아래에서는 그룹이 **읽기**만 가능하고 수정할 수 없습니다. 공동 편집이 필요한 디렉터리에서는 `007`(또는 `002`)이 필요합니다. 따라서 시스템 전역 보안 강화와 특정 서비스의 협업 요구사항은 서로 충돌하게 두지 말고 각각 알맞은 위치에서 따로 설정해야 합니다.

셸에서 직접 입력한 `umask`는 그 셸이 종료되면 사라집니다. 연계 가이드에서는 이를 영구적으로 적용하는 두 곳을 안내합니다. `useradd`와 `pam_umask`가 사용하는 `/etc/login.defs`, 그리고 대화형 셸을 위한 `/etc/profile.d/` 내의 전용 파일입니다. 두 번째 방식의 효과는 로그인 셸에서 즉시 확인할 수 있습니다.

```bash
sudo -u nadia bash -lc 'umask'                                    # 0022
echo 'umask 007' | sudo tee /etc/profile.d/99-chantier-demo.sh
sudo -u nadia bash -lc 'umask'                                    # 0007
sudo rm -f /etc/profile.d/99-chantier-demo.sh
sudo -u nadia bash -lc 'umask'                                    # 0022
```

적용하기 전에 영향 범위를 반드시 고려하세요. `/etc/profile.d/`에 둔 파일은 해당 그룹 구성원뿐만 아니라 로그인 셸을 여는 **모든** 계정에 적용됩니다.

### 하위 디렉터리도 set-GID 비트를 상속받음

이 구성을 장기적으로 유지할 수 있게 만드는 핵심 특징입니다. set-GID는 디렉터리를 새로 만들 때마다 일일이 다시 설정하지 않아도 하위 계층으로 단계적으로 전파됩니다.

```bash
sudo -u nadia sh -c 'umask 007; mkdir /srv/chantier/brouillons'
sudo stat -c '%n %a %A %U:%G' /srv/chantier/brouillons
```

```text
/srv/chantier/brouillons 2770 drwxrws--- nadia:redaction
```

하위 디렉터리가 그룹 소유권과 set-GID 비트 자체를 **모두** 상속받았습니다. 이제 그 안에 생성되는 모든 항목도 차례대로 상속받게 됩니다.

### 기존 파일에 소급 적용하기

상속은 앞으로 생성되는 항목에만 적용됩니다. 기존 파일은 원래의 그룹을 그대로 유지하므로 직접 찾아서 보정해 주어야 합니다.

```bash
sudo chgrp -R redaction /srv/chantier
sudo chmod -R g+w /srv/chantier
sudo ls -l /srv/chantier
```

```text
-rw-rw----. 1 nadia redaction 9 Jul 22 12:20 agenda.md
-rw-rw----. 1 nadia redaction 0 Jul 22 12:20 essai-027.md
-rw-rw-r--. 1 nadia redaction 0 Jul 22 12:20 note.md
-rw-rw-r--. 1 nadia redaction 0 Jul 22 12:20 plan.md
```

(발췌: 여기서는 일반 파일만 표시했습니다.)

반드시 **두 명령을 모두** 실행해야 합니다. `chgrp -R`만 실행하면 그룹만 바뀌고 파일 권한은 여전히 `-rw-r--r--`로 남아 그룹 쓰기가 막혀 있습니다.

또한 반드시 심볼릭 모드를 사용하세요. 같은 디렉터리 트리에 `chmod -R 770`을 실행하면 다음과 같은 결과가 발생합니다.

```bash
sudo chmod -R 770 /srv/chantier
sudo ls -l /srv/chantier
sudo stat -c '%n %a %A' /srv/chantier /srv/chantier/brouillons
```

```text
-rwxrwx---. 1 nadia redaction 9 Jul 22 12:20 agenda.md
drwxrws---. 2 nadia redaction 6 Jul 22 12:20 brouillons
-rwxrwx---. 1 nadia redaction 0 Jul 22 12:23 essai-002.md
...
/srv/chantier 2770 drwxrws---
/srv/chantier/brouillons 2770 drwxrws---
```

아무도 원하지 않았던 일반 파일들이 전부 **실행 가능** 상태로 변해 버렸고, 반면 디렉터리의 set-GID는 앞에서 본 것처럼 그대로 살아남았습니다. 결국 재귀적 숫자 모드는 의도한 것과 정반대의 결과를 만들어 냅니다.

### `cp`는 상속되고, `mv`는 상속되지 않음

운영 환경에서 가장 큰 문제를 일으키는 함정입니다. 파일을 협업 디렉터리로 이동(`mv`)해도 그룹은 바뀌지 **않습니다**.

```bash
sudo -u nadia sh -c 'umask 007; touch /home/nadia/source-a.md /home/nadia/source-b.md'
sudo -u nadia cp /home/nadia/source-a.md /srv/chantier/copie.md
sudo -u nadia mv /home/nadia/source-b.md /srv/chantier/deplace.md
sudo ls -l /srv/chantier/copie.md /srv/chantier/deplace.md
```

```text
-rw-r-----. 1 nadia redaction 0 Jul 22 12:21 /srv/chantier/copie.md
-rw-rw----. 1 nadia nadia     0 Jul 22 12:21 /srv/chantier/deplace.md
```

`cp`는 대상 디렉터리에 새 파일을 **생성**하므로 set-GID와 실행 시점의 UMASK가 모두 적용됩니다(이 셸의 UMASK가 `022`였기 때문에 `-rw-r-----`가 됨). 반면 같은 파일 시스템 내부에서의 `mv`는 새 파일을 만들지 않고 이름만 바꿉니다. 따라서 파일이 원래 그룹인 `nadia`를 그대로 유지한 채 옮겨지며 다른 구성원은 이를 수정할 수 없게 됩니다.

소유권을 명시적으로 **보존**하는 `cp -p`에서도 같은 결과가 나타납니다.

```bash
sudo -u nadia sh -c 'umask 007; touch /home/nadia/source-c.md'
sudo -u nadia cp -p /home/nadia/source-c.md /srv/chantier/copie-p.md
sudo ls -l /srv/chantier/copie-p.md
```

```text
-rw-rw----. 1 nadia nadia 0 Jul 22 12:21 /srv/chantier/copie-p.md
```

협업 디렉터리로 `mv`나 `cp -p`를 수행한 뒤에는 반드시 `chgrp`를 다시 실행하세요.

`root` 계정 역시 이 규칙의 예외가 아닙니다. `root`가 협업 디렉터리 안에 만든 파일도 다른 사용자와 마찬가지로 디렉터리의 그룹을 상속받습니다.

```bash
sudo touch /srv/chantier/rapport-root.md
sudo ls -l /srv/chantier/rapport-root.md
```

```text
-rw-r--r--. 1 root redaction 0 Jul 22 12:21 /srv/chantier/rapport-root.md
```

### 타인의 파일 삭제 방지하기: sticky 비트

그룹 쓰기 권한이 있는 디렉터리에서는 모든 구성원이 자신이 수정할 수조차 없는 타인의 파일을 삭제할 수 있습니다.

```bash
sudo -u pierre rm /srv/chantier/note.md      # 아무 경고 없이 바로 삭제됨
```

파일 삭제는 파일 자체가 아니라 **디렉터리**에 대한 쓰기 권한으로 결정됩니다. 연계 가이드는 쓰기 가능한 공유 디렉터리의 이러한 문제를 다루며 그 해법으로 **sticky 비트**(`chmod a+t`, 또는 맨 앞 숫자 `1`)를 제시합니다. 대표적인 예가 `1777` 권한을 가진 `/tmp`와 `/var/tmp`이며, 다음과 같이 확인할 수 있습니다.

```bash
ls -ld /tmp /var/tmp
```

```text
drwxrwxrwt.  9 root root 4096 Jul 22 12:20 /tmp
drwxrwxrwt. 10 root root 4096 Jul 22 12:20 /var/tmp
```

sticky 비트는 set-GID와 아무런 충돌 없이 함께 조합할 수 있습니다.

```bash
sudo chmod +t /srv/chantier
sudo stat -c '%a %A' /srv/chantier
sudo -u pierre rm /srv/chantier/plan.md
```

```text
3770 drwxrws--T
rm: cannot remove '/srv/chantier/plan.md': Operation not permitted
```

권한 모드가 `3770`(set-GID의 `2` + sticky 비트의 `1`)으로 바뀌었습니다. `man chmod`는 sticky 비트를 *제한 삭제 플래그(restricted deletion flag)*라고 부르며, 비특권 사용자가 파일 소유자나 디렉터리 소유자가 아닌 한 해당 디렉터리 안의 파일을 삭제하거나 이름을 바꾸지 못하도록 막는 기능으로 정의합니다. 따라서 각 구성원은 자신의 파일만 관리할 수 있게 됩니다.

```bash
sudo -u pierre sh -c 'umask 007; touch /srv/chantier/relecture.md'
sudo -u pierre rm /srv/chantier/relecture.md      # 성공: 자기 소유 파일이므로 삭제 가능
```

`drwxrws--T`의 **대문자** `T`는 `S`와 같은 규칙을 따릅니다. sticky 비트는 "기타 사용자(others)"의 `x` 자리에 표시되며, 여기서는 기타 사용자에게 `x` 권한이 없으므로 대문자로 나타납니다. 모든 사용자에게 열려 있는 `/tmp`에서는 소문자 `t`로 표시됩니다.

숫자 `chmod`와 관련해 한 가지 세부 사항이 더 있습니다. 현재 `3770` 상태인 이 디렉터리에 앞서 본 `chmod -R 770`을 실행하면 권한 모드가 `2770`으로 떨어집니다. set-GID는 그대로 유지되지만 sticky 비트는 숫자 모드에 의해 **해제**됩니다. 두 특수 비트는 똑같이 취급되지 않습니다.

### 설정된 특수 비트 목록 점검하기

연계 가이드에서는 기준 목록과 비교하기 위해 setuid 및 setgid 실행 파일을 검색하는 방법을 제시합니다.

```bash
sudo find / -xdev -type f \( -perm -4000 -o -perm -2000 \) | sort
```

이 AlmaLinux 10 VM에서는 짧고 정상적인 시스템 바이너리 목록만 반환됩니다.

```text
/usr/bin/chage
/usr/bin/chfn
/usr/bin/chsh
/usr/bin/crontab
/usr/bin/gpasswd
/usr/bin/mount
/usr/bin/newgrp
/usr/bin/passwd
/usr/bin/pkexec
/usr/bin/su
/usr/bin/sudo
/usr/bin/umount
/usr/bin/write
/usr/lib/polkit-1/polkit-agent-helper-1
/usr/libexec/utempter/utempter
/usr/sbin/grub2-set-bootflag
/usr/sbin/mount.nfs
/usr/sbin/pam_timestamp_check
/usr/sbin/unix_chkpwd
```

같은 비트의 두 가지 용도를 혼동하지 마세요. 위 명령은 `-type f`, 즉 **실행 파일**을 대상으로 하며, 실행 파일에서의 setgid는 프로그램을 해당 그룹의 권한으로 실행하게 만듭니다. 따라서 협업 디렉터리는 이 명령에 나타나지 않습니다. 협업 디렉터리를 찾으려면 `-type d`를 사용하세요.

```bash
sudo find /srv -xdev -type d -perm -2000
```

```text
/srv/chantier
/srv/chantier/brouillons
```

하나의 비트지만 의미는 두 가지입니다. 실행 파일에서는 주의 깊게 감시해야 할 권한 상승 수단이고, 디렉터리에서는 단순한 그룹 상속 기능입니다. 연계 가이드에서 강조하듯 setuid나 setgid 비트는 절대 일괄 제거하지 마세요. 먼저 목록을 파악하고 문서화한 뒤 기준 목록과 비교하는 것이 올바른 절차입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 새 파일이 올바른 그룹으로 생성되지 않음 | 디렉터리에 set-GID 비트가 설정되지 않았거나, 파일 생성 이후에 설정됨 |
| `ls -ld` 출력에 대문자 `S`가 표시됨 | 디렉터리에 그룹의 `x` 권한이 없음: `chmod g+x` 실행 필요 |
| `chmod 0755` 실행 후에도 set-GID 비트가 남아 있음 | 디렉터리에서는 숫자 모드 `chmod`가 set-GID를 유지함: `g-s`, `00755`, `=755` 중 하나 사용 필요 |
| 그룹 소유권은 맞는데 구성원이 쓰기 시 `Permission denied` 발생 | 작성자의 UMASK가 `g+w`를 제거함(`022`와 `027`은 제거, `007`과 `002`는 유지) |
| `mv`로 옮긴 파일이 기존 그룹을 그대로 유지함 | `mv`는 새 파일을 생성하지 않고 이름만 바꾸므로 set-GID가 적용되지 않음(`cp -p`도 동일) |
| 기존 파일들의 그룹이 바뀌지 않음 | 상속은 앞으로 생성되는 파일에만 적용됨: `chgrp -R` 실행 후 `chmod -R g+w` 적용 필요 |
| 모든 일반 파일이 실행 가능 상태가 됨 | 재귀적 숫자 모드 `chmod -R`을 사용함: 심볼릭 모드를 사용해야 함 |
| 구성원이 다른 사람의 파일을 삭제할 수 있음 | 파일 삭제는 디렉터리의 쓰기 권한에 좌우됨: sticky 비트(`chmod +t`) 설정 필요 |
| 디렉터리에 일반 `ls` 실행 시 `Permission denied` 발생 | 현재 계정이 그룹 구성원이 아니고 디렉터리 권한이 `0770`임: `sudo` 사용 필요 |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo rm -rf /srv/chantier
sudo userdel -r nadia
sudo userdel -r pierre
sudo groupdel redaction
sudo rm -f /etc/profile.d/99-chantier-demo.sh
```

마지막 `rm`은 결코 사소한 마무리가 아닙니다. `/etc/profile.d/`에 파일을 남겨 두면 시연용 디렉터리가 사라진 뒤에도 머신의 **모든** 계정 UMASK가 계속 변경된 상태로 남게 됩니다.
