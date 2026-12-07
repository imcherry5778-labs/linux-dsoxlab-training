# 실습 — 환경 변수와 source 환경 파일

## 핵심 복습

[**환경 변수 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/shell-efficiency/environment-variables/) (영문)

`NAME=value`는 셸 변수를 정의하고, `export NAME`은 자식 프로세스가 이를 상속받을 수 있도록 외부로 내보냅니다. `source file`은 파일을 별도로 실행하는 것과 달리 *현재* 셸에서 읽어 실행하므로 파일 안의 `export` 설정이 그대로 유지됩니다. 또한 `PATH`의 맨 앞에 로컬 디렉터리를 추가하면 시스템 도구보다 로컬 도구가 먼저 선택됩니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 디렉터리인 `~/demo-env`에서 `parametres.sh` 파일과 `APPLI`, `PAGER`, `BANNIERE` 변수를 사용해 실습합니다. 실제 챌린지에서는 다른 파일 이름, 다른 변수, 다른 값을 요구합니다. 목표는 명령어 한 줄을 그대로 베끼는 것이 아니라 동작 원리와 절차를 익히는 것입니다.

여기에 수록된 모든 출력 결과는 AlmaLinux 10 환경에 `ansible` 사용자로 접속해 기록한 것입니다. 사용자의 개인 경로는 이와 다를 수 있습니다.

### 변수 읽기 및 환경 목록 조회

`$` 기호는 셸에게 변수 이름을 그 값으로 치환하라고 지시합니다. `$`를 붙이지 않으면 단순한 문자열 그대로 출력됩니다.

```bash
echo $HOME
echo $USER
echo HOME
```

```text
/home/ansible
ansible
HOME
```

`env`는 전체 환경 변수 목록을 출력합니다. 출력이 길기 때문에 원하는 항목만 필터링해 확인합니다.

```bash
env | grep "^PATH="
```

```text
PATH=/home/ansible/.local/bin:/home/ansible/bin:/usr/local/bin:/usr/bin:/usr/local/sbin:/usr/sbin
```

### 셸 변수와 환경 변수의 차이

둘을 가르는 핵심은 `export`이며, 이를 가장 확실하게 판별하는 기준은 자식 프로세스입니다. 먼저 실습 환경을 준비해 보겠습니다.

```bash
mkdir -p ~/demo-env/outils
cd ~/demo-env
```

`export`를 하지 않으면 변수는 현재 셸 바깥으로 전달되지 않습니다.

```bash
APPLI="facturation"
echo "  shell courant : [$APPLI]"
bash -c 'echo "  enfant        : [$APPLI]"'
```

```text
  shell courant : [facturation]
  enfant        : []
```

`export`를 사용하면 자식 프로세스에서도 해당 변수를 볼 수 있습니다.

```bash
export APPLI="facturation"
bash -c 'echo "  enfant        : [$APPLI]"'
```

```text
  enfant        : [facturation]
```

상속은 한 단계에만 그치지 않습니다. 각 자식 프로세스가 자신의 환경을 다시 다음 단계로 물려주므로 손자 프로세스에서도 변수를 그대로 볼 수 있습니다.

```bash
bash -c 'bash -c '\''echo "  petit-fils voit APPLI = [$APPLI]"'\'''
```

```text
  petit-fils voit APPLI = [facturation]
```

`env` 명령어의 출력에서도 같은 차이를 확인할 수 있습니다. `env`는 **내보내기된 변수만** 출력합니다.

```bash
LOCALE_SEULE="valeur"
env | grep -E "^(APPLI|LOCALE_SEULE)="
```

```text
APPLI=facturation
```

물론 `LOCALE_SEULE`은 현재 셸 안에 분명히 존재하므로 `echo $LOCALE_SEULE`을 실행하면 값이 표시됩니다. 다만 프로세스 환경에는 포함되어 있지 않을 뿐입니다.

