# Linux DevSecOps 실습: RHCSA 및 LFCS

**언어:** [English](./README.md) · [Français](./README.fr.md) · [한국어](./README.ko.md)

[![CI](https://github.com/stephrobert/linux-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/linux-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/linux-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/linux-dsoxlab-training)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/linux-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/linux-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](./LICENSE)

[`dsoxlab`](https://github.com/stephrobert/dsoxlab) CLI로 구동하는 실전 **Linux 보안 및 DevSecOps** 실습 카탈로그입니다. [www.stephane-robert.info](https://www.stephane-robert.info/en/docs/linux/)의 Linux 강좌(영문)와 연계되어 있으며, 체계적인 보안 강화(하드닝) 관점으로 **RHCSA (EX200 v10)** 및 **LFCS** 자격증을 대비할 수 있도록 구성되어 있습니다.

> **한국어 번역 안내**: 이 저장소는 Stéphane Robert의 원본 [`stephrobert/linux-dsoxlab-training`](https://github.com/stephrobert/linux-dsoxlab-training)을 [CC BY 4.0](./LICENSE) 라이선스에 따라 한국어로 번역·개작한 에디션입니다. 원저작자의 공식 보증을 의미하지 않습니다.

## 구성 요소

`linux-dsoxlab-training`은 애플리케이션이 아니라 **실습 콘텐츠 저장소**입니다. 다음 요소를 제공합니다.

- 명확한 지침이 포함된 **가이드형 실습(lab)**
- 단계별 풀이 없이 자립 해결 능력을 검증하는 **챌린지(challenge)** 및 **드릴(drill)**
- 한 블록 전체를 아우르는 **캡스톤(capstone)** 및 **모의시험**
- 입력한 명령어가 아니라 **실제 시스템 상태**를 입증하는 **자동 검증**
- 점수 차감형 힌트 기반 **채점 시스템**

`dsoxlab` CLI가 단일 진입점 역할을 하며, 실습 시작·안내 출력·검증·채점·리포트를 모두 처리합니다. CLI는 **별도 저장소**에서 개발되며 **독립 도구**로 설치합니다.

## 사전 요구 사항

- Python 3.11+ 및 [`uv`](https://docs.astral.sh/uv/)
- `git`
- L2 이상 VM 실습(systemd, 방화벽, SELinux, 스토리지): **KVM/libvirt**, **Incus**, 또는 지원 클라우드(Outscale) 중 하나의 프로바이더. 셸 실습(L1)은 일반 터미널만으로 바로 진행할 수 있습니다.

## 설치 및 한국어 사용 방법

`dsoxlab`은 [PyPI](https://pypi.org/project/dsoxlab/)에 배포되어 있습니다. 독립 도구로 설치한 뒤 저장소를 클론하세요.

```bash
# 1. dsoxlab CLI 설치 (저장소 외부 전역 도구)
uv tool install dsoxlab        # 또는: pipx install dsoxlab

# 2. 이 한국어 패치 저장소 클론
git clone https://github.com/imcherry5778-labs/linux-dsoxlab-training.git
cd linux-dsoxlab-training

# 3. 환경 점검
dsoxlab doctor
```

### 한국어 모드 선택 (2가지 브랜치 지원)

| 브랜치 | 특징 | 시작 명령어 |
|---|---|---|
| `ko-standalone` *(권장)* | 순정 `dsoxlab` 그대로 **목록·미션·힌트·채점 오류 메시지·강의까지 100% 한국어** 즉시 동작 | `git checkout ko-standalone` |
| `main` (사이드카 원본) | 영문/프랑스어/한국어(`*.ko.*`) 공존, 업스트림 동기화 기준 브랜치 (`dsoxlab hint`는 순정 엔진 제약으로 영문 표시) | `dsoxlab use --lang ko` |

### 5분 만에 첫 번째 실습 시작하기

**`l1` 섹션부터 시작하세요.** 20개 실습 모두 일반 터미널에서 실행되므로 가상 머신이나 프로바이더 프로비저닝 없이 지금 바로 진행할 수 있습니다.

```bash
dsoxlab use l1 --lang ko             # 시작 섹션 및 한국어 설정
dsoxlab next                         # → l1-first-terminal
```

이후 모든 실습은 동일한 4단계 사이클로 진행합니다.

```bash
dsoxlab course l1-first-terminal      # 1. 핵심 복습 및 개념 강의 확인
dsoxlab challenge l1-first-terminal   # 2. 과제 미션 및 목표 확인
dsoxlab run l1-first-terminal         # 3. 실습 작업 공간(challenge/work/) 또는 VM 준비
dsoxlab check l1-first-terminal       # 4. 실제 시스템 상태 검증 및 채점
```

`run`은 자주 건너뛰는 단계이지만 매우 중요합니다. 실습 파일을 생성하고, VM 실습의 경우 시나리오에 맞는 초기 상태를 머신에 구성합니다. `run` 없이 `check`를 실행하면 아무것도 수행되지 않았다고 실패합니다.

막힐 때는 `dsoxlab hint <id>` 명령으로 점수를 일부 차감하고 단계별 힌트를 확인할 수 있습니다.

### 가상 머신(VM) 실습으로 넘어가기

`l2` 이후 섹션은 systemd, 방화벽, SELinux, 스토리지 등 실제 시스템을 구성합니다. 활성 프로바이더를 지정하고 인프라를 프로비저닝하세요.

```bash
dsoxlab use --provider kvm     # 이 저장소의 기본 프로바이더로 저장
dsoxlab provision              # 가상 머신 생성 (수 분 소요)
dsoxlab infra status           # SSH 응답 확인
```

머신에 연결할 수 없게 되었다면 [연결할 수 없는 머신 복구하기](#연결할-수-없는-머신-복구하기) 절차를 따르세요.

`dsoxlab doctor`로 Python, pytest, 런타임, 탐지된 실습 목록을 한 번에 점검할 수 있습니다.

### 최신 상태 유지하기

새 실습은 이 저장소에 추가되고, CLI 엔진은 별도로 업데이트됩니다. 각각 독립적으로 갱신하세요.

```bash
git pull                       # 새 실습 및 한국어 번역 업데이트 받기
uv tool upgrade dsoxlab        # CLI 엔진 업그레이드 (또는: pipx upgrade dsoxlab)
```

진행 중인 답안은 각 실습의 `challenge/work/`에 저장되며 `.gitignore`로 제외되어 있으므로 `git pull`을 실행해도 작업 내용이 덮어씌워지지 않습니다.

## 동작 방식

### 엔진 공식 문서

이 카탈로그는 `dsoxlab` 엔진으로 실행되며, 엔진 계약과 명령어 명세는 엔진 저장소에 문서화되어 있습니다(dsoxlab issue #201):

- 계약 명세(`meta.yml`, `lab.yaml`, `lab.<lang>.yaml`, 런타임 필드): [contract](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.md) (영문)
- 명령어 및 실습 라이프사이클(`run`부터 `check`까지): [commands](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.md) 및 [playing a lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.md) (영문)
- 실습 작성 및 `validate-structure` 검증 기준: [catalog author guide](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.md) (영문)

### 런타임

이 카탈로그는 엔진의 두 가지 런타임(`shell`, `vm`)을 사용합니다.

| 런타임 | 섹션 | 실습 환경 |
|---|---|---|
| `shell` | `l1` | 로컬 머신의 일반 터미널. 파일·텍스트·권한 중심의 빠른 단일 호스트 실습으로, 실제 시스템 상태를 검증합니다. |
| `vm` | `l2` 이후 전체 | 완전한 가상 머신. systemd, 방화벽, SELinux, 스토리지처럼 **재부팅 후 유지**(영속성)를 입증해야 하는 실습에 사용하며, `meta.yml`에 선언된 프로바이더(`kvm`, `incus`, `outscale`) 중 하나를 선택합니다. |

VM 실습은 `dsoxlab provision`(Terraform)으로 한 번 생성하고, 마친 뒤 `dsoxlab destroy`로 정리합니다. 프로바이더는 `dsoxlab use --provider <name>`으로 교체할 수 있으며 IP는 프로바이더가 동적으로 할당합니다.

### 검증 모델

검증은 **학습자의 입력 이력이 아니라 시스템의 실제 상태를 입증합니다**. 각 실습의 `challenge/tests/` 아래에는 `pytest` / `pytest-testinfra` 테스트가 포함되어 서비스 실행 **및** 활성화 여부, `/etc/fstab` UUID 마운트 등록 여부, SELinux 컨텍스트 영구 정책 반영 여부 등을 직접 확인합니다.

- CI 및 강사 검증 모드에서는 루트 `conftest.py` 픽스처가 테스트 전 공식 `solution/`을 자동 재현해 솔루션 자체의 정확성을 입증합니다.
- 학습자 실행 경로인 `dsoxlab check`에서는 `LAB_NO_REPLAY=1`로 자동 재현이 비활성화되어 학습자의 실제 작업 결과를 채점합니다.
- **재부팅 후 유지**(영속성)는 RHCSA·LFCS 합격의 핵심 기준이므로 VM 실습에서 명시적으로 검증합니다.

### 채점, 힌트 및 진행 기록

`check`는 점수(통과 테스트 비율에서 사용한 힌트 비용 차감)를 기록합니다. 힌트는 **비용 가중 방식**이며 요청 시에만 점수가 차감됩니다. 점수 이력은 저장소 루트의 로컬 SQLite DB(`.dsoxlab.db`, gitignored)에 저장되며 `dsoxlab scores`와 `dsoxlab progress`로 조회합니다. 현재 활성 세션(컨텍스트, 프로바이더, 언어)은 `.dsoxlab-context.json`에 저장됩니다.

### 연결할 수 없는 머신 복구하기

SSH, 네트워크, 루트 마운트를 의도적으로 손상시키는 장애 복구 실습에서는 VM 연결이 끊길 수 있습니다. 콘솔로도 복구가 어려울 때는 전체 VM을 다시 생성하는 것이 가장 확실합니다.

```bash
dsoxlab destroy --yes     # 약 6초 소요
dsoxlab provision         # 약 4분 소요, 3개 호스트 모두 초기화 복구
```

IP는 기존과 동일하게(`10.10.30.11`~`.13`) 재할당되며 `ssh_config`와 인벤토리도 자동 재생성됩니다. 진행 기록은 VM이 아니라 로컬 `.dsoxlab.db`에 보관되므로 영향을 받지 않습니다.

`dsoxlab destroy --host <fqdn>` 명령은 의존 리소스까지 함께 삭제하므로 단일 호스트 복구 용도로 사용하지 마세요.

## 전체 실습 카탈로그

모든 실습은 `labs/linux/` 아래에 있으며 순서는 `meta.yml`이 결정합니다. 아래 표는 실제 `lab.yaml`과 `lab.ko.yaml`에서 자동 생성됩니다(`python3 scripts/gen_catalog.py`).

<!-- LABS:START -->
### 기초 (l1)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `l1-first-terminal` | 터미널 첫걸음 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/terminal-prompt/) |
| `l1-discover-linux-map` | Linux 구조 파악: 커널, 배포판, 핵심 디렉터리 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/linux-basics/) |
| `l1-choose-distro` | 기준 Linux 배포판 선택 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/server-distributions/) |
| `l1-prepare-vm` | Linux 머신 정보 파악 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/install-vm/) |
| `l1-read-a-command` | 명령어 구조 읽기와 해독 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/command-anatomy/) |
| `l1-get-help` | 명령줄에서 도움말 찾기 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/getting-help/) |
| `l1-linux-filesystem` | Linux 파일 시스템 계층 구조(FHS) | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/filesystem-hierarchy/) |
| `l1-navigate-filesystem` | 파일 시스템 탐색 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/manage-files/) |
| `l1-paths-absolute-relative` | 절대 경로와 상대 경로 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/absolute-relative-paths/) |
| `l1-redirections-pipes` | 리다이렉션과 파이프로 명령어 연결 | l1 | RHCSA | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/redirections-pipes/) |
| `l1-grep-regex` | grep과 정규표현식으로 로그 필터링 | l1 | RHCSA · LFCS | shell | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/exploiter/regex-base/) |
| `l1-text-processing` | cut, sort, uniq, sed, awk로 텍스트 변환·집계 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/filter-text/) |
| `l1-find-files` | find로 이름·크기·권한별 파일 검색 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/find-files/) |
| `l1-tar-archives` | tar, gzip, bzip2로 아카이브 생성·압축·선택 추출 | l1 | RHCSA | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/archive-compress/) |
| `l1-permissions-ugo` | chmod로 파일 권한 설정(8진수·기호) | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/users-permissions-processes/change-permissions/) |
| `l1-links-hard-sym` | 하드 링크와 심볼릭 링크 생성 및 구분 | l1 | RHCSA | shell | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/fondamentaux/se-reperer-fichiers/liens-fichiers/) |
| `l1-bash-script` | 첫 Bash 스크립트 작성: 변수, 반복문, 조건문 | l1 | RHCSA · LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/shell-efficiency/first-script/) |
| `l1-git-basics` | Git 저장소 초기화: 커밋, 이력과 브랜치 | l1 | LFCS | shell | [guide (FR)](https://www.stephane-robert.info/docs/developper/version/git/bases-git/) |
| `l1-env-profiles` | 환경 변수: export, PATH와 source 환경 파일 | l1 | LFCS | shell | [guide](https://www.stephane-robert.info/en/docs/linux/fundamentals/shell-efficiency/environment-variables/) |
| `l1-ssl-certificates` | openssl로 TLS 인증서 검사 | l1 | LFCS | shell | [guide (FR)](https://www.stephane-robert.info/docs/reseaux/fondamentaux/tls-diagnostic/) |

### 운영 및 유지보수 (l2)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `l2-swap-management` | 스왑 공간 추가 및 관리 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/swap/) |
| `l2-fstab-persist-uuid` | /etc/fstab에 UUID로 파일 시스템 영구 마운트 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/mount-persistence/) |
| `l2-partition-gpt` | parted로 디스크에 GPT 파티션 생성 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/partitions/) |
| `l2-filesystem-create-xfs` | XFS 파일 시스템 생성, 레이블 지정 및 마운트 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/xfs/) |
| `l2-disk-space-troubleshoot` | 가득 찬 파일 시스템 진단 및 공간 확보 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/disk-space/) |
| `l2-storage-performance` | noatime 옵션으로 마운트 성능 최적화 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/disk-performance/) |
| `l2-lvm-extend-persist` | 논리 볼륨 확장 및 재부팅 후 마운트 유지 확인 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/lvm/) |
| `l2-nfs-mount-persist` | 원격 서버의 NFS 공유 영구 마운트 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/nfs/) |
| `l2-autofs-ondemand` | autofs로 온디맨드 파일 시스템 마운트 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/autofs/) |
| `l2-raid-mdadm` | mdadm으로 소프트웨어 RAID 1 구성 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/raid-mdadm/) |
| `l2-luks-encryption` | LUKS로 디스크 암호화 | l2 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/luks-encryption/) |
| `l2-user-lifecycle` | 지정된 UID·셸·그룹으로 로컬 계정 생성 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/users-groups/) |
| `l2-password-policy` | 비밀번호 만료 기간 및 복잡성 정책 적용 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/users-groups/) |
| `l2-sudo-delegation` | sudoers 드롭인으로 제한된 sudo 권한 위임 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/sudo/) |
| `l2-acl-posix` | POSIX ACL로 세밀한 접근 권한 부여 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/acl/) |
| `l2-collaborative-setgid` | set-GID 비트로 협업 디렉터리 구성 | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/permissions-ownership/) |
| `l2-package-management` | dnf로 패키지 설치, 제거 및 조회 | l2 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/maintain/packages/dnf/) |
| `l2-repo-configure` | .repo 파일로 dnf 리포지토리 구성 | l2 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/maintain/packages/dnf/) |

