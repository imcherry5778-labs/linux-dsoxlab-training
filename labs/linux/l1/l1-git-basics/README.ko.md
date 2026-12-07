# 실습 — Git 기초

## 핵심 복습

[**Git 기초 연계 가이드**](https://www.stephane-robert.info/docs/developper/version/git/bases-git/) (프랑스어)

`git init`은 저장소를 생성하고, `git add <파일>`은 변경 사항을 스테이징하며, `git commit -m`은 스냅샷을 기록합니다. `git log`는 이력을 보여 주고, `git switch -c <이름>`(또는 `git branch <이름>`)은 브랜치를 생성합니다. `git status`는 아직 커밋되지 않은 항목이 무엇인지 알려 줍니다.

## 개념 및 실습 강의

아래 예제에서는 시연용 저장소 `carnet-demo/`를 만들고 고유한 파일과 브랜치로 실습을 진행합니다. 실제 챌린지에서는 다른 저장소, 다른 파일, 다른 브랜치를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 작업 주기를 몸에 익히는 것입니다.

여기에 수록된 모든 출력 결과는 **Git 2.52.0**과 `LANG=en_US.UTF-8` 환경의 AlmaLinux 10 머신에서 직접 실행해 얻은 것입니다. 머신마다 달라져서 여러분의 환경과 다르게 나올 수 있는 요소는 두 가지입니다. 바로 **커밋 해시**(커밋마다 매번 다른 값이 부여됨)와 **메시지 언어**입니다. Git은 시스템 로캘 설정에 따라 메시지를 해당 언어로 번역해 출력하기 때문입니다.

### Git 설치 여부와 버전 확인하기

Git은 항상 기본으로 설치되어 있지 않습니다. 막 구축한 머신에서는 아예 명령어가 존재하지 않을 수 있습니다.

```bash
git --version
```

```text
bash: git: command not found
```

RHEL 계열 배포판(AlmaLinux, Rocky, Fedora)에서는 `dnf`로 패키지를 설치합니다.

```bash
sudo dnf install git
```

Debian과 Ubuntu에서는 연계 가이드에서 안내하듯 `apt`를 사용합니다.

```bash
sudo apt update
sudo apt install git
```

설치가 끝나면 버전을 다시 확인하세요.

```bash
git --version
```

```text
git version 2.52.0
```

> **튜토리얼을 따라 하기 전에 버전 번호부터 확인하세요.** 아래에서 사용할 `git switch`와 `git restore`는 **Git 2.23**(2019년 8월)부터 도입되었습니다. 이보다 오래된 머신에서는 `git checkout`을 대신 사용해야 합니다.

### `git init`으로 저장소 생성하기

`git init <이름>`은 디렉터리가 아직 없으면 새로 생성하고 그 안에 버전 관리 체계를 초기화합니다.

```bash
git init carnet-demo
cd carnet-demo
```

```text
hint: Using 'master' as the name for the initial branch. This default branch name
hint: will change to "main" in Git 3.0. To configure the initial branch name
hint: to use in all of your new repositories, which will suppress this warning,
hint: call:
hint:
hint: 	git config --global init.defaultBranch <name>
hint:
hint: Names commonly chosen instead of 'master' are 'main', 'trunk' and
hint: 'development'. The just-created branch can be renamed via this command:
hint:
hint: 	git branch -m <name>
hint:
hint: Disable this message with "git config set advice.defaultBranchName false"
Initialized empty Git repository in /home/ansible/carnet-demo/.git/
```

이 출력에서 짚고 넘어가야 할 점은 두 가지입니다.

마지막 줄은 저장소가 정상적으로 생성되었음을 확인해 줍니다. 그 위의 `hint:` 줄들은 **오류가 아닙니다**. `init.defaultBranch` 설정이 없기 때문에 초기 브랜치 이름이 `master`로 지정되었으며, Git 3.0부터는 기본값이 `main`으로 바뀔 예정임을 알리는 안내 메시지입니다. 두 이름은 기능적으로 완전히 동일합니다. 무엇보다 중요한 점은, 새로 만든 저장소의 브랜치 이름이 여러분이 짐작하는 이름과 **다를 수 있다**는 사실입니다. 추측하지 말고 직접 확인하세요.

```bash
git branch --show-current
```

```text
master
```

생성된 디렉터리는 비어 있는 것처럼 보이지만, 숨겨진 항목이 하나 들어 있습니다.

```bash
ls -a
```

```text
.
..
.git
```

Git의 모든 핵심 데이터는 이 `.git/` 디렉터리 안에 들어 있습니다. 이를 삭제하면 전체 이력이 사라집니다.

```bash
ls -la .git/
```

```text
total 16
drwxr-xr-x. 6 ansible ansible  103 Jul 22 13:57 .
drwxr-xr-x. 3 ansible ansible   18 Jul 22 13:57 ..
-rw-r--r--. 1 ansible ansible   92 Jul 22 13:57 config
-rw-r--r--. 1 ansible ansible   73 Jul 22 13:57 description
-rw-r--r--. 1 ansible ansible   23 Jul 22 13:57 HEAD
drwxr-xr-x. 2 ansible ansible 4096 Jul 22 13:57 hooks
drwxr-xr-x. 2 ansible ansible   21 Jul 22 13:57 info
drwxr-xr-x. 4 ansible ansible   30 Jul 22 13:57 objects
drwxr-xr-x. 4 ansible ansible   31 Jul 22 13:57 refs
```

| 항목 | 역할 |
|---|---|
| `HEAD` | 현재 브랜치를 가리키는 포인터 |
| `config` | 이 저장소 전용 설정(`--local` 수준) |
| `objects/` | 커밋, 트리, 파일 내용 등 모든 Git 객체 저장 |
| `refs/` | 브랜치와 태그 포인터 저장 |
| `hooks/` | 특정 이벤트 발생 시 자동으로 실행되는 스크립트 |
| `info/` | 로컬 제외 규칙 및 기타 정보 |

`HEAD`는 단 한 줄짜리 텍스트 파일에 불과합니다.

```bash
cat .git/HEAD
```

```text
ref: refs/heads/master
```

마지막으로, 아직 커밋이 하나도 없는 저장소의 상태를 확인해 보겠습니다.

```bash
git status
```

```text
On branch master

No commits yet

nothing to commit (create/copy files and use "git add" to track)
```

이 시점에서 `git branch`를 실행하면 **아무것도 출력되지 않습니다**. 브랜치는 커밋을 가리키는 포인터인데, 아직 가리킬 커밋이 없으므로 첫 번째 커밋이 만들어질 때 비로소 브랜치가 실제로 존재하게 됩니다.

### 일상 작업 주기: 편집, 스테이징, 커밋

연계 가이드는 Git의 전체 흐름을 하나의 도식으로 요약합니다.

```text
   편집        →     스테이징      →      커밋        →      검증
 (편집기)            (git add)        (git commit)        (git log)
```

파일을 하나 만든 뒤 상태를 확인하세요.

```bash
printf 'Carnet de bord de l atelier\n' > notes.txt
git status
```

```text
On branch master

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	notes.txt

nothing added to commit but untracked files present (use "git add" to track)
```

`notes.txt`는 **추적되지 않는 상태**(untracked)입니다. Git이 파일의 존재는 인식하지만 아직 관리 대상에 포함하지 않았다는 뜻입니다. 짧은 출력 형식을 사용하면 같은 내용을 한 줄로 확인할 수 있습니다.

```bash
git status -s
```

```text
?? notes.txt
```

상태 표시는 두 열로 구성됩니다. 왼쪽 열은 인덱스(스테이징 영역), 오른쪽 열은 작업 디렉터리를 나타냅니다. `??`는 Git이 아직 알지 못하는 파일, `A`는 스테이징된 새 파일 추가, `M`은 수정을 의미합니다.

`git add`는 파일을 다음 커밋의 대기실 격인 인덱스로 올립니다.

```bash
git add notes.txt
git status -s
```

```text
A  notes.txt
```

왼쪽 열에 `A`가 표시되었습니다. 파일 내용이 스테이징되어 커밋으로 기록할 준비가 끝났다는 뜻입니다.

### 사용자 정보: 설정 없이는 커밋 거부

커밋에는 작성자의 이름과 이메일 주소가 함께 기록됩니다. 이 정보가 없으면 커밋 명령은 실패합니다.

```bash
git commit -m "Add the logbook"
```

```text
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "you@example.com"
  git config --global user.name "Your Name"

to set your account's default identity.
Omit --global to set the identity only in this repository.

fatal: empty ident name (for <ansible@atelier.lab>) not allowed
```

Git 설정에는 범위가 넓은 것부터 좁은 것까지 세 가지 수준이 있으며, 더 구체적인 설정이 우선 적용됩니다.

| 수준 | 적용 범위 | 파일 | 옵션 |
|---|---|---|---|
| system | 머신의 모든 사용자 | `/etc/gitconfig` | `--system` |
| global | 현재 사용자 계정 전체 | `~/.gitconfig` | `--global` |
| local | 현재 저장소에만 적용 | `.git/config` | `--local` |

옵션을 지정하지 않으면 `git config`는 **로컬(local)** 수준에 기록합니다. 실습용 저장소에서는 머신의 다른 설정에 영향을 주지 않으므로 이 방식이 가장 적합합니다.

```bash
git config user.name "Etudiant Demo"
git config user.email "etudiant@example.lab"
git config --list --show-origin | grep user
```

```text
file:.git/config	user.name=Etudiant Demo
file:.git/config	user.email=etudiant@example.lab
```

`--show-origin` 옵션은 각 설정값이 어느 파일에서 왔는지 함께 보여 줍니다. 설정이 예상과 다르게 동작할 때 원인을 가장 빠르게 파악할 수 있는 방법입니다.

이제 커밋이 정상적으로 실행됩니다.

```bash
git commit -m "Add the logbook"
```

```text
[master (root-commit) fc9cf0e] Add the logbook
 1 file changed, 1 insertion(+)
 create mode 100644 notes.txt
```

이 출력 줄은 다음과 같이 읽습니다. `master`는 브랜치 이름이고, `root-commit`은 부모 커밋이 없는 저장소의 최초 커밋임을 뜻하며, `fc9cf0e`는 축약된 커밋 해시, 그 뒤가 커밋 메시지입니다. 커밋 해시는 파일 내용, 작성자, 날짜에 따라 결정되므로 여러분의 머신에서는 다른 값이 표시됩니다.

```bash
git status
```

```text
On branch master
nothing to commit, working tree clean
```

### 버전 관리에서 제외할 파일 지정하기

`.gitignore` 파일에는 Git이 무시해야 할 항목 목록을 적습니다. 이 파일은 첫 커밋 이후가 아니라 **커밋하기 전에** 만들어 두는 것이 원칙입니다.

```bash
printf 'verifier les sauvegardes\nrelire le journal\n' > taches.txt
printf 'sortie temporaire\n' > sortie.log
printf '*.log\n' > .gitignore
git status -s
```

```text
?? .gitignore
?? taches.txt
```

`sortie.log`가 목록에서 사라졌습니다. `*.log` 패턴이 이 파일을 제외했기 때문입니다. 자주 사용하는 패턴은 다음과 같습니다.

| 패턴 | 일치 대상 |
|---|---|
| `*.log` | `.log`로 끝나는 모든 파일 |
| `build/` | `build` 디렉터리와 그 안의 모든 내용 |
| `/TODO` | 저장소 루트에 있는 `TODO` 파일만 해당 |
| `!important.log` | 예외 지정: `*.log` 규칙에도 불구하고 이 파일은 추적 |

> **민감한 비밀 정보는 절대 커밋하지 마세요.** 비밀번호, API 키, 토큰, 인증서 등은 한 번 이력에 들어가면 나중에 삭제하더라도 저장소에 접근할 수 있는 모든 사람에게 그대로 노출됩니다. `.gitignore`는 이를 막는 첫 번째 방어선입니다.

커밋하기 전에 실제로 기록될 내용을 미리 점검하세요.

```bash
git add taches.txt .gitignore
git diff --staged
```

```text
diff --git a/.gitignore b/.gitignore
new file mode 100644
index 0000000..397b4a7
--- /dev/null
+++ b/.gitignore
@@ -0,0 +1 @@
+*.log
diff --git a/taches.txt b/taches.txt
new file mode 100644
index 0000000..d556b71
--- /dev/null
+++ b/taches.txt
@@ -0,0 +1,2 @@
+verifier les sauvegardes
+relire le journal
```

| 명령어 | 비교 대상 | 표시 내용 |
|---|---|---|
| `git diff` | 작업 디렉터리와 인덱스 | 아직 스테이징되지 않은 변경 사항 |
| `git diff --staged` | 인덱스와 마지막 커밋 | 다음 커밋에 포함될 변경 사항 |
| `git diff HEAD` | 작업 디렉터리와 마지막 커밋 | 마지막 커밋 이후 바뀐 모든 변경 사항 |

```bash
git commit -m "Add the task list and the gitignore"
```

```text
[master bc410a8] Add the task list and the gitignore
 2 files changed, 3 insertions(+)
 create mode 100644 .gitignore
 create mode 100644 taches.txt
```

### 이력 살펴보기

```bash
git log
```

```text
commit bc410a8e63207e4a2fbd49a2806c9f7e6cc5203b
Author: Etudiant Demo <etudiant@example.lab>
Date:   Wed Jul 22 13:58:17 2026 +0000

    Add the task list and the gitignore

commit fc9cf0e0c61b9d8f91ac5905df9ad0e8e1e75aeb
Author: Etudiant Demo <etudiant@example.lab>
Date:   Wed Jul 22 13:58:11 2026 +0000

    Add the logbook
```

가장 최근 커밋부터 오래된 커밋 순으로 출력됩니다. 이력이 길면 출력이 페이저(pager)로 넘어가며, `q` 키를 눌러 빠져나올 수 있습니다.

평소 가장 자주 쓰는 형식은 커밋 하나를 한 줄로 요약해 보는 방식입니다.

```bash
git log --oneline
```

```text
bc410a8 Add the task list and the gitignore
fc9cf0e Add the logbook
```

> **튜토리얼에 보이는 `(HEAD -> master)` 표시는 왜 안 나올까요?** Git은 출력이 터미널로 직접 향할 때만 브랜치·태그 장식(decoration)을 붙입니다. 파이프나 리다이렉션으로 전달될 때는 이 장식이 사라집니다. 항상 표시하려면 `--decorate` 옵션을 추가하세요. `git log --oneline --decorate`를 실행하면 `bc410a8 (HEAD -> master) Add the task list and the gitignore`처럼 표시됩니다.

각 커밋이 어떤 파일을 변경했는지 확인하려면 다음과 같이 실행합니다.

```bash
git log --stat --oneline
```

```text
bc410a8 Add the task list and the gitignore
 .gitignore | 1 +
 taches.txt | 2 ++
 2 files changed, 3 insertions(+)
fc9cf0e Add the logbook
 notes.txt | 1 +
 1 file changed, 1 insertion(+)
```

`git show`는 특정 커밋의 상세 내용을 보여 주며, `--stat` 옵션을 붙이면 변경된 파일 요약만 출력합니다.

```bash
git show --stat HEAD
```

```text
commit bc410a8e63207e4a2fbd49a2806c9f7e6cc5203b
Author: Etudiant Demo <etudiant@example.lab>
Date:   Wed Jul 22 13:58:17 2026 +0000

    Add the task list and the gitignore

 .gitignore | 1 +
 taches.txt | 2 ++
 2 files changed, 3 insertions(+)
```

연계 가이드에서 소개하는 다른 유용한 필터로는 `git log --author="이름"`, `git log --since="2 weeks ago"`, `git log -- 경로/파일`, `git log --grep="단어"`, 그리고 특정 코드 조각을 추가하거나 삭제한 커밋을 찾아 주는 `git log -S "텍스트"`가 있습니다.

마지막으로, 실제로 **추적(tracked)** 중인 파일 목록을 확인하는 명령입니다. 디스크에 존재하는 모든 파일 목록과는 다릅니다.

```bash
git ls-files
```

```text
.gitignore
notes.txt
taches.txt
```

### 브랜치 생성하기

브랜치는 커밋을 가리키는 이동 가능한 포인터입니다. 파일을 통째로 복사하는 것이 아닙니다.

```bash
git branch brouillon
ls -l .git/refs/heads/
```

```text
total 8
-rw-r--r--. 1 ansible ansible 41 Jul 22 13:58 brouillon
-rw-r--r--. 1 ansible ansible 41 Jul 22 13:58 master
```

각 파일 크기는 정확히 41바이트입니다. 40자짜리 커밋 해시와 줄바꿈 문자 하나가 전부입니다. 브랜치의 실체는 이것이 다입니다.

`git branch <이름>`은 포인터만 생성하고 그 브랜치로 전환하지는 **않습니다**. 별표(`*`)가 현재 활성화된 브랜치를 표시합니다.

```bash
git branch
```

```text
  brouillon
* master
```

해당 브랜치로 전환하려면 다음 명령을 사용합니다.

```bash
git switch brouillon
```

```text
Switched to branch 'brouillon'
```

```bash
git branch --show-current
cat .git/HEAD
```

```text
brouillon
ref: refs/heads/brouillon
```

`HEAD`도 함께 따라 이동했습니다. `HEAD`는 항상 현재 작업 중인 위치를 가리킵니다.

브랜치 생성과 전환 두 단계는 `-c`(create) 옵션을 사용해 한 번에 처리할 수 있습니다.

```bash
git switch -c essai
```

```text
Switched to a new branch 'essai'
```

> **`switch`와 `checkout` 중 무엇을 써야 할까요?** `git switch -c <이름>`과 `git checkout -b <이름>`은 같은 동작을 수행합니다. `git checkout`은 오래전부터 쓰이던 명령이지만 파일 복원 기능까지 겸하고 있어 혼동하기 쉽습니다. Git 2.23부터 도입된 `git switch`는 오직 브랜치 전환만 담당합니다.

한 브랜치에서 커밋한 내용은 다른 브랜치를 움직이지 않습니다. `brouillon` 브랜치에서 만든 커밋은 오직 `brouillon` 포인터만 앞으로 전진시킵니다.

```bash
git log --oneline --graph --all --decorate
```

```text
* f9b38b3 (HEAD -> brouillon) Note an idea to dig into
* bc410a8 (master) Add the task list and the gitignore
* fc9cf0e Add the logbook
```

`--all`은 모든 브랜치를 표시하고, `--graph`는 분기 구조를 그래프로 그려 줍니다. 다시 `master`로 돌아오면 `brouillon`에서 수정했던 파일이 이전 내용으로 돌아와 있습니다. 작업을 격리해 진행하는 것, 이것이 바로 브랜치를 사용하는 핵심 이유입니다.

이미 병합된 브랜치는 즉시 삭제되지만, 다른 곳에 없는 고유한 작업이 남아 있는 브랜치는 삭제가 거부됩니다.

```bash
git switch master
git branch -d essai
```

```text
Switched to branch 'master'
Deleted branch essai (was bc410a8).
```

```bash
git branch -d brouillon
```

```text
error: the branch 'brouillon' is not fully merged
hint: If you are sure you want to delete it, run 'git branch -D brouillon'
```

이 거부는 실수를 막아 주는 안전장치입니다. `-D` 옵션으로 강제 삭제하면 다른 브랜치에 존재하지 않는 커밋을 잃게 됩니다.

### 작업 트리가 깨끗한지 확인하기

"깨끗한(clean)" 상태는 명확한 기준이 있습니다. 수정된 파일이 없고, 커밋을 기다리며 스테이징된 변경 사항도 없으며, `.gitignore`로 무시되지 않은 미추적 파일도 전혀 없는 상태입니다. 스크립트가 읽기 쉬운 형식은 `git status --porcelain`이며, 모든 변경이 기록되어 있으면 출력이 **비어 있습니다**.

수정된 파일 하나와 새로 만든 파일 하나가 대기 중인 상태에서는 다음과 같이 출력됩니다.

```bash
git status --porcelain
```

```text
 M taches.txt
?? memo.txt
```

첫 번째 줄이 공백으로 시작하는 점에 주목하세요. 왼쪽 열(인덱스)은 비어 있고 작업 디렉터리만 변경되었다는 뜻입니다. 두 파일을 모두 처리하고 나면 같은 명령을 실행해도 빈 줄 하나 없이 아무것도 출력되지 않습니다. 바로 이 출력이 완전히 비어 있는 상태가 깨끗한 작업 트리를 의미합니다.

참고로 `git commit -am "..."`은 **이미 추적 중인** 파일만 자동으로 스테이징합니다. 새로 만든 파일은 여전히 `??` 상태로 남아 작업 트리가 깨끗해지지 않습니다. 새 파일은 반드시 `git add`를 거쳐야 합니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `fatal: not a git repository (or any of the parent directories): .git` | 현재 위치가 저장소 내부가 아님: 저장소로 `cd` 이동하거나, 아직 없으면 `git init` 실행 |
| `bash: git: command not found` | Git 패키지 미설치(`sudo dnf install git` 또는 `sudo apt install git` 실행) |
| `fatal: empty ident name ... not allowed` | 사용자 정보 미설정: 저장소 안에서 `git config user.name`과 `git config user.email` 설정 |
| `fatal: your current branch 'master' does not have any commits yet` | 저장소에 아직 커밋이 없음: `git add` 후 `git commit` 실행 |
| `git add`가 특정 파일을 무시함 | `.gitignore` 패턴과 일치함: 규칙을 확인하거나 `git add -f`로 강제 추가 |
| 파일을 수정했는데도 `git diff`에 아무것도 나오지 않음 | 변경 사항이 이미 스테이징됨: `git diff --staged`로 확인 |
| `error: the branch 'x' is not fully merged` | 다른 브랜치에 없는 커밋이 남아 있음: 내용을 확인한 뒤 의도한 경우에만 `-D`로 강제 삭제 |
| `git init` 실행 시 `Reinitialized existing Git repository` 출력 | 해당 디렉터리가 이미 Git 저장소임: 다시 실행해도 해는 없지만 불필요한 작업 |
| `git branch`가 아무것도 출력하지 않음 | 아직 커밋이 하나도 없는 저장소임: 첫 커밋 전에는 브랜치가 실제로 생성되지 않음 |