> **등호(`=`) 앞뒤에 공백을 넣지 마세요.** `APPLI = "facturation"`은 변수 대입이 아닙니다. 셸은 이를 `APPLI`라는 명령어 뒤에 인자 두 개가 붙은 것으로 해석하며, 머신은 `bash: line 3: APPLI: command not found` 오류를 반환합니다.

`unset`은 반대로 동작해 변수를 제거합니다.

```bash
export ESSAI="bonjour"; echo "  avant : [$ESSAI]"
unset ESSAI;            echo "  apres : [$ESSAI]"
```

```text
  avant : [bonjour]
  apres : []
```

### 다른 변수 안에서 변수 재사용하기

**큰따옴표**를 사용하면 기존 변수를 활용해 새로운 변수를 구성할 수 있습니다. 반면 작은따옴표는 모든 변수 치환을 막습니다.

```bash
export ESSAI_DOUBLE="Session $APPLI ouverte"
export ESSAI_SIMPLE='Session $APPLI ouverte'
echo "  doubles : [$ESSAI_DOUBLE]"
echo "  simples : [$ESSAI_SIMPLE]"
```

```text
  doubles : [Session facturation ouverte]
  simples : [Session $APPLI ouverte]
```

치환은 변수를 읽는 시점이 아니라 **값을 대입하는 시점**에 일어납니다. 따라서 나중에 `APPLI` 값을 바꾸더라도 `ESSAI_DOUBLE`의 값은 바뀌지 않습니다.

### PATH: 실행될 명령어를 결정하는 순서

`PATH`는 `:` 문자로 구분된 디렉터리 목록입니다. 셸은 이 목록을 **순서대로** 탐색하다가 요청한 명령어를 처음 발견하는 즉시 멈추고 그 파일을 실행합니다. 로컬 도구를 하나 만들어 보겠습니다.

```bash
cat > ~/demo-env/outils/inventaire <<'EOF'
#!/bin/bash
echo "inventaire : 42 machines"
EOF
chmod +x ~/demo-env/outils/inventaire
inventaire; echo "  code retour : $?"
```

해당 디렉터리가 아직 `PATH`에 들어 있지 않으므로 명령어를 찾지 못합니다.

```text
bash: line 3: inventaire: command not found
  code retour : 127
```

종료 코드 `127`은 "명령어를 찾을 수 없음(command not found)"을 나타내는 고유 신호입니다. 이 숫자를 기억해 두면 `PATH` 문제와 프로그램 자체의 실행 실패를 쉽게 구분할 수 있습니다.

이제 해당 디렉터리를 `PATH` 맨 앞에 추가해 보겠습니다.

```bash
export PATH="$HOME/demo-env/outils:$PATH"
inventaire
which inventaire
```

```text
inventaire : 42 machines
/home/ansible/demo-env/outils/inventaire
```

경로를 앞에 붙이는 것과 뒤에 붙이는 것은 전혀 같지 않습니다. 시스템 명령어와 이름이 같은 로컬 도구가 있을 때는 `PATH` 안에서의 위치가 어느 쪽이 실행될지를 결정합니다.

```bash
cat > ~/demo-env/outils/sort <<'EOF'
#!/bin/bash
echo "ceci est le sort local, pas celui du systeme"
EOF
chmod +x ~/demo-env/outils/sort
PATH="$PATH:$HOME/demo-env/outils" bash -c 'which sort'
PATH="$HOME/demo-env/outils:$PATH" bash -c 'which sort'
```

```text
/usr/bin/sort
/home/ansible/demo-env/outils/sort
```

> **새 값에 항상 `$PATH`를 포함하세요.** `:$PATH` 없이 `export PATH="/some/path"`처럼 덮어쓰면 모든 시스템 디렉터리가 사라져, 그 터미널에서는 외부 명령어를 하나도 찾을 수 없게 됩니다.

### 파일을 source로 불러오기와 직접 실행하기

이번 실습의 핵심입니다. 설정 파일을 하나 작성해 보겠습니다.

```bash
cat > ~/demo-env/parametres.sh <<'EOF'
export APPLI="facturation"
export PAGER="less"
export BANNIERE="Session $APPLI ouverte"
export PATH="$HOME/demo-env/outils:$PATH"
EOF
chmod +x ~/demo-env/parametres.sh
```

