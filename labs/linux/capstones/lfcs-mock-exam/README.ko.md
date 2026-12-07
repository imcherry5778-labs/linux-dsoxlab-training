# 캡스톤 — LFCS 모의시험

**17개 과제, 100점 만점, 120분, 머신 1대. 합격 기준: 70/100점. 힌트 없음.**
이 모의시험은 **LFCS 전용**입니다. Ubuntu 24.04에서만 진행하며 AlmaLinux 타깃은
없습니다.

[**연계 가이드의 LFCS 안내**](https://www.stephane-robert.info/en/docs/linux/certifications/lfcs/) (영문)

## 모의시험이란

모의시험은 일반 실습 랩도 아니고 드릴도 아닙니다. 드릴은 20분 동안 한 가지 주제를
복습하는 훈련이지만, 모의시험은 피로도, 시간 배분, 최종 점수까지 실제 시험 세션
전체를 그대로 재현합니다.

- **힌트는 전혀 제공되지 않습니다.** 점수를 포기하고 보는 기능도 없습니다.
- **공식 5개 영역이 실제 출제 비중 그대로 출제됩니다.** 필수 명령(Essential
  Commands) 20%, 운영 배포(Operations Deployment) 25%, 사용자 및 그룹(Users and
  Groups) 10%, 네트워킹(Networking) 25%, 스토리지(Storage) 20%입니다. 즉, 두
  영역만으로 전체 배점의 절반을 차지합니다.
- **모든 설정은 재부팅 후에도 유지되어야 합니다.** 재부팅 시 사라지는 방화벽 규칙,
  파일 시스템 테이블에서 누락된 마운트, 시작만 하고 활성화(enabled)하지 않은
  서비스는 어떤 명령어를 입력했든 모두 0점 처리됩니다.

## 시작 전 알아둘 사항

이 모의시험을 맨 먼저 치르지 마세요. 모의시험은 개념을 배우는 단계가 아니라 실습 랩과
드릴을 마친 **뒤에** 실력을 측정하기 위해 응시하는 과제입니다. 각 주제가 어느 랩에서
다루어지는지 영역별로 정리하면 다음과 같습니다.

| 영역 및 출제 내용 | 해당 내용을 다루는 랩 |
|---|---|
| Essential Commands: 조건에 맞는 파일 검색 | `l1-find-files` |
| Essential Commands: 압축 아카이브 | `l1-tar-archives` |
| Essential Commands: 줄 필터링 | `l1-grep-regex` |
| Essential Commands: 하드 링크와 심볼릭 링크 | `l1-links-hard-sym` |
| Essential Commands: 권한과 8진수 표기법 | `l1-permissions-ugo` |
| Essential Commands: 공유 디렉터리와 set-GID 비트 | `l2-collaborative-setgid` |
| Operations: 서비스 유닛 작성 및 활성화 | `l3-service-create-unit` |
| Operations: 시작되지 않는 서비스 진단 | `l3-service-diagnose` |
| Operations: `OnCalendar` 타이머 | `l3-scheduling-timers` |
| Operations: 사용자 cron 테이블 | `l3-scheduling-cron` |
| Users and Groups: 지정된 속성의 계정 생성 | `l2-user-lifecycle` |
| Users and Groups: 최소 권한으로 `sudo` 위임 | `l2-sudo-delegation` |
| Networking: 영구 정적 주소 및 경로 | `l4-network-static-persist` |
| Networking: `getent hosts`로 확인하는 로컬 이름 해석 | `l4-network-troubleshoot` |
| Networking: 세션을 끊지 않고 포트 개방 | `l4-firewall-persist` |
| Storage: 디스크 파티셔닝 | `l2-partition-gpt` |
| Storage: LVM 스택 및 확장 | `l2-lvm-extend-persist` |
| Storage: XFS 파일 시스템 | `l2-filesystem-create-xfs` |
| Storage: UUID 기반 영구 마운트 | `l2-fstab-persist-uuid` |
| Storage: 스왑 | `l2-swap-management` |

시험의 네 가지 주제는 이 저장소 안에 별도 강의 문서가 수록되어 있지 않습니다. 해당
주제를 다루는 랩이 직접 강의하는 대신 온라인 가이드를 안내하기 때문입니다. Debian
패키지 관리 및 버전 고정을 다루는 `lfcs-package-apt`, 네트워크 구성을 다루는
`lfcs-netplan-static`, 방화벽을 다루는 `lfcs-firewall-ufw`, 원격 파일 시스템을
다루는 `lfcs-mount-cifs`가 이에 해당합니다. 이 네 랩은 모두 직접 실습할 수 있으므로
미리 풀어 볼 가치가 충분합니다. 강의 문서만 없을 뿐 실습 과제 자체는 갖추어져
있습니다. 또한 `l4-network-static-persist`와 `l4-firewall-persist` 랩은 다른
도구를 사용하지만 RHEL 환경에서 동일한 사고방식을 다룹니다.

## 시험 환경으로 들어가기

120분 동안 17개 과제를 풀면 과제당 평균 7분입니다. 이 시간 배분은 문제 순서에 끌려다니지
않고 직접 순서를 정할 때만 지킬 수 있습니다.

- **첫 명령어를 입력하기 전에 문제 전체를 먼저 읽으세요.** 각 과제의 영역과 배점을
  메모해 두세요. 네트워킹과 스토리지 과제는 배점이 크고 시간이 오래 걸리므로 마지막으로
  미루면 끝내지 못하기 쉽습니다. 필수 명령(Essential Commands)은 과제당 배점이 작지만
  빠르게 처리할 수 있으므로, 시간을 오래 붙잡지 말고 중간중간 여유 점수를 챙기는 용도로
  활용하세요.
- **과제마다 제한 시간을 정하고 지키세요.** 계획한 시간의 두 배를 넘겼다면 그 과제는
  잠시 두고 다음으로 넘어가세요. 머리가 맑아진 뒤에 다시 돌아오면 됩니다. 5점짜리 과제
  하나에 7분을 더 쓰면 다른 과제 두 개를 풀 시간을 잃게 됩니다.
- **머신 접속이 끊어지지 않도록 주의하세요.** 이 시험에서 본인을 스스로 차단할 수 있는
  작업은 방화벽 활성화와 네트워크 설정 변경, 두 가지입니다. 둘 중 어느 작업이든 시작하기
  전에 두 번째 세션을 미리 열어 두고, 필터링을 활성화하기 전에 SSH 접근이 계속 허용되어
  있는지 확인하세요. 또한 현재 세션이 사용하는 인터페이스는 절대 수정하지 마세요.
  네트워크 과제는 전용 인터페이스를 대상으로 하므로 이를 정확히 식별하고,
  `ip route get 1.1.1.1`이 반환하는 인터페이스와 혼동하지 마세요.
- **방금 편집한 설정 파일이 아니라 시스템을 직접 읽는 도구로 각 과제를 검증하세요.**
  유닛은 `systemctl is-enabled`와 `systemctl is-active`, 마운트는 `findmnt`와
  `blkid`, 스왑은 `swapon --show`, 계정과 이름 해석은 `getent`, 권한 위임은
  `sudo -l -U`로 확인하세요.
- **제출하기 전에 머신을 재부팅하세요.** 재부팅만이 의미 있는 유일한 영속성 증명이며,
  바로 그것이 시험에서 평가하는 핵심입니다. 처음부터 시간 계획에 재부팅 소요 시간을
  포함해 두세요.

## 실습을 마친 뒤

채점 결과는 점수만 알려 주는 것이 아니라 **어느 과제**가 실패했는지, 그리고 검증 시점에
**시스템에 실제로 무엇이 설정되어 있었는지**까지 알려 줍니다. 실패한 과제들을 다섯 개
영역에 대응해 분석해 보세요. 한 영역에서 과제 세 개가 실패한 경우와 여러 영역에 걸쳐
과제 세 개가 흩어져 실패한 경우는 원인이 다릅니다. 전자라면 부족한 주제가 명확히 드러난
것이고, 후자라면 시간 관리나 영속성 처리 습관을 보완해야 한다는 신호입니다.

그런 다음 실패한 과제의 실습 랩과 해당 영역의 드릴을 다시 복습하고 나서 이 모의시험에
재도전하세요. 바로 다시 풀면 실력이 아니라 문제 지문에 대한 기억력만 측정하게 됩니다.