### 서비스 및 트러블슈팅 (l3)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `l3-boot-target` | 기본 systemd 부팅 타깃 설정 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/reboot-shutdown/) |
| `l3-grub-kernel-args` | 영구적인 부팅 커널 매개변수 추가 | l3 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/grub/) |
| `l3-service-create-unit` | systemd 서비스 유닛 생성 및 활성화 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/systemd/services/) |
| `l3-service-diagnose` | 크래시 루프에 빠진 systemd 서비스 진단 및 복구 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/troubleshoot/service-wont-start/) |
| `l3-journald-persist` | 재부팅 후 유지되는 systemd 저널 설정 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/systemd/journald/) |
| `l3-scheduling-cron` | cron으로 반복 예약 작업 등록 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/cron/) |
| `l3-scheduling-at` | at으로 일회성 예약 작업 등록 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/at/) |
| `l3-scheduling-timers` | systemd 타이머로 반복 작업 예약 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/scheduling/timers/) |
| `l3-app-constraints` | limits.d로 사용자별 열린 파일 수 제한 설정 | l3 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/processes/resource-limits/) |
| `l3-sysctl-persist` | sysctl.d로 커널 매개변수 영구 보안 강화 | l3 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/sysctl/) |
| `l3-process-signals-priority` | Nice로 서비스 스케줄링 우선순위 낮추기 | l3 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/processes/) |
| `l3-tuned-profile` | tuned 성능 프로파일 적용 및 영구화 | l3 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/tuned/) |
| `l3-fs-readonly-recover` | fstab 오류로 인한 읽기 전용 마운트 복구 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/troubleshoot/read-only-filesystem/) |
| `l3-ssh-access-recovery` | 손상된 sshd 설정 복구 및 접속 차단 방지 | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/troubleshoot/lost-ssh-access/) |