이 파일을 직접 **실행**하면 아무것도 남지 않습니다.

```bash
./parametres.sh
echo "  APPLI apres execution : [$APPLI]"
echo "  BANNIERE             : [$BANNIERE]"
```

```text
  APPLI apres execution : []
  BANNIERE             : []
```

반면 파일을 **source로 불러오면** 설정이 모두 그대로 남습니다.

```bash
source ./parametres.sh
echo "  APPLI apres source    : [$APPLI]"
echo "  BANNIERE             : [$BANNIERE]"
echo "  1re entree de PATH    : ${PATH%%:*}"
```

```text
  APPLI apres source    : [facturation]
  BANNIERE             : [Session facturation ouverte]
  1re entree de PATH    : /home/ansible/demo-env/outils
```

그 이유는 프로세스 번호(PID) 하나로 설명됩니다. 직접 실행한 스크립트는 **자식 셸**에서 실행되었다가 종료되면서 자신의 변수도 함께 사라지지만, `source`로 불러온 스크립트는 **현재** 셸이 직접 읽고 실행합니다. 현재 셸의 PID를 담고 있는 `$$`로 이를 증명할 수 있습니다.

```bash
cat > ~/demo-env/qui-suis-je.sh <<'EOF'
#!/bin/bash
echo "  le script tourne dans le PID $$"
EOF
chmod +x ~/demo-env/qui-suis-je.sh
echo "  le shell courant est le PID $$"
./qui-suis-je.sh
source ./qui-suis-je.sh
```

```text
  le shell courant est le PID 11735
  le script tourne dans le PID 11751
  le script tourne dans le PID 11735
```

직접 실행하면 스크립트가 별도의 PID를 갖지만, `source`로 불러오면 호출한 셸과 같은 PID를 갖습니다. 새 프로세스가 생성되지 않았기 때문입니다. `source`의 축약 표기는 점(`.`)이며, `. ./parametres.sh`는 `source ./parametres.sh`와 완전히 동일하게 동작합니다.

문제 진단에 유용한 마지막 특징도 있습니다. `chmod +x`는 직접 실행할 때만 필요합니다. `source`로 불러오기 위한 파일에는 실행 권한이 없어도 됩니다.

```bash
printf 'export TEST_SOURCE=ok\n' > /tmp/sans-droit.sh
chmod 0644 /tmp/sans-droit.sh
source /tmp/sans-droit.sh; echo "  apres source : [$TEST_SOURCE]"
/tmp/sans-droit.sh; echo "  execution : code $?"
```

```text
  apres source : [ok]
bash: line 16: /tmp/sans-droit.sh: Permission denied
  execution : code 126
```

두 종료 코드를 짝지어 기억하세요. `126`은 "파일은 찾았지만 실행 권한이 없음", `127`은 "파일 자체를 찾지 못함"을 뜻합니다. 둘을 혼동하면 단순히 `chmod`가 빠진 문제인데도 엉뚱하게 `PATH`를 뒤지게 됩니다.

### Bash가 어떤 파일을 언제 읽는가

연계 가이드의 *셸 사용자 지정(Customising your shell)* 문서에는 세 줄짜리 표가 정리되어 있습니다. 로그인 시 `~/.bash_profile`, 대화형 터미널마다 `~/.bashrc`, 그리고 첫 번째 파일의 대체로 `~/.profile`이 읽힌다는 내용입니다. 큰 틀에서는 맞지만, 실무에서 가장 많은 시간을 빼앗는 상황들은 이 표만으로 설명되지 않습니다. 실제로는 서로 독립된 두 가지 질문이 동작을 결정합니다.

- 이 셸이 **로그인 셸**(접속을 통해 열린 셸)인가요?
- 이 셸이 **대화형**(사람이 키보드로 직접 입력하는 셸)인가요?

