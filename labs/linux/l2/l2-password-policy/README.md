# 실습 — 비밀번호 만료 기간 및 복잡성 정책

## 핵심 복습

[**사용자 및 그룹 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/users-groups/) (영문)

`chage -M <max> -m <min> -W <warn> <user>`는 계정별 비밀번호 만료 정책을 설정하고(`chage -l`로 확인), `/etc/login.defs`는 새로 생성되는 계정에 적용될 기본값(`PASS_MAX_DAYS` 등)을 보관합니다. `/etc/security/pwquality.conf`는 최소 길이(`minlen`)와 같은 비밀번호 복잡성 규칙을 강제합니다.

## 개념 및 실습 강의

아래 예제에서는 `pwd-demo-lea`와 `pwd-demo-tom`이라는 두 개의 시연용 계정을 사용하며, 챌린지와는 다른 기간과 길이 값을 적용합니다. 실제 챌린지에서는 다른 계정과 다른 수치를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설정 원리와 절차를 익히는 것입니다.

이 페이지의 모든 출력 결과는 AlmaLinux 10.2 VM에서 직접 실행해 수집한 것입니다.

### 세 가지 설정, 세 개의 위치, 세 가지 적용 범위

이 세 가지를 혼동하면 실무와 시험에서 가장 큰 대가를 치르게 됩니다.

| 설정 대상 | 설정 위치 | 적용 대상 |
|---|---|---|
| 특정 계정의 비밀번호 만료 기간 | `chage` (`/etc/shadow`에 기록) | 해당 계정에 즉시 적용 |
| 기본 비밀번호 만료 기간 | `/etc/login.defs` | **이후에** 생성되는 계정만 적용(기존 계정은 변경 안 됨) |
| 비밀번호에 요구되는 복잡성 품질 | `/etc/security/pwquality.conf` | 모든 비밀번호 입력에 즉시 적용 |

따라서 `/etc/login.defs`의 보안 설정을 강화하더라도 이미 존재하는 계정에는 **전혀** 영향을 미치지 않으며, 한 계정에 `chage`를 적용해도 다음에 생성될 계정에는 반영되지 않습니다. 두 설정을 모두 구성해야 합니다.

### 시연 환경 구성

```bash
sudo useradd -m -s /bin/bash pwd-demo-lea
id pwd-demo-lea
```

```text
uid=1005(pwd-demo-lea) gid=1007(pwd-demo-lea) groups=1007(pwd-demo-lea)
```

아무것도 설정하기 전에 계정이 생성 시점에 부여받은 기본값을 먼저 확인해 보겠습니다.

```bash
sudo chage -l pwd-demo-lea
```

```text
Last password change					: Jul 22, 2026
Password expires					: never
Password inactive					: never
Account expires						: never
Minimum number of days between password change		: 0
Maximum number of days between password change		: 99999
Number of days of warning before password expires	: 7
```

`99999`일은 약 273년에 해당하며, 사실상 "만료 없음(never)"을 뜻합니다. 이 값들은 임의로 정해진 것이 아니라 `useradd` 실행 시점에 `/etc/login.defs`에서 복사된 것입니다. 이 동작은 아래에서 다시 다루겠습니다.

`chage -l`의 항목 라벨은 로케일에 따라 번역되는 문자열이므로, 출력을 파싱하는 스크립트는 머신의 언어 설정이 바뀌는 순간 깨질 수 있습니다. 이 VM에서는 프랑스어 로케일이 설치되어 있지 않아(`locale -a | grep '^fr'`가 아무것도 반환하지 않으며 `LC_ALL=fr_FR.UTF-8`을 지정해도 영어로 출력됨) 당장 문제가 생기지 않지만, 어느 환경에서나 안전하게 동작하도록 `sudo LC_ALL=C chage -l pwd-demo-lea`를 사용하는 습관을 들이세요.

막 생성된 계정에는 아직 사용할 수 있는 비밀번호가 설정되어 있지 않습니다. 연계 가이드에서도 설명하듯 `/etc/shadow`의 비밀번호 필드에 `!`가 들어 있는 것을 확인할 수 있습니다.

