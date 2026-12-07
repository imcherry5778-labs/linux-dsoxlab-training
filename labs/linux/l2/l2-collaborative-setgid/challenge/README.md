# 실제로 협업이 이루어지는 공유 디렉터리

## 상황

`devteam` 그룹(alice, bob)에는 구성원 누구나 파일을 올리고 **그룹 전체**가 함께 수정할 수 있는 공용 디렉터리 `/srv/partage`가 필요합니다. 현재는 `root:root` 소유로 되어 있어 누가 파일을 만들든 *작성자 개인의* 그룹이 그대로 유지되므로 협업이 깨집니다. 이 문제를 해결하는 방법이 바로 디렉터리에 **set-GID 비트**를 설정하는 것입니다.

핵심은 **디렉터리**에 set-GID 비트를 설정하면 내부에 새로 생성되는 모든 파일이 작성자의 기본 그룹 대신 디렉터리의 그룹을 상속받는다는 점입니다. 이것이 공유 디렉터리를 진정한 협업 공간으로 만드는 핵심 요소입니다.

연계 가이드(영문)에서 절차를 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/secure/permissions-ownership/

## 과제 내용

### 미션

`/srv/partage`에 set-GID 비트를 설정하여 `devteam` 그룹의 협업 디렉터리로 구성하세요.

### 목표 (기대 상태)

1. `/srv/partage`는 그룹 소유권이 `devteam`인 디렉터리입니다.
2. 권한 모드가 `2775`(set-GID + `rwxrwxr-x`)로 설정되어 있습니다.
3. `devteam` 구성원이 내부에 새로 생성한 파일이 `devteam` 그룹을 상속받습니다.

### 제약 조건

- `devteam` 그룹과 구성원 `alice`/`bob` 계정은 이미 생성되어 있습니다.
- 검증은 디렉터리의 권한 모드와 그룹을 확인한 뒤, `alice` 계정으로 테스트 파일을 생성하여 그룹이 올바르게 상속되는지 확인합니다.

### 검증

```bash
dsoxlab check l2-collaborative-setgid
```
