# 실습 — 기본 부팅 타깃

## 핵심 복습

[**부팅 및 재부팅 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/reboot-shutdown/) (영문)

systemd는 시스템을 **타깃**(target), 즉 활성화할 유닛들의 집합 상태로 부팅합니다. `systemctl get-default`는 부팅 시 사용되는 타깃을 표시하고, `systemctl set-default <target>`은 이를 영구적으로 변경하며(실제로는 심볼릭 링크입니다), `systemctl isolate <target>`은 디스크에 아무것도 기록하지 않고 현재 상태만 즉시 전환합니다.

## 개념 및 실습 강의

아래 명령어들은 정상 동작 중인 AlmaLinux 10에서 직접 실행했으며, 붙여 넣은 출력 결과도 해당 머신의 실제 출력입니다. 강의 예제는 챌린지와 정반대 방향으로 진행합니다. 그래픽 환경이 필요 없는 서버에 그래픽 기본 타깃을 **설정**해 봄으로써 전체 동작 원리를 살피고 재부팅으로 이를 증명합니다. 실제 챌린지에서는 이 원리를 반대로 적용하세요.

### 타깃은 런레벨이 아닙니다

**런레벨**(runlevel)은 SysVinit에서 유래한 숫자 기반 단계입니다(`0` 종료, `1` 단일 사용자, `3` 네트워크 포함 다중 사용자, `5` 그래픽 인터페이스, `6` 재부팅). systemd는 더 이상 런레벨을 사용하지 않지만 호환성 계층을 유지하고 있으며, 같은 머신 안에 이 두 체계가 공존합니다.

그 증거는 유닛 디렉터리에 있습니다. `runlevelN.target` 파일들은 독립된 유닛이 아니라 실제 타깃을 가리키는 **링크**입니다.

```bash
ls -l /usr/lib/systemd/system/runlevel*.target
```

```text
runlevel0.target -> poweroff.target
runlevel1.target -> rescue.target
runlevel2.target -> multi-user.target
runlevel3.target -> multi-user.target
runlevel4.target -> multi-user.target
runlevel5.target -> graphical.target
runlevel6.target -> reboot.target
```

세 개의 SysV 런레벨(`2`, `3`, `4`)이 모두 같은 타깃으로 연결됩니다. 이 매핑은 일대일 대응이 아니라 **역사적인** 호환 구조입니다. 런레벨은 단순한 숫자였지만, 타깃은 종속성을 가진 하나의 유닛 이름입니다.

`runlevel` 명령어는 여전히 응답하며 두 개의 필드를 출력합니다. **이전** 런레벨과 **현재** 런레벨이며, `N`은 "부팅 이후 이전 런레벨 없음"을 뜻합니다.

```bash
runlevel        # → N 3
who -r          # →          run-level 3  2026-07-22 16:18
```

이 숫자를 근거로 판단하지 마세요. systemd 상태를 대략적으로 번역해 보여 줄 뿐이며 실제 기준(source of truth)이 아닙니다.

### 기본 타깃은 심볼릭 링크입니다

이해의 전환점이 되는 핵심 사실입니다. 기본 타깃은 설정 파일의 한 줄이 아니라 하나의 심볼릭 링크입니다.

```bash
systemctl get-default
ls -l /etc/systemd/system/default.target
```

```text
multi-user.target
lrwxrwxrwx. 1 root root 41 May 26 15:21 /etc/systemd/system/default.target -> /usr/lib/systemd/system/multi-user.target
```

`get-default`는 이 링크를 읽는 것 외에 아무것도 하지 않으며, `readlink -f`도 같은 답을 돌려줍니다. 마찬가지로 `set-default` 역시 이 링크를 다시 작성할 뿐이며, 실행 결과에도 그대로 표시됩니다.

```bash
sudo systemctl set-default graphical.target
```

```text
Removed '/etc/systemd/system/default.target'.
Created symlink '/etc/systemd/system/default.target' → '/usr/lib/systemd/system/graphical.target'.
```

