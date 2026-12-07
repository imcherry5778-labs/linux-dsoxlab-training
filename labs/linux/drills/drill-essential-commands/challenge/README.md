# 고민 없이 손에 익어야 하는 필수 명령어

## 상황

시험에서 기본 셸 명령어는 문제 그 자체가 아니라 실제 문제를 푸는 데 쓰는 **도구**입니다.
명령어 구문에서 망설이는 순간, 부족한 시험 시간을 그대로 허비하게 됩니다.

이 드릴은 강의가 아니라 **시간 제한 실전 훈련**입니다. 5개 과제, 20분, 힌트는 제공되지
않습니다. 여기서 다루는 명령어는 RHEL과 Debian에서 완전히 동일하므로 RHCSA와 LFCS 모두에
똑같이 쓰입니다. 원하는 배포판을 선택해 실습할 수 있습니다.

`dsoxlab challenge drill-essential-commands` 명령으로 과제 내용을 확인하세요.

## 드릴 — 필수 명령어

**형식**: 5개 과제, 100점, 20분. **힌트 없음.**

**어느 배포판에서나** 실습할 수 있습니다(RHEL과 Debian에서 명령어가 동일합니다).

```bash
dsoxlab check drill-essential-commands                  # AlmaLinux (기본값)
dsoxlab check drill-essential-commands --target ubuntu  # Ubuntu
```

---

### 과제 1 — 크기 기준 아카이브 생성 (25 pts)

`/srv/drill/data/` 아래에서 크기가 **1 MiB 초과인** 파일만 모두 담아 **`/root/big.tar.gz`**
파일(gzip tar)을 생성하세요. 기준은 파일 이름이 아니라 **크기**입니다.

### 과제 2 — 가장 활동이 많은 사용자 찾기 (20 pts)

`/srv/drill/access.csv`는 `date,level,user,message` 형식입니다. 가장 많은 줄에 기록된
사용자의 **이름만** **`/root/top-user.txt`** 파일에 기록하세요.

### 과제 3 — 링크 생성 (15 pts)

`/srv/drill/access.csv`에 대해 `/root/access.hard`에 **하드 링크**를, `/root/access.soft`에
**심볼릭 링크**를 생성하세요.

### 과제 4 — 기밀 보고서 권한 설정 (20 pts)

`/srv/drill/report.txt`는 현재 `root:root` 소유에 `0644` 권한으로 되어 있어 누구나 읽을 수
있습니다. **`drilluser:drillers`** 소유와 **`0640`** 권한으로 변경하세요.

### 과제 5 — 출력 스트림 분리 (20 pts)

`/usr/local/bin/noisy.sh`는 stdout과 stderr **모두**에 출력합니다. 표준 출력은
**`/root/out.log`** 파일에, 표준 오류는 **`/root/err.log`** 파일에 각각 해당 스트림만
저장되도록 실행하세요.

---

## 검증

```bash
dsoxlab check drill-essential-commands
```