### 네트워크, 보안 및 컨테이너 (l4)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `l4-ntp-sync` | chrony 시간 동기화 및 시간대 영구 설정 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/chrony/) |
| `l4-network-static-persist` | NetworkManager 영구 정적 IPv4 구성 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/networkmanager/) |
| `l4-network-troubleshoot` | 중단된 네트워크 연결 진단 및 복구 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/diagnostics/) |
| `l4-firewall-persist` | firewalld 서비스 영구 허용 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/firewalld/) |
| `l4-ssh-key-auth-harden` | 서비스 사용자 SSH 키 인증 보안 강화 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/ssh/ssh-keys/) |
| `l4-podman-basic` | Podman 백그라운드 컨테이너 실행 | l4 | RHCSA | vm | [guide (FR)](https://www.stephane-robert.info/docs/conteneurs/moteurs-conteneurs/podman/) |
| `l4-podman-systemd-persist` | Quadlet으로 컨테이너 systemd 서비스 영구 실행 | l4 | RHCSA | vm | [guide (FR)](https://www.stephane-robert.info/docs/conteneurs/moteurs-conteneurs/podman/quadlet/) |
| `l4-podman-images` | 컨테이너 이미지 관리: pull, tag, save 및 검사 | l4 | RHCSA | vm | [guide (FR)](https://www.stephane-robert.info/docs/conteneurs/images-conteneurs/) |
| `l4-selinux-boolean-port` | SELinux 서비스 허용: 영구 불리언과 포트 레이블 지정 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) |
| `l4-selinux-context-fix` | 파일 SELinux 컨텍스트 영구 수정 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) |
| `l4-selinux-diagnose-avc` | SELinux 거부(AVC) 진단 및 컨텍스트 복구 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) |
| `l4-nat-portforward` | nftables로 영구 NAT 포트 포워딩 구성 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/nat-port-forwarding/) |
| `l4-ldap-integration` | SSSD로 Linux LDAP 디렉터리 인증 연동 | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/ldap-sssd/) |
| `l4-reverse-proxy-lb` | HAProxy로 웹 백엔드 부하 분산 구성 | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/haproxy/) |
| `l4-bridge-bonding` | nmcli로 active-backup 본드와 브리지 구성 | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/bond-bridge/) |

