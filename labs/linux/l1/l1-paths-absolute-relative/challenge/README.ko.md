# 헷갈리지 않고 파일 경로 지정하기

## 상황

파일을 다루는 모든 명령어는 먼저 그 파일이 어디에 있는지 알아야 합니다. 위치를 지정하는 표기법은 두 가지입니다. 하나는 루트(`/`)에서 출발해 어느 위치에서나 동일하게 통하는 방식이고, 다른 하나는 현재 위치를 기준으로 삼아 이동할 때마다 의미가 달라지는 방식입니다. 둘을 혼동하면 엉뚱한 곳에 파일을 쓰거나 대상 파일을 아예 찾지 못하게 됩니다.

이 랩에서는 같은 파일을 복사하며 두 표기법을 직접 연습한 뒤, 셸을 실행하지 않고 머릿속으로 경로를 계산해 보는 탐색 문제를 해결합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/absolute-relative-paths/

## 절대 경로와 상대 경로

### 미션

다음 세 가지 작업을 수행하세요:

1. **절대 경로**를 사용해 `source.txt`를 `backup/absolute/source.txt`로 복사하세요.
2. **상대 경로**를 사용해 `source.txt`를 `backup/relative/source.txt`로 복사하세요.
3. `puzzles.txt`에 있는 5개의 경로 문제를 해결하세요.

### 제약 조건

- 두 복사본 파일이 모두 존재해야 합니다.
- 문제의 답안은 모두 상대 경로여야 합니다(맨 앞에 `/`를 붙이지 마세요).
- `puzzles.txt`에 플레이스홀더가 남아 있으면 안 됩니다.

### 검증

```bash
dsoxlab check l1-paths-absolute-relative
```