```bash
sudo passwd -S pwd-demo-lea
sudo awk -F: '$1=="pwd-demo-lea" {print $1" : ["$2"]"}' /etc/shadow
```

```text
pwd-demo-lea L 2026-07-22 0 99999 7 -1
pwd-demo-lea : [!]
```

### 계정별 정책 설정하기: `chage -M`, `-m`, `-W`

세 가지 옵션은 명령어 한 줄로 한꺼번에 설정할 수 있습니다.

```bash
sudo chage -M 45 -m 3 -W 10 pwd-demo-lea
sudo chage -l pwd-demo-lea
```

```text
Last password change					: Jul 22, 2026
Password expires					: Sep 05, 2026
Password inactive					: never
Account expires						: never
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
Number of days of warning before password expires	: 10
```

- **`-M`** (최대 사용 기간): 이 일수가 지나면 비밀번호를 반드시 변경해야 합니다. `Password expires` 줄은 직접 입력하는 값이 아니라 마지막 변경일에 최대 사용 기간을 더해 **자동 계산되는 값**입니다. 여기서는 7월 22일(Jul 22)에 45일을 더해 9월 5일(Sep 05)이 되었습니다.
- **`-m`** (최소 사용 기간): 사용자가 비밀번호를 다시 변경할 수 **없는** 대기 일수입니다. 비밀번호를 연속으로 여러 번 바꿔 이전 비밀번호로 되돌리는 이력 우회 행위를 막아 줍니다.
- **`-W`** (경고 기간): 만료 기한 전에 경고를 표시할 일수입니다.

이 세 가지 설정은 `/etc/shadow`의 4, 5, 6번째 필드에 저장됩니다.

```bash
sudo awk -F: '$1=="pwd-demo-lea"' /etc/shadow
```

```text
pwd-demo-lea:!:20656:3:45:10:::
```

세 번째 필드(`20656`)는 **1970년 1월 1일부터 경과한 일수**로 계산한 마지막 비밀번호 변경일입니다. `chage -l`이 사람이 읽을 수 있는 날짜로 변환해 주는 값이 바로 이 숫자이며, 직접 변환해 볼 수도 있습니다.

```bash
date -u -d "@$((20656*86400))" +%F
```

```text
2026-07-22
```

이 줄을 절대 수동으로 편집하지 마세요. 연계 가이드에서 경고하듯 `/etc/shadow`에 글자 하나만 잘못 들어가도 `root`를 포함한 모든 로그인이 막힐 수 있으며, 전용 도구(`chage`, `usermod`, `passwd`)는 파일에 쓰기 전에 안전하게 잠금(lock)을 획득합니다.

### `-m` 옵션이 실제로 막는 것

계정에 비밀번호를 설정한 뒤, 사용자가 자신의 세션에서 곧바로 비밀번호를 다시 바꾸려 할 때 어떤 일이 벌어지는지 살펴보겠습니다.

```bash
sudo passwd pwd-demo-lea
sudo passwd -S pwd-demo-lea
```

```text
New password: Retype new password: passwd: password updated successfully
pwd-demo-lea P 2026-07-22 3 45 10 -1
```

두 번째 필드가 `L`에서 `P`로 바뀌어 이제 사용할 수 있는 비밀번호가 설정되었습니다. 그러나 사용자가 즉시 비밀번호를 다시 변경하려고 시도하면 거부됩니다.

```bash
passwd                                     # pwd-demo-lea 세션에서 실행
```

```text
Current password: New password: You must wait longer to change your password.
passwd: Authentication token manipulation error
passwd: password unchanged
```

반면 `root`는 최소 사용 기간의 제약을 받지 않습니다. 같은 작업을 `sudo passwd pwd-demo-lea`로 실행하면 문제없이 통과합니다.

```text
New password: Retype new password: passwd: password updated successfully
```

실무적인 시사점을 기억하세요. 높은 `-m` 값은 관리자에게는 제약이 되지 않으면서 사용자에게만 불편을 줍니다. 최소 기간이 지나지 않았는데 사용자가 비밀번호를 바꿔야 하는 상황이라면, 기다리라고 안내하기보다 일시적으로 최소 기간을 0으로 낮춰 주세요(`sudo chage -m 0 <account>`).

