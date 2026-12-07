# 원시 레코드 파일에서 정확한 데이터 뽑아내기

## 상황

`;`로 구분된 8개의 레코드(`date;region;product;amount` 형식, 즉 날짜·지역·제품·금액)가 담긴 `ventes.csv` 파일이 주어졌습니다. 오직 셸의 텍스트 처리 도구만 사용해 네 가지 정확한 결과물을 만드세요. 중복 없는 지역 목록, 지역별 판매 건수, 전체 금액 합계, 그리고 쉼표로 구분된 버전입니다.

핵심은 파이프라인의 각 도구가 딱 한 가지 작업만 전담한다는 점입니다. 각 질문에 알맞은 도구를 선택하고 올바른 순서로 연결하는 것이 이 과제의 핵심입니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/filter-text/

## 과제 내용

### 미션

`challenge/work/` 디렉터리의 `ventes.csv` 파일(`date;region;product;amount` 형식)에서 `cut`, `sort`, `uniq`, `awk`, `sed`를 사용해 네 개의 결과 파일을 생성하세요.

### 목표 (생성할 파일)

1. `regions.txt` — 정렬된 **고유** 지역 목록.
2. `nb-par-region.txt` — **지역별 판매 건수**.
3. `total.txt` — 금액 열의 **합계**.
4. `en-csv.txt` — `;` 문자를 `,` 문자로 치환한 파일.

### 제약 조건

- 텍스트 처리 도구만 사용하세요. 편집기나 스프레드시트는 사용하지 마세요.
- 검증 과정에서는 파일의 **실제 내용**을 읽고 `ventes.csv`에서 각 기대 결과를 직접 다시 계산해 비교합니다.

### 검증

```bash
dsoxlab check l1-text-processing
```