이 링크는 `/etc/systemd/system/` 아래에 위치하므로 패키지가 `/usr/lib/systemd/system/`에 제공하는 유닛이 업데이트되어도 유지됩니다. 메모리가 아니라 디스크에 기록되기 때문에 영구적입니다.

지정하려는 타깃은 반드시 존재해야 하며, 그렇지 않으면 명령어가 작업을 거부하고 아무것도 건드리지 않습니다.

```bash
sudo systemctl set-default toto.target
# → Failed to set default target: Unit toto.target does not exist
# echo $?  →  1
systemctl get-default          # → graphical.target (변경되지 않음)
```

### 지금 바로 전환할지, 다음 부팅부터 적용할지

이 둘은 서로 다른 작업이며, 실무와 시험에서 가장 자주 혼동되는 부분입니다.

| 명령어 | 즉시 적용 여부 | 다음 부팅 시 적용 여부 |
|---|---|---|
| `systemctl isolate <target>` | 예 | 없음 |
| `systemctl set-default <target>` | 없음 | 예 |

`isolate`는 요청한 타깃의 유닛들을 시작하고, **그 타깃에 속하지 않는 모든 유닛을 중지합니다**. 텍스트 모드 머신에서 그래픽 타깃으로 전환하면 그래픽 타깃이 기존 구성을 모두 포함하고 있으므로 중지되는 유닛이 없으며, 기본 타깃 링크도 변경되지 않습니다.

```bash
systemctl is-active graphical.target    # → inactive
sudo systemctl isolate graphical.target
systemctl is-active graphical.target    # → active
systemctl get-default                   # → multi-user.target (변경되지 않음!)
runlevel                                # → 3 5  (이전 3에서 현재 5로 전환)
```

이 시점에서 머신은 기본 타깃과 **다른** 타깃으로 동작하고 있습니다. 완전히 정상적인 상태이지만 휘발성이므로 재부팅하면 사라집니다.

모든 타깃을 `isolate`로 전환할 수 있는 것은 아닙니다. 유닛 파일에 `AllowIsolate=yes`가 설정되어 있어야 하며, 그렇지 않으면 systemd가 거부합니다.

```bash
sudo systemctl isolate basic.target
# → Failed to start basic.target: Operation refused, unit may not be isolated.
```

> **원격 머신에서는 각별히 주의하세요.** `isolate`는 대상 타깃에 없는 유닛을 모두 중지합니다. 현재보다 기능이 적은 타깃으로 전환하면 네트워크가 끊겨 본인의 SSH 세션까지 복구 불가능하게 차단될 수 있습니다. 콘솔 접근 권한이 없는 머신에서는 현재 의존 중인 서비스를 모두 포함하는 타깃으로만 전환하세요.

### 재부팅으로 영속성 검증

링크를 만들어 둔 것만으로는 아무것도 증명되지 않습니다. 실제로 부팅해 보아야 그 링크가 읽힌다는 사실을 입증할 수 있습니다. 위에서 `set-default graphical.target`을 실행한 뒤 재부팅하고 결과를 확인해 보겠습니다.

```bash
sudo systemctl reboot
# ... 다시 접속 ...
systemctl get-default        # → graphical.target
runlevel                     # → N 5   (이전 값 없음: 실제 부팅임을 의미)
who -r                       # →          run-level 5  2026-07-22 17:10
systemctl is-active graphical.target multi-user.target
# → active
# → active
```

그래픽 타깃이 다중 사용자 타깃을 **포함**하고 있기 때문에 두 타깃이 모두 활성(`active`) 상태입니다(자세한 내용은 다음 절에서 다룹니다). `runlevel` 출력의 `N`은 `isolate`로 전환한 것이 아니라 실제 부팅을 거쳐 올라왔음을 확인해 줍니다.

연계 가이드에서 강조하는 재부팅 전후의 두 가지 습관은 다음과 같습니다.

```bash
systemctl list-units --failed    # 재부팅 전: 이미 실패한 서비스는 재부팅 후에도 그대로 남음
systemctl is-system-running      # 재부팅 후: "running"이 출력되어야 함
```