### 자주 잊는 두 가지 항목: `-I`와 `-E`

`chage -l`은 일곱 줄을 출력하지만 챌린지에서는 그중 세 가지만 다룹니다. 나머지 두 설정도 앞선 항목들과 혼동하지 않기 위해서라도 반드시 알아 두어야 합니다.

**`-I` (inactive)** 옵션은 비밀번호가 만료된 **이후**의 유예 기간을 추가합니다. 매뉴얼에서는 이를 "비밀번호 만료 후 계정이 잠기기까지의 비활성 일수 설정"(*Set the number of days of inactivity after a password has expired before the account is locked*)이라고 정의하며, 계정이 잠긴 뒤에는 관리자에게 연락해야 다시 접근할 수 있다고 명시합니다. 즉, 사전 경고가 아니라 만료 후 주어지는 유예 기간입니다.

```bash
sudo chage -I 5 pwd-demo-lea
sudo chage -l pwd-demo-lea
```

```text
Last password change					: Jul 22, 2026
Password expires					: Sep 05, 2026
Password inactive					: Sep 10, 2026
Account expires						: never
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
Number of days of warning before password expires	: 10
```

여기서도 `Password inactive`는 9월 5일(Sep 05)에 5일을 더해 **자동 계산된** 날짜입니다.

**`-E` (expire)** 옵션은 비밀번호 만료와는 별개로 **계정** 자체를 닫습니다.

```bash
sudo chage -E 2026-11-30 pwd-demo-lea
sudo chage -l pwd-demo-lea
```

```text
Last password change					: Jul 22, 2026
Password expires					: Sep 05, 2026
Password inactive					: Sep 10, 2026
Account expires						: Nov 30, 2026
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
Number of days of warning before password expires	: 10
```

> **`Password expires`와 `Account expires`는 서로 다른 개념입니다.** 비밀번호가 만료된 경우에는 새 비밀번호를 입력하면 복구할 수 있습니다. 반면 계정이 만료되면 SSH 키를 포함한 **모든** 로그인이 차단됩니다. 연계 가이드에서 강조하듯, `passwd -l`은 SSH 키 로그인을 막지 못하므로 접근을 완전히 차단하는 유일한 방법이 바로 계정 만료 설정입니다. 따라서 이 옵션은 비밀번호 주기 정책이 아니라 퇴사자 처리 체크리스트에 속하는 작업입니다.

값으로 `-1`을 지정하면 두 항목을 다시 `never`로 되돌릴 수 있습니다.

```bash
sudo chage -I -1 -E -1 pwd-demo-lea
```

### 이미 오래된 비밀번호에 정책을 적용할 때

비밀번호를 오래전에 변경한 계정에 `-M`을 설정하더라도 만료일이 뒤로 밀리지 않습니다. 만료 기한은 **마지막 변경일**을 기준으로 계산되므로 과거 날짜가 될 수 있습니다.

```bash
sudo chage -d 2026-01-10 pwd-demo-lea     # 오래된 비밀번호 상태 시뮬레이션
sudo chage -l pwd-demo-lea
```

```text
Last password change					: Jan 10, 2026
Password expires					: Feb 24, 2026
Password inactive					: never
Account expires						: never
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
Number of days of warning before password expires	: 10
```

이는 정상적인 동작입니다. 이미 운영 중인 서버들에 정책을 강화해 일괄 적용하면 새 최대 기간보다 오래된 비밀번호가 한꺼번에 만료됩니다. 사전에 공지하거나 `chage -d`로 만료 시점을 분산시키세요.

이 메커니즘을 극단적으로 활용한 사례가 바로 연계 가이드에서 권장하는 초기 비밀번호 처리 방식입니다. 첫 로그인 이후에는 반드시 새 비밀번호로 바꾸도록 강제하는 방법입니다.

```bash
sudo chage -d 0 pwd-demo-lea
sudo chage -l pwd-demo-lea
```

