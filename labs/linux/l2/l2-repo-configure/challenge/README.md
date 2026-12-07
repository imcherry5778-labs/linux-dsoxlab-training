# dnf에 새 리포지토리 등록하기

## 상황

소프트웨어는 어딘가에서 가져와야 합니다. 필요한 패키지가 기본 리포지토리에 없을 때는 추가 리포지토리를 선언해 `dnf`가 패키지를 찾을 위치를 알려 주어야 합니다. 명확한 ID와 유효한 `baseurl`을 지정하고, 리포지토리를 활성화하며, 패키지 무결성을 검증할 수 있도록 **GPG 서명 검증**까지 올바르게 구성해야 합니다.

핵심은 리포지토리가 INI 형식의 설정 파일로 정의되며 리포지토리마다 하나의 `[section]`을 사용한다는 점입니다. 서명 검증은 기본 보안 원칙이므로 편의를 위해 비활성화해서는 안 됩니다. 이제 이 파일을 어디에 두어야 하는지, 그리고 `dnf`가 리포지토리를 정상적으로 인식했는지 어떻게 확인할지 직접 구성해 보세요.

연계 가이드(영문)에서 절차를 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/maintain/packages/dnf/

## 과제 내용

### 미션

`/etc/yum.repos.d/` 아래에 `labrepo` 리포지토리를 등록하세요.

### 목표 (기대 상태)

1. `/etc/yum.repos.d/labrepo.repo` 파일에 `[labrepo]` 섹션이 정의되어 있습니다.
2. 유효한 http(s) 형식의 `baseurl`이 설정되어 있습니다.
3. `enabled=1`로 설정되어 있습니다.
4. `gpgcheck=1`(`gpgkey` 포함)로 설정되어 있습니다.
5. `dnf repolist --all` 출력에 `labrepo`가 표시됩니다.

### 제약 조건

- 리포지토리당 하나의 `[section]`을 사용하는 INI 파일로 작성하고, `gpgcheck`를 제거하지 마세요. 검증은 **파일을 직접 파싱**하고 `dnf repolist` 결과를 확인합니다.

### 검증

```bash
dsoxlab check l2-repo-configure
```