테스트 머신에서는 두 명령어가 각각 `0 loaded units listed.`와 `running`을 반환했습니다. 그래픽 인터페이스가 전혀 설치되어 있지 않은데도 그래픽 타깃으로 부팅했을 때 아무런 장애도 발생하지 않았습니다.

### 타깃은 유닛의 집합이며, 그 구조를 직접 읽을 수 있습니다

현재 활성화된 타깃 목록은 다음과 같이 조회할 수 있습니다.

```bash
systemctl list-units --type=target
```

```text
UNIT                     LOAD   ACTIVE SUB    DESCRIPTION
basic.target             loaded active active Basic System
[...]
multi-user.target        loaded active active Multi-User System
network-online.target    loaded active active Network is Online
[...]
27 loaded units listed.
```

활성 타깃이 이렇게 많은 이유는 타깃들이 서로 중첩되어 있기 때문입니다. `sysinit.target`, 이어서 `basic.target`, 그다음 최종 타깃 순으로 쌓입니다. `list-dependencies` 명령어로 이 트리를 펼쳐 볼 수 있습니다.

```bash
systemctl list-dependencies multi-user.target
```

```text
multi-user.target
● ├─auditd.service
● ├─chronyd.service
● ├─firewalld.service
● ├─NetworkManager.service
● ├─sshd.service
[...]
● ├─basic.target
● │ ├─paths.target
[...]
```

이 머신에서는 전체 트리가 119줄에 달합니다. 속이 찬 원은 활성 유닛을, 빈 원은 비활성 유닛을 나타냅니다.

이 트리는 두 가지 서로 다른 관계로 구성되며, 그 차이를 구분하는 것은 단골 함정 문제입니다.

- `Requires=`: **강한** 종속성입니다. 요구된 유닛이 실패하면 해당 타깃도 함께 실패합니다.
- `Wants=`: **느슨한** 종속성입니다. 유닛이 존재하면 시작하지만, 유닛이 없거나 실패하더라도 타깃 완료를 막지 않습니다.

그래픽 타깃의 이 관계를 직접 확인해 보겠습니다.

```bash
systemctl show -p Requires -p Wants -p AllowIsolate graphical.target
```

```text
Requires=multi-user.target
Wants=systemd-update-utmp-runlevel.service display-manager.service
AllowIsolate=yes
```

모든 답이 여기에 있습니다. 그래픽 타깃은 다중 사용자 타깃을 **필수로 요구**(`Requires=`)하며(앞서 두 타깃이 동시에 활성화되었던 이유입니다), 여기에 더해 디스플레이 관리자를 **희망**(`Wants=`)할 뿐입니다. 그것이 그래픽 타깃이 실제로 덧붙이는 전부입니다.

그런데 이 서버 이미지에는 디스플레이 관리자가 존재하지 않습니다.

```bash
systemctl status display-manager.service
# → Unit display-manager.service could not be found.
```

이 서비스가 `Requires=`가 아니라 `Wants=`에 들어 있기 때문에, 그래픽 타깃은 화면에 아무것도 띄우지 못한 채 정상적으로 시작됩니다. 결국 머신은 실패한 유닛 하나 없이 `run-level 5`로 재부팅됩니다. 서버에 그래픽 기본 타깃이 설정되어 있을 때 요란한 오류를 내는 대신 조용히 불필요한 상태로 남아 있는 이유가 바로 이것입니다.

### rescue와 emergency 타깃: 직접 실행하지 않고 이해하기

트러블슈팅용 타깃은 두 가지가 있으며, 둘의 차이를 정확히 알아 두어야 합니다.

| 타깃 | 요구 항목 | 도달 상태 |
|---|---|---|
| `rescue.target` | `Requires=rescue.service sysinit.target` | 시스템 초기화 완료, 로컬 파일 시스템 마운트됨, root 셸 제공, 애플리케이션 서비스 및 네트워크 없음 |
| `emergency.target` | `Requires=emergency.service` | root 셸 외에 아무것도 없음, 루트 파일 시스템이 읽기 전용으로 마운트됨 |