```text
Last password change					: password must be changed
Password expires					: password must be changed
Password inactive					: password must be changed
Account expires						: never
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
Number of days of warning before password expires	: 10
```

마지막 변경일을 `0`으로 설정하면 비밀번호가 즉시 만료 상태로 전환되어, 다음 로그인 시 사용자가 새 비밀번호를 설정하도록 시스템이 요구합니다.

### 시스템 기본값: `/etc/login.defs`

`chage`는 한 번에 하나의 계정만 처리합니다. **앞으로 생성될** 계정들이 처음부터 올바른 정책을 갖도록 하려면 `/etc/login.defs`를 설정해야 합니다.

```bash
grep -E '^PASS_(MAX|MIN)_DAYS' /etc/login.defs
```

```text
PASS_MAX_DAYS	99999
PASS_MIN_DAYS	0
```

세 가지 지시어가 `chage`의 세 옵션과 각각 대응됩니다.

| `login.defs` 지시어 | 대응하는 `chage` 옵션 |
|---|---|
| `PASS_MAX_DAYS` | `-M` |
| `PASS_MIN_DAYS` | `-m` |
| `PASS_WARN_AGE` | `-W` |

`useradd`가 참조하는 시스템 파일이므로 편집하기 전에 반드시 백업하세요.

```bash
sudo cp -a /etc/login.defs /etc/login.defs.bak
```

편집을 마치면 파일에 새 기본값이 반영됩니다.

```text
PASS_MAX_DAYS	90
PASS_MIN_DAYS	2
```

바로 여기서 이 섹션의 핵심이 드러납니다. **이미 존재하는** 계정의 값은 단 하루도 바뀌지 않습니다.

```bash
sudo chage -l pwd-demo-lea | grep -iE 'minimum|maximum'
```

```text
Minimum number of days between password change		: 3
Maximum number of days between password change		: 45
```

반면 설정 변경 **이후에** 생성된 계정은 새 기본값을 그대로 상속받습니다.

```bash
sudo useradd -m pwd-demo-tom
sudo chage -l pwd-demo-tom | grep -iE 'minimum|maximum'
```

```text
Minimum number of days between password change		: 2
Maximum number of days between password change		: 90
```

더 나아가 `/etc/login.defs`를 원래 상태로 되돌리더라도 `pwd-demo-tom`은 여전히 `2`와 `90`을 유지합니다. 이 값들은 로그인할 때마다 다시 읽히는 것이 아니라, `useradd` 시점에 **`/etc/shadow`에 기록**되기 때문입니다. 매뉴얼에서도 이 점을 명확히 밝히고 있습니다.

```bash
man login.defs
```

```text
PASS_MAX_DAYS, PASS_MIN_DAYS and PASS_WARN_AGE are only used at the
time of account creation. Any changes to these settings won't affect
existing accounts.
```

> **`login.defs`에만 정책을 설정해서는 현재 시스템의 보안이 전혀 강화되지 않습니다.** 운영 서버의 계정들은 이미 모두 생성되어 있으므로, `chage` 반복문으로 기존 계정을 일괄 갱신하기 전까지는 옛 만료 기간이 그대로 유지됩니다. 이것이 바로 이 파일을 수정하며 예방하려 했던 보안 감사 지적 사항 그 자체입니다.

착각하기 쉬운 세부 사항이 하나 더 있습니다. `/etc/login.defs`에는 `PASS_MIN_LEN`이라는 지시어도 들어 있어, 이 항목이 비밀번호 최소 길이를 강제한다고 믿기 쉽습니다. 하지만 이 지시어는 해당 파일의 매뉴얼에조차 등장하지 않으며(`man login.defs | grep -c PASS_MIN_LEN`의 결과는 `0`), 실제 머신에서 테스트해 보면 답이 분명해집니다.

```bash
grep -E '^PASS_MIN_LEN' /etc/login.defs
grep -vE '^\s*#|^\s*$' /etc/security/pwquality.conf
echo 'Zk4-tR9' | pwscore                  # 7자, 사전에 없는 문자열
```

