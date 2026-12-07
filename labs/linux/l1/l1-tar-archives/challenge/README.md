# tar로 파일 묶고 압축하기

## 상황

`rapport.txt`, `config.yaml`, `notes.txt` 세 개의 파일이 주어졌습니다. 이 파일들을 아카이브로 묶고, 내용을 조회한 뒤, 전체를 풀지 않고 원하는 파일 하나만 꺼내야 합니다. 백업과 파일 전송에서 매일같이 쓰이는 기본 작업입니다.

핵심은 `tar` 자체가 여러 파일을 하나로 묶는 역할만 담당하고, 압축은 사용자가 요청한 옵션에 따라 gzip이나 bzip2 같은 외부 압축 프로그램에 위임한다는 점입니다. 생성, 목록 조회, 압축 해제, 대상 디렉터리 지정, 단일 항목 선택 추출 모두 같은 도구의 서로 다른 활용법입니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/archive-compress/

## 과제 내용

### 미션

`challenge/work/` 디렉터리의 `rapport.txt`, `config.yaml`, `notes.txt` 파일로부터 `tar` 명령을 사용해 네 개의 결과물을 생성하세요.

### 목표 (생성할 파일)

1. `docs.tar.gz` — 세 파일을 담은 **gzip** 아카이브.
2. `liste.txt` — `tar`가 출력한 아카이브 **목록**(간단한 형식 또는 상세 형식 모두 가능).
3. `extrait/rapport.txt` — `extrait/` 디렉터리로 `rapport.txt` **파일 하나만** 선택 추출.
4. `docs.tar.bz2` — 세 파일을 담은 **bzip2** 아카이브.

### 제약 조건

- `tar`(및 추출 디렉터리 생성을 위한 `mkdir`)만 사용하고 그래픽 아카이브 도구는 쓰지 마세요.
- 검증 과정에서는 **아카이브를 실제로 열어** 포함된 항목과 압축 형식을 확인합니다. 명령어를 맞게 입력했더라도 올바른 파일이 생성되지 않으면 실패합니다.

### 검증

```bash
dsoxlab check l1-tar-archives
```