### eBPF: 추적 및 보안 강화 (심화)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `ebpf-tracer-bcc` | eBPF 추적 도구로 숨은 프로세스 규명 | l4 | - | vm | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/ebpf/tracer/bpftrace/) |
| `ebpf-durcir-sysctl` | sysctl로 eBPF 보안 강화: 비특권 접근 차단과 영구 적용 | l4 | - | vm | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/ebpf/durcissement/durcir-ebpf/) |
| `ebpf-inventaire-bpftool` | bpftool로 eBPF 프로그램 점검 및 미인가 서비스 중지 | l4 | - | vm | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/ebpf/durcissement/surface-attaque-bpf/) |

### Debian 및 Ubuntu 변형 (lfcs)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `lfcs-package-apt` | apt와 dpkg로 Debian 패키지 관리 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/maintain/packages/apt/) |
| `lfcs-firewall-ufw` | ufw 방화벽으로 서비스 포트 개방 | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/ufw/) |
| `lfcs-apparmor` | AppArmor 프로필 관리: complain 모드 전환 | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/apparmor/) |
| `lfcs-netplan-static` | netplan으로 정적 IP와 라우팅 구성 | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/netplan/) |
| `lfcs-storage-quotas` | XFS 사용자 쿼터 활성화 및 용량 제한 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/quotas/) |
| `lfcs-mount-cifs` | SMB/CIFS 공유 영구·안전 마운트 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/smb/) |