```text
PASS_MIN_LEN	8
minlen = 6
57
```

`PASS_MIN_LEN`이 8자를 요구함에도 7자 비밀번호가 통과됩니다. 실제 기준은 `pwquality`의 `minlen`이기 때문입니다. 해당 계정 세션에서 `passwd`로 직접 확인해 봐도 동일한 결과가 나옵니다.

```text
Current password: New password: Retype new password: passwd: password updated successfully
```

따라서 최소 길이를 담당하는 것은 `pwquality`이며, 다음 섹션에서 이를 자세히 살펴보겠습니다.

### 복잡성 규칙: `/etc/security/pwquality.conf`

이 파일은 사용 기간이 아니라 비밀번호의 **내용**을 다룹니다. `libpwquality` 라이브러리가 이 파일을 읽으며, 이 라이브러리는 PAM 모듈 `pam_pwquality`에 의해 호출됩니다.

```bash
grep -n pam_pwquality /etc/pam.d/system-auth /etc/pam.d/password-auth
```

```text
/etc/pam.d/system-auth:13:password    requisite                                    pam_pwquality.so
/etc/pam.d/password-auth:13:password    requisite                                    pam_pwquality.so
```

여기서 `requisite` 키워드가 중요합니다. `man pam.conf`에 따르면 이 모듈이 실패할 경우 나머지 스택을 실행하지 않고 "제어권이 애플리케이션으로 즉시 반환됩니다"(*control is directly returned to the application*). 따라서 `pwquality`가 거부한 비밀번호는 결코 `/etc/shadow`에 도달하지 못합니다.

시스템을 변경하지 않고 테스트하려면 `libpwquality` 패키지가 제공하는 `pwscore` 명령을 사용합니다. 동일한 설정을 읽어 비밀번호에 0부터 100까지의 점수를 매겨 줍니다.

```bash
echo 'azerty'      | pwscore
echo 'motdepasse'  | pwscore
echo 'Sel-Marin-9' | pwscore
```

```text
Password quality check failed:
 The password fails the dictionary check - it is based on a dictionary word
Password quality check failed:
 The password fails the dictionary check - it is based on a dictionary word
100
```

이처럼 `minlen`만이 유일한 규칙은 아닙니다. 사전에 등재된 단어에 기반한 비밀번호는 길이와 무관하게 거부됩니다. 이제 설정 파일을 백업한 뒤 최소 길이 기준을 14자로 높여 보겠습니다.

```bash
sudo cp -a /etc/security/pwquality.conf /etc/security/pwquality.conf.bak
sudo sed -i 's/^minlen = .*/minlen = 14/' /etc/security/pwquality.conf
grep -vE '^\s*#|^\s*$' /etc/security/pwquality.conf
```

```text
minlen = 14
```

방금 전까지 100점을 받았던 11자 비밀번호는 이제 거부되는 반면, 21자 비밀번호는 통과합니다.

```bash
echo 'Sel-Marin-9'           | pwscore
echo 'Mer-Rouge-Profonde-42' | pwscore
```

```text
Password quality check failed:
 The password is shorter than 14 characters
86
```

이 점수에 대해 두 가지를 기억해야 합니다. 첫째, 절대적인 보안 등급이 **아닙니다**. `Sel-Marin-9`는 기준이 6자일 때는 100점이었지만 14자 기준에서는 아예 통과하지 못합니다. 둘째, 더 낮은 점수(86)라도 훨씬 안전한 비밀번호일 수 있습니다. 판단 기준은 점수가 아니라 현재 적용 중인 규칙입니다.

실제 적용 효과는 `passwd` 명령에서 확인됩니다. 해당 사용자 세션에서는 변경이 **거부**됩니다.

```bash
passwd                                     # pwd-demo-lea 세션에서 실행
```

```text
Current password: New password: BAD PASSWORD: The password is shorter than 14 characters
passwd: Authentication token manipulation error
passwd: password unchanged
```

반면 `root`에게는 **경고만 표시**되고 비밀번호 변경은 그대로 성공합니다.

```bash
sudo passwd pwd-demo-lea
```