추측하지 말고 셸 자체에 직접 물어보세요. 첫 번째 질문에는 `shopt -q login_shell`이, 두 번째 질문에는 `$-` 안에 `i`가 들어 있는지가 답을 알려 줍니다.

```bash
echo "\$- = [$-]   login_shell = $(shopt -q login_shell && echo on || echo off)"
```

실제 머신에서 다섯 가지 상황을 측정한 결과는 다음과 같습니다.

| 상황 | `$-` | 로그인 | 대화형 |
|---|---|---|---|
| `ssh host` 세션 접속 후 키보드 입력 | `himBHs` | on | 예 |
| `ssh host 'command'` | `hBc` | off | 아니요 |
| `bash -lc 'command'` | `hBc` | on | 아니요 |
| `bash -c 'command'` | `hBc` | off | 아니요 |
| `bash -ic 'command'` | `hiBHc` | off | 예 |

첫 번째 경우를 뒷받침하는 세부 특징이 하나 더 있습니다. `ssh`로 연 세션에서 `echo $0`을 실행하면 맨 앞에 하이픈이 붙은 `-bash`가 출력됩니다. 이 하이픈은 `-l` 옵션이 아니라 연결을 여는 프로그램이 붙여 주는 것입니다. 실제로 `bash -lc 'echo $0'`은 로그인 셸임에도 하이픈 없이 `bash`만 출력합니다. 따라서 앞의 하이픈은 실제 접속을 통해 열린 세션임을 드러내는 표시이고, `shopt -q login_shell`은 Bash 자체의 기준으로 로그인 셸 여부에 답합니다. 두 결과가 다를 때는 위 표에서 관찰한 동작을 정확히 설명하는 쪽이 `shopt`입니다.

실제로 **어떤 파일**이 읽히는지 거짓 없이 확인하는 방법은 각 파일 맨 위에 `echo` 한 줄을 넣어 두고 관찰하는 것입니다. 이 AlmaLinux 10 머신에서 다섯 가지 상황을 확인한 결과는 다음과 같습니다.

| 상황 | 읽히는 파일(순서대로) |
|---|---|
| 대화형 `ssh host` 세션 | `/etc/profile`(및 `/etc/profile.d/*.sh`), `~/.bash_profile`, `~/.bashrc` |
| `ssh host 'command'` | `~/.bashrc` **단독** |
| `bash -lc 'command'` | `/etc/profile`(및 `/etc/profile.d/*.sh`), `~/.bash_profile`, `~/.bashrc` |
| `bash -c 'command'` | 없음 |
| `bash -ic 'command'` | `~/.bashrc`, 이어서 `/etc/bashrc`를 거쳐 `/etc/profile.d/*.sh` |

이 표에서 꼭 기억해야 할 사실이 세 가지 있으며, 어느 하나도 직관적이지 않습니다.

**대화형 세션이기 때문에 `~/.bashrc`가 읽히는 것은 아닙니다.** 두 번째 행을 보세요. `ssh host 'command'`는 로그인 셸도 아니고 대화형 셸도 아니지만, 그럼에도 `~/.bashrc` 하나만은 읽힙니다. 모든 원격 명령어 실행이 이 경우에 해당하므로 자동화 작업에서도 그대로 적용됩니다.

**로그인 셸은 `~/.bashrc`를 직접 읽지 않습니다.** `~/.bash_profile`이 명시적으로 `~/.bashrc`를 `source`하기 때문에 읽히는 것입니다. 이 머신에 배포판이 기본으로 제공하는 `~/.bash_profile` 파일은 다음과 같이 시작합니다.

```bash
# .bash_profile

# Get the aliases and functions
if [ -f ~/.bashrc ]; then
    . ~/.bashrc
fi
```

이 네 줄을 지우면 로그인 세션에서 `~/.bashrc`는 아무 경고 메시지도 없이 더 이상 적용되지 않습니다. 다음 절에서 살펴볼 `HOME` 경로 변경 기법을 쓰면 명령어 두 줄로 이를 직접 확인할 수 있습니다. `if` 블록이 있을 때는 로그인 시 두 파일 모두 출력되지만, 이를 빼면 `~/.bash_profile`만 출력됩니다.

