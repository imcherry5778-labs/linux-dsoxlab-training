# 작업 중인 배포판 계열 파악

## 상황

Linux 서버 세계는 두 개의 큰 계열로 나뉘며, 관리 방식도 서로 다릅니다. 패키지 관리자가 다르고, 설치 명령도 다르며, 일부 설정 파일의 위치 역시 다릅니다. 다른 계열에 맞춰 작성된 절차를 그대로 적용하면 결정적인 순간에 명령을 찾을 수 없다는 오류를 만나게 됩니다.

따라서 머신에 무엇인가를 설치하기 전에 먼저 눈앞의 시스템이 어떤 계열인지 알아야 합니다. 이 랩에서는 머신의 배포판 계열을 추측하지 않고 직접 **확인**합니다. 검증 과정에서는 입력한 답안을 시스템이 실제로 노출하는 정보와 대조합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/fundamentals/discover-linux/server-distributions/

## 배포판 생태계 확인하기

**`challenge/work/`** 디렉터리에서 작업하세요. `dsoxlab run` 명령으로 해당 위치에 `choix-distro.txt` 파일이 생성되었습니다.

---

### 미션

배포판 계열마다 고유한 생태계(계열, 패키지 관리자, 명령어)가 있습니다. 무엇인가를 설치하기 전에 **현재 어떤 계열을 사용 중인지** 알아야 합니다. 머신의 실제 생태계를 확인하고 `choix-distro.txt`에 다음 세 가지 값을 기록하세요.

1. `FAMILY` — `/etc/os-release`에서 파악한 배포판 계열(`debian`, `rhel`, `suse`, `arch`, `alpine`).
2. `PACKAGE_MANAGER` — 실제로 설치되어 있는 패키지 관리자(`apt`, `dnf`, `zypper`, `pacman`, `apk`).
3. `INSTALL_CMD` — 해당 패키지 관리자로 패키지를 설치하는 명령.

### 제약 조건

- 각 답안은 **머신이 실제로 노출하는 정보**와 일치해야 합니다. 검증 시 계열은 `/etc/os-release`로, 패키지 관리자는 `which`로 확인합니다. 현재 머신과 맞지 않는 답안은 실패 처리됩니다.
- 모든 `<value>` 플레이스홀더를 실제 값으로 교체해야 합니다.

### 유용한 명령어

```bash
grep -E '^ID=|^ID_LIKE=' /etc/os-release
which apt ; which dnf ; which zypper ; which pacman ; which apk
```

### 검증

```bash
dsoxlab check l1-choose-distro
```

> 상황(입문자, RHCSA, 개인 서버 등)에 따른 배포판 **선택** 기준과 계열 간 차이는 강의와 퀴즈에서 다룹니다. 이 랩은 현재 사용 중인 시스템을 스스로 판별할 수 있는지 검증합니다.