```text
New password: BAD PASSWORD: The password is shorter than 14 characters
Retype new password: passwd: password updated successfully
```

(출력 예시에서 `Current password:`와 `New password:` 프롬프트가 한 줄에 붙어 보이는 이유는 화면 캡처를 위해 파이프로 입력을 전달했기 때문이며, 키보드로 직접 입력할 때는 차례대로 표시됩니다.)

> **항상 비특권 계정으로 검증하세요.** 관리자가 `sudo passwd <account>`로 정책을 테스트하면 `BAD PASSWORD` 메시지만 보고 규칙이 정상 작동한다고 오해하기 쉽지만, 실제로는 취약한 비밀번호가 그대로 저장된 상태입니다. 규칙이 실질적으로 효력을 발휘하는지는 반드시 사용자가 **직접** 변경을 시도해 봐야 증명됩니다.

### `pwquality.conf.d` 디렉터리의 함정

매뉴얼에서는 분할 설정 파일을 두는 디렉터리를 안내합니다.

```bash
man pwquality.conf
```

```text
The libpwquality library also first reads all *.conf files from the
/etc/security/pwquality.conf.d directory in ASCII sorted order. The
values of the same settings are overridden in the order the files are
parsed.
```

여기서 **first**(먼저)라는 단어를 주의 깊게 읽어야 합니다. 분할 설정 파일이 주 설정 파일보다 우선하는 systemd나 `sysctl.d`의 관례와 달리, 여기서는 분할 파일이 **먼저** 읽히고 나중에 파싱되는 주 설정 파일이 그 값을 덮어씁니다. 주 설정 파일에 `minlen = 6`이 있고 분할 파일에 `minlen = 30`을 넣었을 때 어떻게 동작하는지 확인해 보겠습니다.

```bash
echo 'minlen = 30' | sudo tee /etc/security/pwquality.conf.d/99-demo.conf
echo 'Mer-Rouge-Profonde-42' | pwscore
```

```text
100
```

분할 파일이 무시되었습니다. 30자를 요구했는데도 21자 비밀번호가 통과합니다. 이제 다른 것은 전혀 건드리지 않고 주 설정 파일의 해당 줄만 주석 처리해 보겠습니다.

```bash
sudo sed -i 's/^minlen = 6$/# minlen = 6/' /etc/security/pwquality.conf
echo 'Mer-Rouge-Profonde-42' | pwscore
```

```text
Password quality check failed:
 The password is shorter than 30 characters
```

즉, 분할 파일은 실제로 읽혔지만 우선순위 경쟁에서 밀린 것입니다. 결론적으로 `pwquality.conf.d/`에 배치한 설정은 주 설정 파일에 동일한 지시어가 **없거나 주석 처리되어 있을 때만** 효력을 발휘합니다. 보안 감사에서 분할 파일에 기준에 맞는 `minlen`이 있고 `pwquality.conf`에 느슨한 `minlen`이 남아 있다면, 실제로 적용되는 쪽은 느슨한 설정이라고 판단해야 합니다.

### 확인 및 감사하기

점검과 감사는 세 가지 명령어면 충분하며, 각 명령어가 알려 주는 정보가 다릅니다.

`chage -l <account>`는 한 계정의 상세 정책을 읽기 쉽게 보여 줍니다. 일반 사용자도 별도 권한 없이 **자기 자신**의 정보는 조회할 수 있지만, 다른 계정은 조회할 수 없습니다.

```bash
chage -l pwd-demo-tom     # pwd-demo-tom 세션에서 실행
```

```text
Last password change					: Jul 22, 2026
...
```

```bash
chage -l pwd-demo-lea     # 같은 세션에서 다른 계정 조회
chage -M 30 pwd-demo-tom  # 자기 계정이더라도 모든 변경 시도
```

```text
chage: Permission denied.
chage: Permission denied.
```

`passwd -S`는 같은 정보를 한 줄로 요약해 주며, `passwd -Sa`는 모든 계정에 대해 이를 출력하므로 전체 현황을 파악하는 감사 도구로 유용합니다.

```bash
sudo passwd -Sa | grep '^pwd-demo'
```

