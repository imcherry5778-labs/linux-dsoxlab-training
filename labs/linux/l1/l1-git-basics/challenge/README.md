# 프로젝트에 버전 관리 적용

## 상황

빈 디렉터리에서 Git 저장소를 새로 초기화하고, 의미 있는 커밋 두 개를 기록한 뒤, 메인 브랜치를 건드리지 않고 새 기능을 개발할 브랜치를 만들어 보세요. 실제 모든 프로젝트에서 반복하게 되는 핵심 작업 흐름입니다.

테스트는 입력한 명령어 자체가 아니라 커밋, 추적 중인 파일, 브랜치 등 **저장소의 실제 상태**를 검사합니다.

Git이 사용자 정보 설정을 요구하면 다음 명령으로 한 번 설정하세요:
`git config user.name "You"` 및 `git config user.email "you@example.com"`.

연계 가이드(프랑스어)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/docs/developper/version/git/bases-git/

## 과제 내용

### 미션

`challenge/work/` 디렉터리에 `monprojet/` Git 저장소를 생성하고 기본 이력을 구성하세요.

### 목표 (기대하는 저장소 상태)

1. `monprojet/` 디렉터리가 Git 저장소여야 합니다(`git init`).
2. 최소 **2개 이상의 커밋**이 있어야 합니다.
3. `README.md`와 `app.sh` 파일이 Git에 의해 **추적(tracked)** 상태여야 합니다.
4. `feature` 브랜치가 존재해야 합니다.
5. 작업 트리가 **깨끗한 상태**여야 합니다(모든 변경 사항이 커밋됨).

### 제약 조건

- `git init`, `git add`, `git commit`, `git branch`/`git switch -c` 명령을 사용하세요. 원격 저장소는 필요하지 않습니다.
- 검증 과정에서는 입력한 명령어가 아니라 **저장소 상태**(log, ls-files, branch, status)를 직접 조회합니다.

### 검증

```bash
dsoxlab check l1-git-basics
```