**생각보다 훨씬 많은 경우에 `/etc/profile.d/*.sh`가 읽히지만, 조용히 실행됩니다.** `/etc/profile.d/` 안에 `echo`를 넣어 두어도 `bash -lc`에서는 화면에 나타나지 않지만, 스크립트 자체는 실제로 실행됩니다. 그 이유는 `/etc/profile`에 들어 있습니다.

```bash
for i in /etc/profile.d/*.sh /etc/profile.d/sh.local ; do
    if [ -r "$i" ]; then
        if [ "${-#*i}" != "$-" ]; then
            . "$i"
        else
            . "$i" >/dev/null
        fi
```

`"${-#*i}" != "$-"` 조건식은 `$-`에 `i`가 포함되어 있는지, 즉 셸이 대화형인지 검사합니다. 대화형이 아니라면 스크립트의 출력은 모두 버려집니다. 따라서 실행 여부를 판별할 때는 `echo` 대신 리다이렉션의 영향을 받지 않는 변수를 사용하세요.

```bash
echo 'TRACE_PROFILED=1' | sudo tee /etc/profile.d/00-trace.sh
bash -lc 'echo "TRACE_PROFILED=[$TRACE_PROFILED]"' </dev/null
bash -c  'echo "TRACE_PROFILED=[$TRACE_PROFILED]"' </dev/null
```

```text
TRACE_PROFILED=[1]
TRACE_PROFILED=[]
```

표의 다섯 번째 행도 의외의 결과입니다. `bash -ic`는 로그인 셸이 아닌데도 `/etc/profile.d/`를 읽습니다. 이는 `~/.bashrc`가 불러오는 `/etc/bashrc`가 다음과 같이 그 이유를 설명하는 주석과 함께 직접 처리하기 때문입니다.

```bash
  if ! shopt -q login_shell ; then # We're not a login shell
    ...
    for i in /etc/profile.d/*.sh; do
```

다시 말해 이 계열의 배포판에서는 로그인 셸이든 대화형 셸이든 어느 경로를 타더라도 결국 `/etc/profile.d/`가 읽히게 됩니다.

### 세 파일 중 가장 먼저 찾은 하나만 읽습니다

로그인 셸이 시작될 때 Bash는 `~/.bash_profile`, `~/.bash_login`, `~/.profile` 순서로 파일을 찾고 **가장 먼저 찾은 파일에서** 탐색을 멈춥니다. 그 뒤에 오는 파일은 아예 읽지 않습니다. `HOME`을 임시 디렉터리로 돌려놓으면 안전하게 이를 검증할 수 있습니다.

```bash
mkdir -p /tmp/bacasable
for f in .bash_profile .bash_login .profile; do
  printf 'echo "  lu : ~/%s"\n' "$f" > /tmp/bacasable/$f
done
HOME=/tmp/bacasable bash -lc true </dev/null
rm /tmp/bacasable/.bash_profile
HOME=/tmp/bacasable bash -lc true </dev/null
rm /tmp/bacasable/.bash_login
HOME=/tmp/bacasable bash -lc true </dev/null
```

```text
  lu : ~/.bash_profile
  lu : ~/.bash_login
  lu : ~/.profile
```

이처럼 `HOME` 경로를 임시로 돌리는 기법은 프로필 파일을 실험할 때 가장 안전한 방법입니다. 실제 본인 계정의 설정 파일은 전혀 건드리지 않기 때문입니다.

이 원리는 실무에서 아주 흔히 겪는 고전적인 문제도 설명해 줍니다. 실제로 어떤 파일이 쓰이는지는 고정된 법칙이 아니라 배포판이 사용자의 `$HOME`에 어떤 파일을 기본으로 배치했는지에 따라 달라집니다. 시연 머신에는 `~/.bash_profile`이 있고 `~/.profile`이 없으므로 첫 번째 파일이 사용되지만, 다른 환경에서는 정반대일 수도 있습니다. 짐작하지 말고 직접 확인하세요.

