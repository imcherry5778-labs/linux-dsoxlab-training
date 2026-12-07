# 직접 구축하는 디렉터리 트리

## 상황

프로젝트를 시작할 때 가장 먼저 갖추어야 할 것은 디렉터리 구조입니다. 소스 코드, 테스트, 문서, 설정 파일이 각자의 자리에 놓여야 합니다. 이런 구조는 마우스 클릭으로 만들지 않습니다. 키보드로 명령어 몇 줄만 입력해 단숨에 뼈대를 세운 뒤, 요구된 구조와 정확히 일치하는지 확인합니다.

이 랩에서는 목표 디렉터리 트리를 제시하고, 셸 명령어만으로 작업 디렉터리에 직접 구축해 봅니다. 검증 과정에서는 모든 경로를 하나씩 확인합니다. 파일 이름이 맞아도 위치가 틀리면 인정되지 않으며, 요구되지 않은 파일이 추가되어 있어도 안 됩니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/manage-files/

## 디렉터리 트리 구축

### 미션

셸 명령어(`mkdir`, `touch`, `cp`, `mv`)만 사용해 `challenge/work/` 안에 다음 디렉터리 구조를 구축하세요:

```
projet/
├── src/
│   ├── app.py
│   └── utils.py
├── tests/
│   └── test_app.py
├── docs/
│   └── README.txt
└── config/
    └── settings.conf
```

### 제약 조건

- `challenge/work/` 안에서만 작업하세요.
- 다섯 개 파일이 모두 지정된 정확한 경로에 존재해야 합니다.
- 네 개 디렉터리가 모두 존재해야 합니다.
- 추가 파일을 만들지 말고 요구된 파일만 생성하세요.

### 검증

```bash
dsoxlab check l1-navigate-filesystem
```