### 드릴: 실전 시험 조건

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `drill-essential-commands` | 드릴 — 필수 명령어 실전 (시험 조건) | l1 | RHCSA · LFCS | vm | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/validation/) |
| `drill-users-groups` | 드릴 — 사용자·그룹·권한 위임 실전 (시험 조건) | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/users-groups/) |
| `drill-systemd` | 드릴 — systemd·타이머·스케줄링 실전 (시험 조건) | l3 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/operate/systemd/) |
| `drill-storage` | 드릴 — 파티션·LVM·스왑 실전 (시험 조건) | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/storage/lvm/) |
| `drill-packages` | 드릴 — 패키지 관리 실전 (시험 조건) | l2 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/maintain/packages/) |
| `drill-firewall` | 드릴 — 방화벽 실전 (시험 조건) | l4 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/firewalls/) |
| `drill-selinux` | 드릴 — SELinux 실전 (시험 조건) | l4 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) |
| `drill-apparmor` | 드릴 — AppArmor 실전 (시험 조건) | l4 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/secure/apparmor/) |
| `drill-network` | 드릴 — 정적 네트워크 실전 (시험 조건) | l4 | RHCSA · LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/networking/netplan/) |

### 캡스톤 (종합 프로젝트)

| Lab (id) | Title | Level | Certif | Runtime | Companion guide |
|---|---|---|---|---|---|
| `capstone-mise-en-production` | 서버 프로덕션 배포: 1개 미션, 9개 산출물, 1회 재부팅 | l2 | RHCSA · LFCS | vm | [guide (FR)](https://www.stephane-robert.info/docs/admin-serveurs/linux/validation/) |
| `capstone-serveur-casse` | 장애 서버 복구: 응답 없는 사이트, 단서 없는 증상 | l3 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/troubleshoot/) |
| `rhcsa-mock-exam` | RHCSA EX200 모의시험 — VM 2대, 20개 과제 | l2 | RHCSA | vm | [guide](https://www.stephane-robert.info/en/docs/linux/certifications/rhcsa/) |
| `lfcs-mock-exam` | LFCS 모의시험 — Ubuntu 24.04, 17개 과제 | l2 | LFCS | vm | [guide](https://www.stephane-robert.info/en/docs/linux/certifications/lfcs/) |

_89 labs, table generated by `scripts/gen_catalog.py`._
<!-- LABS:END -->

## 기여 및 라이선스

- 기여 안내: [CONTRIBUTING](./CONTRIBUTING.md) (영문)
- 행동 강령: [Code of Conduct](./CODE_OF_CONDUCT.md) · 보안 정책: [SECURITY](./SECURITY.md) (영문)
- 릴리스 절차: [RELEASING](./RELEASING.md) (영문)
- 라이선스: [CC BY 4.0](./LICENSE)

### 라이선스 및 원저작자 표시

원본 저작물: Copyright (c) 2026 Stéphane Robert, https://www.stephane-robert.info

이 저작물은 [Creative Commons Attribution 4.0 International License (CC BY 4.0)](./LICENSE)에 따라 배포됩니다. 원저작자(Stéphane Robert)와 원본 블로그 출처를 적절히 표기하고 변경(한국어 번역) 사실을 명시하며 원저작자의 공식 보증을 암시하지 않는 조건으로 자유롭게 공유·개작할 수 있습니다.

`LICENSE` 파일은 GitHub 라이선스 자동 감지를 위해 공식 라이선스 원문만 수정 없이 유지합니다.