```bash
ls -la ~/.bash_profile ~/.bash_login ~/.profile
```

Bash가 도달하지 않는 파일에 설정을 적어 넣더라도 아무 오류도 발생하지 않습니다. 그저 아무 일도 일어나지 않을 뿐이어서 원인을 진단하는 데 훨씬 오랜 시간이 걸립니다.

### 영구적인 `export`를 배치할 위치

어느 파일에 넣을지는 취향의 문제가 아니라 어떤 환경에서 그 변수를 볼 수 있는지를 결정합니다. 두 파일에 각각 `export` 한 줄씩 추가해 보겠습니다.

```bash
echo 'export DEMO_DEPUIS_BASHRC=oui'  >> ~/.bashrc
echo 'export DEMO_DEPUIS_PROFILE=oui' >> ~/.bash_profile
```

로그인도 대화형 입력도 없는 원격 명령어에서 확인하면 다음과 같습니다.

```text
  DEMO_DEPUIS_BASHRC  = [oui]
  DEMO_DEPUIS_PROFILE = []
```

키보드로 직접 접속한 대화형 세션에서 확인하면 다음과 같습니다.

```text
  DEMO_DEPUIS_BASHRC  = [oui]
  DEMO_DEPUIS_PROFILE = [oui]
```

따라서 `~/.bash_profile`에만 넣어 둔 변수는 실제로 로그인했을 때는 보이지만 **원격으로 실행한 명령어에서는 보이지 않습니다**. 키보드로 실행하면 잘 되던 스크립트가 `cron` 작업이나 자동화 도구에서 실패하는 가장 흔한 원인이 바로 이것입니다. 이 머신에서 두 경우 모두에 적용되는 위치는 `~/.bashrc`뿐입니다.

### 접속이 막히지 않도록 안전하게 작업하기

프로필 파일은 접속할 때마다 다시 읽히기 때문에 파일이 망가지면 큰 대가를 치르게 됩니다. 이때 발생하는 문제는 성격이 매우 다른 두 가지 유형으로 나뉩니다.

**구문 오류**는 요란하게 오류를 출력하지만 치명적이지는 않습니다. 셸은 오류가 난 줄을 알린 뒤 파일의 나머지 부분만 건너뛰고 정상적으로 진행합니다.

```bash
printf 'echo "ligne 1"\nexport X="guillemet non ferme\necho "ligne 3"\n' > /tmp/bacasable/.bash_profile
HOME=/tmp/bacasable bash -lc "echo CORPS-DE-LA-COMMANDE" </dev/null
echo "  code retour : $?"
```

```text
ligne 1
/tmp/bacasable/.bash_profile: line 3: unexpected EOF while looking for matching `"'
CORPS-DE-LA-COMMANDE
  code retour : 0
```

`ligne 1`은 출력되지만 `ligne 3`은 출력되지 않습니다. 오류 이후의 설정은 모두 무시됩니다. 하지만 요청한 본래 명령어는 정상적으로 실행됩니다.

반면 잘못 들어간 `exit`는 아무 소리도 내지 않으면서 모든 작업을 차단합니다. 실행하려던 명령어 본문은 아예 실행되지 않으며, 종료 코드마저 `0`으로 남습니다.

```bash
printf 'echo "debut du fichier"\nexit\necho "apres exit"\n' > /tmp/bacasable/.bash_profile
HOME=/tmp/bacasable bash -lc "echo CORPS-DE-LA-COMMANDE" </dev/null
echo "  code retour : $?"
```

```text
debut du fichier
  code retour : 0
