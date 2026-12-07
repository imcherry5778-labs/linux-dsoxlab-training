# 크래시 루프에 빠진 systemd 서비스

## 상황

**alma-rhcsa-1.lab** 서버의 당직 관리자를 맡고 있습니다. 새벽 3시에 장애 알림이 울립니다. 내부 API를 제공하는 `demo-crashloop` 서비스가 간밤의 배포 이후 **계속 반복 재시작**되고 있습니다.

릴리스 티켓에는 코드 변경 사항이 전혀 기록되어 있지 않습니다. 설정 또는 패키징 문제로 의심되는 상황입니다.

이 서비스는 의도적으로 단순하게 구성되어 있습니다. 시작 시 설정 파일을 읽고 요청을 대기하는 가짜 HTTP 데몬입니다. 이번 실습의 핵심 학습 목표는 전적으로 **진단 방법론**에 있습니다.

## 🎯 챌린지 — 크래시 루프 상태의 서비스 진단 및 복구

### ✅ 목표

타깃 VM(기본값: `alma-rhcsa-1.lab`)에서 `demo-crashloop` 서비스를 `failed`/`activating` 상태에서 `active` **및** `enabled` 상태로 전환하여, 복구 결과가 **재부팅 후에도 유지되도록** 하세요(RHCSA `persistence_after_reboot` 기준).

`dsoxlab ssh`로 타깃 VM에 직접 접속해 작업합니다. 별도의 스크립트를 작성할 필요 없이 진단 및 복구 명령을 터미널에서 직접 실행하세요. 검증은 pytest+testinfra 테스트를 실행하는 `dsoxlab check`로 진행합니다.

### 🧪 권장 진단 절차

숙련된 시스템 관리자는 외워 둔 처방을 그대로 입력하지 않고, 체계적인 절차를 따릅니다.

1. **크래시 루프 확인**
   `systemctl status demo-crashloop.service`

2. 시스템 저널에서 **근본 원인 파악**(마지막이 아니라 최초 오류 메시지 확인)
   `sudo journalctl -u demo-crashloop.service -b --no-pager | head -30`

3. 바이너리가 요구하는 **실행 조건(계약) 확인**
   `sudo systemctl cat demo-crashloop.service`
   `sudo cat /usr/local/bin/demo-crashloop`

4. **영구적인 복구 적용**(재부팅 후에도 유지되도록 서비스가 `active`이면서 동시에 `enabled` 상태여야 합니다)

5. **결과 검증**
   `systemctl is-active demo-crashloop.service`
   `systemctl is-enabled demo-crashloop.service`

### 🧩 피해야 할 함정

- **SELinux나 `firewalld` 비활성화 금지**: 문제를 덮으려고 보안 기능을 끄지 마세요. 서비스가 실패하는 데에는 명확한 원인이 있습니다.
- **시스템 설정 파일에 `chmod 777` 적용 금지**: 올바른 권한 모드는 `0644`, 소유자·그룹은 `root:root`입니다.
- **`systemctl restart`만으로 충분**: 여기서는 유닛 파일이 아니라 애플리케이션 설정을 변경하므로 `daemon-reload`는 필요하지 않습니다.
- **`enabled`와 `active`는 서로 다른 상태**: 서비스가 현재 `active` 상태이더라도 `enabled`가 아니면 재부팅 후 자동으로 시작되지 않습니다.

### 🚀 시작하기

방금 `dsoxlab run`을 실행했다면 이미 VM에 접속된 상태입니다. 그렇지 않다면 다음 명령으로 접속하세요.

```bash
dsoxlab ssh alma-rhcsa-1
```

### 🧪 자동 검증

문제를 해결했다고 판단되면(VM 내부가 아니라 로컬 호스트에서) 다음 명령을 실행하세요.

```bash
dsoxlab check depanner-service-crash-loop
```

자동 테스트는 타깃 VM에서 다음 항목을 검증합니다.

- `/etc/demo-crashloop/config.yml` 파일이 존재하며 권한 모드가 `0644`, 소유권이 `root:root`입니다.
- 해당 파일에 `port: <number>` 형식의 줄이 포함되어 있습니다.
- `systemctl is-active demo-crashloop.service` 명령이 `active`를 반환합니다.
- `systemctl is-enabled demo-crashloop.service` 명령이 `enabled`를 반환합니다(RHCSA `persistence_after_reboot` 기준).
- 최근 저널에 초기 오류 패턴이 더 이상 나타나지 않습니다.

### 🧹 초기화

진단을 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
dsoxlab reset depanner-service-crash-loop
```

이 명령은 `cleanup.yaml`에 이어 `setup.yaml`을 다시 실행하여 VM을 초기 크래시 루프 상태로 되돌립니다.

### 💡 심화 학습

- **`systemctl status` 종료 코드**: 서비스가 `active`이면 0, 그렇지 않으면 3을 반환합니다. 모니터링 스크립트 작성에 유용합니다.
- **`systemd-analyze verify <unit-file>`**: 유닛 파일을 실제로 로드하기 전에 구문 오류를 미리 검출합니다.
- **`journalctl --rotate` + `--vacuum-time=1d`**: 밤사이 크래시 루프로 `/var/log/journal/` 용량이 가득 찼을 때 수동으로 로그를 로테이션하고 정리하는 데 유용합니다.
- **오버라이드 드롭인(drop-in)**: 메인 유닛 파일을 직접 수정하지 않고 `/etc/systemd/system/<svc>.d/override.conf` 파일에서 `Restart=`, `RestartSec=`, `ExecStartPre=` 등을 재정의할 수 있습니다.

### 🤔 생각해 볼 질문

1. 운영 환경의 **동일한 서버 3대**에서 이 서비스가 동시에 크래시 루프에 빠졌다면 어떤 전략을 선택하시겠습니까? 각 서버에 직접 접속해 수동으로 복구할지, 아니면 Ansible 플레이북을 작성할지 생각해 보세요.

2. 이 크래시 루프를 사전에 **예방**하려면 어떻게 해야 할까요? (힌트: Ansible의 `validate=`, `systemd-analyze verify`, 유닛 파일에 `Requires=` 또는 `ConditionPathExists=` 종속성 선언)

3. 서비스가 즉시 종료되지 않고 정상 재시작된 뒤 30분 후에 종료된다면 진단 방식을 어떻게 바꿔야 할까요? 어떤 추가 도구(`coredumpctl`, `systemd-analyze blame`)를 활용할 수 있을까요?