```text
pwd-demo-lea P 2026-07-22 3 45 10 -1
pwd-demo-tom L 2026-07-22 3 45 10 -1
```

필드 순서는 계정명, 비밀번호 상태, 마지막 변경일, 최소 사용 기간, 최대 사용 기간, 경고 기간, 비활성 유예 기간입니다. 비밀번호 상태는 `P`(사용 가능한 비밀번호 있음), `L`(잠김 또는 미설정), `NP`(비밀번호 없음 — 즉시 조치 필요) 중 하나로 표시됩니다.

단, `passwd -S`는 **계정** 만료 여부를 보여 주지 않습니다. 연계 가이드에서도 강조하듯 접근이 실제로 차단되었는지 확인할 때는 반드시 `chage -l`을 기준으로 삼아야 합니다.

마지막으로, 여러 계정에 동일한 정책을 적용할 때는 간단한 반복문으로 처리합니다.

```bash
for u in pwd-demo-lea pwd-demo-tom; do
  sudo chage -M 45 -m 3 -W 10 "$u"
done
sudo passwd -Sa | grep '^pwd-demo'
```

```text
pwd-demo-lea P 2026-07-22 3 45 10 -1
pwd-demo-tom L 2026-07-22 3 45 10 -1
```

`/etc/login.defs`를 수정한 뒤 기존 계정들에 정책을 소급 적용할 때 사용하는 방식이 바로 이런 반복문입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `login.defs`를 편집했는데도 기존 계정이 `99999`로 유지됨 | 정상 동작: 이 파일은 계정 생성 시에만 사용됨. 기존 계정마다 `chage`로 개별 설정 필요 |
| `You must wait longer to change your password.` 발생 | 최소 사용 기간(`-m`)이 아직 지나지 않음. `sudo chage -m 0 <account>`로 제한 해제 |
| `chage: Permission denied.` 발생 | 다른 계정을 조회하거나 설정을 변경하려면 `sudo` 권한 필요 |
| `Password expires`가 예상한 날짜와 다름 | 만료일은 `-M`을 설정한 날이 아니라 `Last password change` 날짜를 기준으로 계산됨 |
| `minlen`을 설정했는데도 약한 비밀번호가 허용됨 | `root` 권한으로 테스트했기 때문(`root`에게는 경고만 표시됨). 대상 일반 계정으로 다시 테스트 필요 |
| `pwquality.conf.d/`에 설정한 `minlen`이 적용되지 않음 | 주 설정 파일이 분할 파일 뒤에 파싱되어 값을 덮어씀. `pwquality.conf`의 해당 지시어를 주석 처리 필요 |
| `chage -M` 적용 직후 모든 비밀번호가 한꺼번에 만료됨 | 기존 비밀번호가 새 최대 사용 기간보다 오래되었기 때문. `chage -d`로 만료 시점 분산 필요 |
| 닫힌 줄 알았던 계정이 `passwd -S`에서 `P`로 표시됨 | `passwd -S`는 계정 만료를 표시하지 않음. `chage -l`의 `Account expires` 항목 확인 필요 |

모든 실습 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행합니다.

```bash
sudo userdel -r pwd-demo-lea
sudo userdel -r pwd-demo-tom
sudo cp -a /etc/login.defs.bak /etc/login.defs
sudo cp -a /etc/security/pwquality.conf.bak /etc/security/pwquality.conf
sudo rm -f /etc/security/pwquality.conf.d/99-demo.conf
```

이 두 설정 파일의 복원은 선택 사항이 아닙니다. `minlen`이 높은 값으로 남아 있으면 이후 머신에서 `passwd` 실행이 막히고, `PASS_MAX_DAYS`를 원복하지 않으면 시연 파일이 사라진 뒤에도 새로 생성되는 모든 계정에 그 값이 계속 기록됩니다. 복원 후에는 반드시 두 번 확인하세요.

```bash
grep -E '^PASS_(MAX|MIN)_DAYS' /etc/login.defs
grep -vE '^\s*#|^\s*$' /etc/security/pwquality.conf
```
