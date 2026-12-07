# 프로젝트별 환경 설정 파일

## 상황

실제 프로젝트에서는 `source` 명령 한 번으로 작업 환경을 모두 구성할 수 있도록 환경 설정 파일을 함께 제공합니다. 필요한 변수 몇 개를 정의하고, 한 변수를 다른 변수에 재사용하며, 프로젝트 내부의 `bin/` 디렉터리를 `PATH`의 맨 앞에 배치해 프로젝트 전용 도구가 우선 실행되도록 만드는 식입니다. 이 파일을 직접 작성해 보세요.

테스트가 검증하는 규격은 다음과 같습니다. 작업 디렉터리의 `env.sh`를 `source env.sh`로 불러왔을 때 환경이 다음 상태여야 합니다.

1. `PROJET`이 내보내기(export)되어 있고 값은 `dsoxlab`입니다.
2. `EDITOR`가 내보내기(export)되어 있고 값은 `vim`입니다.
3. `GREETING`은 `PROJET`을 재사용해 `Bienvenue sur dsoxlab` 값을 가집니다.
4. `PATH`는 `$PWD/bin`으로 시작해 프로젝트의 `bin/` 디렉터리가 가장 먼저 탐색됩니다.

핵심은 두 가지입니다. 변수는 내보내기(`export`)를 해야 자식 프로세스에서도 사용할 수 있고, 같은 이름의 바이너리가 여러 개 있을 때는 `PATH`의 순서에 따라 실행될 대상이 결정됩니다. 테스트에서는 서브셸에서 파일을 `source`한 뒤 자식 프로세스를 실행해 변수가 실제로 내보내기되었는지 확인합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/shell-efficiency/environment-variables/

## 과제 내용

### 미션

`challenge/work/` 디렉터리에 `env.sh` 파일을 작성하세요. `source`로 불러왔을 때 프로젝트 환경을 구성해야 합니다.

### 규격 (`source env.sh` 실행 후)

1. `PROJET` 내보내기(export) = `dsoxlab`.
2. `EDITOR` 내보내기(export) = `vim`.
3. `GREETING` = `Bienvenue sur dsoxlab` (`$PROJET`을 재사용해 구성).
4. `PATH`가 `$PWD/bin`으로 시작함.

### 제약 조건

- 변수를 내보내려면 `export`를 사용하고, `PATH`의 맨 앞에 `$PWD/bin`을 추가하세요.
- 검증 과정에서는 서브셸에서 파일을 **직접 `source`하고** 자식 프로세스를 실행해 실제 내보내기 여부를 확인합니다. 실제 `~/.bashrc` 파일은 건드리지 마세요.

### 검증

```bash
dsoxlab check l1-env-profiles
```