차이는 유닛 파일의 딱 한 줄에 있습니다. `rescue.target`은 `sysinit.target`을 요구하지만, `emergency.target`은 아무것도 요구하지 않습니다. `emergency.target`은 복구 모드조차 부팅되지 않을 때(예: `/etc/fstab` 오류) 사용하는 최후의 수단입니다. 이 상태에서 무언가를 복구하려면 먼저 루트 파일 시스템을 쓰기 가능하게 다시 마운트해야 합니다.

```bash
mount -o remount,rw /
```

이 두 타깃은 원격으로 접근하기 어려우며, 그 이유는 각 서비스 유닛 파일에 적혀 있습니다.

```bash
systemctl cat rescue.service | grep -E 'ExecStart=|StandardInput'
```

```text
ExecStart=-/usr/lib/systemd/systemd-sulogin-shell rescue
StandardInput=tty-force
```

`StandardInput=tty-force` 설정 때문에 복구 셸은 **로컬 터미널에 묶입니다**. 두 타깃 모두 네트워크와 `sshd`를 포함하지 않으므로, SSH로 접속한 상태에서 `systemctl isolate rescue.target`을 실행하면 그 즉시 자신의 세션이 끊기고 아무도 앉아 있지 않은 콘솔로 제어권이 넘어갑니다.

그래서 부트 로더를 통해 진입합니다. GRUB 메뉴에서 `e` 키를 눌러 `linux` 줄 끝에 아래 커널 매개변수 중 하나를 추가한 뒤, `Ctrl+X`를 눌러 해당 부팅에 한해 1회성으로 진입합니다.

```text
systemd.unit=rescue.target
systemd.unit=emergency.target
```

이 매개변수는 `default.target` 링크를 바꾸지 않으며 오직 그 한 번의 부팅에만 유효합니다. 반대로 영구 GRUB 설정에 `systemd.unit=`을 남겨 두면 매 부팅마다 `get-default` 결과와 실제 부팅 타깃이 어긋나게 됩니다.

> **이 두 타깃은 본 강의를 작성하는 동안 의도적으로 실행하지 않았습니다.** 테스트 머신은 SSH로만 접근 가능하므로 `isolate`든 부팅 매개변수든 어느 쪽으로 실행해도 즉시 접속이 끊기기 때문입니다. 위의 내용은 실제 전환이 아니라 유닛 파일 조회(`systemctl cat`, `systemctl show`)를 통해 확인한 것입니다. 여러분도 같은 원칙을 지키세요. 원격 머신에서는 절대로 `rescue.target`, `emergency.target`, `poweroff.target`을 **기본** 타깃으로 설정하지 마세요. 다시는 접속할 수 없게 됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 조치 방법 |
|---|---|---|
| `set-default`가 성공했는데 부팅 타깃이 바뀌지 않은 것처럼 보임 | 링크 대신 `runlevel` 출력을 확인함 | `systemctl get-default`와 `ls -l /etc/systemd/system/default.target`을 기준으로 확인 |
| `Unit X.target does not exist` | 타깃 이름 오타 또는 `.target` 접미사 누락 | `systemctl list-unit-files --type=target`으로 정확한 이름 확인 |
| `Operation refused, unit may not be isolated` | 해당 타깃에 `AllowIsolate=yes`가 없음 | 전환이 허용된 타깃으로만 `isolate` 실행 |
| `isolate` 실행 후 SSH 세션이 끊어짐 | 대상 타깃에 네트워크와 `sshd`가 없음 | 콘솔을 통해서만 복구 가능하므로 원격 환경에서는 회피 필요 |
| 아무도 건드리지 않았는데 부팅 시 타깃이 바뀜 | 커널 매개변수에 `systemd.unit=`이 남아 있음 | `cat /proc/cmdline` 확인 후 GRUB 설정 점검 |
| `journalctl -b -1` 실행 시 "no persistent journal was found" 출력 | 해당 이미지의 저널이 영구 저장 모드가 아님 | 이전 부팅 기록이 없으므로 현재 부팅의 `systemctl list-units --failed`로 확인 |