```

`CORPS-DE-LA-COMMANDE`는 어디에도 나타나지 않습니다. 실제 `~/.bashrc`에 이런 `exit`가 들어가면 머신은 모든 원격 명령어에 응답하지 않게 됩니다. `ssh`가 접속되더라도 아무것도 실행하지 않은 채 겉보기에는 성공한 것처럼 제어권을 돌려줍니다. 심지어 `scp`와 `sftp`도 실패하며, 이때 진짜 원인을 가리키는 메시지가 출력됩니다.

```text
Received message too long 1296126545
Ensure the remote shell produces no output for non-interactive sessions.
```

이 메시지는 두 가지 사실을 알려 줍니다. 프로필 파일은 비대화형 세션에서 절대 아무것도 출력해서는 안 되며, `~/.bashrc`에 단순한 환영 문구 `echo`를 넣는 것만으로도 파일 전송이 깨지는 이유가 바로 여기에 있습니다.

다음 네 가지 습관만 지켜도 안전하게 작업할 수 있습니다.

```bash
cp -a ~/.bashrc ~/.bashrc.bak          # 1. 수정하기 전에 백업
bash -n ~/.bashrc                      # 2. 실행하지 않고 구문만 검사
HOME=/tmp/bacasable bash -lc true      # 3. 임시 HOME에서 먼저 시험
bash -l                                # 4. 서브셸에서 실제로 로그인 셸 시험
```

`bash -n`은 파일을 단 한 줄도 실행하지 않고 읽어서 구문 오류만 보고합니다. 손상된 파일에 실행하면 다음과 같이 출력됩니다.

```text
/home/ansible/.bashrc: line 28: unexpected EOF while looking for matching `"'
```

네 번째 습관이 가장 중요합니다. `bash -l`은 **이미 열려 있는 세션 안에서** 로그인 셸을 새로 엽니다. 결과가 심각하게 잘못되었더라도 `exit`를 입력하면 정상적인 원래 세션으로 돌아와 백업을 복원할 수 있습니다. 새 세션이 정상적으로 열리는지 확인하기 전에는 절대 마지막 연결을 닫지 마세요.

그래도 최악의 상황이 벌어졌다면 비상구는 머신에 준비해 둔 **두 번째 계정**입니다. 그 계정의 프로필 파일은 멀쩡하므로, 해당 계정이 `wheel` 그룹에 속해 있다면 원래 계정의 프로필 파일을 복구할 수 있습니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `bash: command: command not found`, 종료 코드 `127` | 해당 명령어가 위치한 디렉터리가 `PATH`에 없음 |
| 자식 프로그램이 변수를 보지 못함 | `export` 누락: `NAME=value`는 현재 셸의 지역 변수로만 남음 |
| `NAME = value` 입력 시 `command not found` 발생 | `=` 앞뒤에 공백이 들어감 |
| 파일을 실행한 뒤 변수가 사라짐 | `source`로 불러오지 않고 직접 실행함 |
| 키보드 세션에서는 변수가 보이는데 원격 명령어에서는 없음 | 원격 명령어가 읽지 않는 `~/.bash_profile`에 `export`를 배치함 |
| `~/.profile`을 수정했는데 아무 변화가 없음 | `~/.bash_profile`이 존재해 우선 적용되므로 뒤의 파일들은 읽히지 않음 |
| `/etc/profile.d/`에 넣은 `echo`가 표시되지 않음 | 비대화형 셸에서는 `/etc/profile`이 출력을 버리므로 `echo` 대신 변수로 확인 필요 |
| 의도한 바이너리가 아니라 다른 바이너리가 실행됨 | 원하는 디렉터리가 `PATH`의 맨 앞이 아니라 맨 뒤에 추가됨 |
| 터미널에서 어떤 명령어도 동작하지 않음 | 뒤에 `:$PATH`를 붙이지 않고 `$PATH`를 덮어씀 |
| `ssh`가 접속되지만 아무것도 하지 않고 `0`을 반환함 | 프로필 파일 어딘가에 잘못된 `exit`가 들어 있음 |
| `scp`/`sftp`: `Received message too long` | 비대화형 세션에서 프로필 파일이 출력을 발생시킴 |

모든 실습 내용을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
rm -rf ~/demo-env /tmp/bacasable
sudo rm -f /etc/profile.d/00-trace.sh
cp -a ~/.bashrc.bak ~/.bashrc          # ~/.bashrc를 수정한 경우 복원
exec bash -l                           # 깨끗한 셸 다시 불러오기
```
