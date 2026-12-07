# 실습 — sysctl로 커널 영구 보안 강화

## 핵심 복습

[**sysctl 보안 강화 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/sysctl/) (영문)

`sysctl -w key=value`는 커널 매개변수를 즉시 변경하지만 재부팅하면 사라집니다. `/etc/sysctl.d/*.conf`에 파일(한 줄에 `key = value` 형식)을 작성해야 영구적으로 유지되며, `sysctl --system`은 모든 설정 파일을 다시 불러옵니다. `sysctl -n <key>`는 현재 커널에 적용된 값을 읽습니다.

## 개념 및 실습 강의

아래 예제에서는 보안에 영향을 주지 않는 편의용 매개변수 두 가지(`kernel.pid_max`와 `net.core.somaxconn`)를 다룹니다. 실제 챌린지에서는 다른 매개변수와 다른 값을 요구합니다. 여기서의 목표는 설정 한 줄을 그대로 복사하는 것이 아니라 올바른 절차와 함정을 익히는 것입니다.

이 강의의 모든 출력 결과는 커널 `6.12.0-211.7.3.el10_2.x86_64`와 `procps-ng 4.0.4`의 `sysctl`이 설치된 AlmaLinux 10.2 VM에서 직접 수집했습니다. 기본값은 배포판과 커널 버전에 따라 달라지므로, 값을 바꾸기 전에는 항상 현재 설정된 값을 먼저 기록해 두세요.

### 커널 매개변수는 곧 하나의 파일

`sysctl`이 하는 일은 단 하나뿐입니다. `/proc/sys/` 아래에 노출된 커널 변수를 읽고 쓰는 것입니다. 점으로 구분된 계층적 이름과 파일 경로는 **완전히 같은 주소**이며, 점(`.`)이 슬래시(`/`)를 대신할 뿐입니다. 따라서 아래 두 읽기 방식은 정확히 동일합니다.

```console
$ sysctl -n net.core.somaxconn
4096
$ cat /proc/sys/net/core/somaxconn
4096
```

쓰기 역시 양쪽 모두 같은 방식으로 동작합니다.

```console
$ echo 2048 | sudo tee /proc/sys/net/core/somaxconn
2048
$ sysctl -n net.core.somaxconn
2048
$ sudo sysctl -w net.core.somaxconn=4096
net.core.somaxconn = 4096
```

가능하면 `sysctl`을 사용하세요. 잘못된 경로에 `echo`를 쓰면 일반 파일이 만들어질 수 있는 반면, `sysctl`은 키의 유효성을 검사하고 존재하지 않는 매개변수라면 오류를 알려 줍니다.

```console
$ sudo sysctl -w kernel.parametre_inexistant=1
sysctl: cannot stat /proc/sys/kernel/parametre_inexistant: No such file or directory
$ echo $?
1
```

검색 명령어도 반드시 기억해 두세요. 이 머신만 해도 1,090개의 매개변수가 노출되어 있으며(`sysctl -a | wc -l`), 정확한 이름을 모두 외울 수는 없습니다.

```console
$ sysctl -a --pattern 'vm.swappiness|kernel.pid_max'
kernel.pid_max = 4194304
vm.swappiness = 30
```

### 값 설정하기: 임시 적용과 영구 적용

혼동해서는 안 되는 동작들을 정리하면 다음과 같습니다.

| 동작 | 명령어 | 적용 범위 |
|---|---|---|
| 읽기 | `sysctl -n <key>` | 해당 없음 |
| 실행 중 임시 쓰기 | `sudo sysctl -w <key>=<value>` | **재부팅 시 초기화** |
| 영구 저장 | `/etc/sysctl.d/*.conf`에 한 줄 추가 | 매 부팅 시 다시 읽음 |
| 재부팅 없이 적용 | `sudo sysctl --system` | **모든** 설정 파일을 다시 읽음 |

따라서 정석 조합은 언제나 같습니다. **먼저 파일을 작성하고**, 그다음 **`sysctl --system`으로 적용**합니다. `-w` 단독 실행은 값을 잠깐 시험해 볼 때만 사용하며, 서버를 영구 구성하는 용도로는 사용하지 마세요.

파일 형식은 매우 단순합니다. 한 줄에 하나의 할당문을 쓰며, `=` 앞뒤 공백은 자유롭게 둘 수 있고 `#`으로 주석을 답니다.

```ini
# /etc/sysctl.d/99-atelier.conf
kernel.pid_max = 65536
```

### 우선순위를 결정하는 읽기 순서

`sysctl --system`은 디렉터리 하나가 아니라 네 군데의 소스를 순서대로 읽습니다. 시스템 및 패키지 파일이 있는 `/usr/lib/sysctl.d/`, 휘발성 설정용 `/run/sysctl.d/`, 관리자 설정용 `/etc/sysctl.d/`, 그리고 맨 마지막에 `/etc/sysctl.conf`를 읽습니다. 적용하는 파일을 하나씩 화면에 출력하므로 가장 훌륭한 진단 도구이기도 합니다.

```console
$ sudo sysctl --system
* Applying /etc/sysctl.d/10-atelier.conf ...
* Applying /usr/lib/sysctl.d/10-default-yama-scope.conf ...
* Applying /usr/lib/sysctl.d/10-map-count.conf ...
* Applying /usr/lib/sysctl.d/50-coredump.conf ...
* Applying /usr/lib/sysctl.d/50-default.conf ...
* Applying /usr/lib/sysctl.d/50-libkcapi-optmem_max.conf ...
* Applying /usr/lib/sysctl.d/50-pid-max.conf ...
* Applying /usr/lib/sysctl.d/50-redhat.conf ...
* Applying /etc/sysctl.d/99-sysctl.conf ...
* Applying /etc/sysctl.conf ...
[...]
kernel.pid_max = 131072
[...]
kernel.pid_max = 4194304
```

이 목록을 유심히 살펴보세요. 파일들은 **디렉터리별로 묶여서 읽히는 것이 아니라**, 모든 디렉터리를 통틀어 **파일 이름순**으로 정렬되어 적용됩니다. 그리고 가장 나중에 적용된 할당값이 최종 승리하므로, `/etc/`의 `10-` 파일은 `/usr/lib/`의 `50-` 파일에 밀리게 됩니다. 위 출력이 정확히 그 현상을 보여 줍니다. `/etc/sysctl.d/10-atelier.conf`에서 `131072`를 요청했지만, 그 뒤에 적용된 `/usr/lib/sysctl.d/50-pid-max.conf`가 다시 `4194304`로 덮어썼습니다.

```console
$ sysctl -n kernel.pid_max
4194304
```

같은 파일의 이름을 `99-atelier.conf`로 바꾸면 맨 나중에 읽히게 됩니다.

```console
$ sudo sysctl --system
[...]
* Applying /usr/lib/sysctl.d/50-pid-max.conf ...
* Applying /usr/lib/sysctl.d/50-redhat.conf ...
* Applying /etc/sysctl.d/99-atelier.conf ...
* Applying /etc/sysctl.d/99-sysctl.conf ...
[...]
kernel.pid_max = 4194304
kernel.pid_max = 65536
$ sysctl -n kernel.pid_max
65536
```

> **반드시 기억해야 할 규칙.** 파일 이름이 서로 다를 때는 디렉터리가 아니라 **파일 이름**의 사전순이 우선순위를 결정합니다. 관리자 설정 파일에 `99-` 접두사를 붙이는 관례가 바로 여기서 나왔습니다. 가장 마지막에 읽혀 이전 설정을 모두 덮어쓰기 때문입니다.

디렉터리 우선순위가 작용하는 경우는 단 하나뿐입니다. **파일 이름이 완전히 같을 때**, `/etc/`에 있는 파일이 `/usr/lib/`의 같은 이름 파일을 완전히 가려 버려 아예 읽히지 않게 만듭니다.

```console
$ sudo sysctl --system | grep pid-max
* Applying /etc/sysctl.d/50-pid-max.conf ...
```

이 방식은 일반적인 값 설정에 사용하지 마세요. 값을 지정하기 위한 용도가 아니라 패키지가 제공하는 기본 파일을 무력화할 때 쓰는 메커니즘입니다.

### 재부팅으로 영속성 검증하기

sysctl 설정은 재부팅한 뒤에도 그대로 복원되어야 비로소 의미가 있습니다. 확인 실험은 단 한 번이면 충분합니다. 한 값은 파일로 설정하고 다른 값은 `-w`로만 설정한 뒤 재부팅해 보겠습니다.

```console
$ cat /etc/sysctl.d/99-atelier.conf
kernel.pid_max = 65536
$ sudo sysctl -w net.core.somaxconn=8192
net.core.somaxconn = 8192
$ sysctl kernel.pid_max net.core.somaxconn
kernel.pid_max = 65536
net.core.somaxconn = 8192
$ sudo systemctl reboot
```

재부팅 후 확인한 결과입니다.

```console
$ sysctl kernel.pid_max net.core.somaxconn
kernel.pid_max = 65536
net.core.somaxconn = 4096
```

파일에 적은 값은 다시 적용되었지만 `-w`로 바꾼 값은 사라졌습니다. 부팅 초기 단계에서 `systemd-sysctl` 서비스가 동일한 디렉터리들을 다시 읽어 적용합니다.

```console
$ journalctl -b -u systemd-sysctl --no-pager | tail -2
systemd[1]: Starting systemd-sysctl.service - Apply Kernel Variables...
systemd[1]: Finished systemd-sysctl.service - Apply Kernel Variables.
```

### 함정: 파일을 삭제해도 값이 복원되지 않는 이유

아무런 경고 메시지도 띄우지 않기 때문에 가장 치명적인 실수입니다. `/etc/sysctl.d/`의 파일은 부팅 시 커널에 **설정할 값**을 기술할 뿐, 되돌릴 상태를 기록하지는 않습니다. 한 번 커널 메모리에 기록된 값은 그대로 유지되며, `sysctl --system`에는 이를 취소하는 기능이 없습니다.

```console
$ sysctl -n net.core.somaxconn
1024
$ sudo rm /etc/sysctl.d/99-atelier.conf
$ sudo sysctl --system > /dev/null
$ sysctl -n net.core.somaxconn
1024
```

원래 값은 `4096`이었습니다. 원래 값으로 되돌리는 방법은 재부팅하거나 값을 명시적으로 다시 쓰는 두 가지뿐입니다.

```console
$ sudo sysctl -w net.core.somaxconn=4096
net.core.somaxconn = 4096
```

> **작업 시 지켜야 할 원칙.** 매개변수를 변경하기 **전에** 반드시 원래 값을 별도 파일에 기록해 두세요(`sysctl -n <key>`). 이 기록이 없으면 원래대로 되돌리기 위해 재부팅해야 하며, 운영 환경에서는 재부팅이 언제나 가능한 선택지가 아닙니다.

같은 머신에서 측정한 유용한 예외 사항이 하나 있습니다. 이 함정은 **다른 어떤 파일도** 해당 매개변수를 선언하지 않았을 때만 발생합니다. `kernel.pid_max`는 `/usr/lib/sysctl.d/50-pid-max.conf`에 선언되어 있으므로 우리가 만든 파일을 지우기만 해도 다음 `sysctl --system` 실행 시 `4194304`로 복원됩니다. 반면 `net.core.somaxconn`은 어느 파일에도 선언되어 있지 않아 아무것도 원래 값을 다시 써 주지 않습니다. 이를 빠르게 판별하는 습관은 다음과 같습니다.

```console
$ grep -rn somaxconn /etc/sysctl.d/ /usr/lib/sysctl.d/ /etc/sysctl.conf
$ echo $?
1
```

### 값이 sysctl.d에서 오지 않을 때

처음 겪으면 당황스러운 두 가지 동작을 미리 확인해 두면 좋습니다.

**알 수 없는 키는 `--system`에서 오류 없이 지나갑니다.** 이 커널에 존재하지 않는 매개변수를 파일에 넣어도 **아무 메시지 없이** 종료 코드 `0`을 반환합니다. `sysctl --system`이 내부적으로 오류 무시 옵션인 `-e`를 포함하기 때문입니다. 같은 파일을 개별 파일 읽기 옵션으로 다시 읽으면 오류가 표시됩니다.

```console
$ sudo sysctl -p /etc/sysctl.d/98-test.conf
net.core.somaxconn = 8192
sysctl: cannot stat /proc/sys/kernel/parametre_inexistant: No such file or directory
$ echo $?
1
```

따라서 설정 파일 검증을 `sysctl --system`에만 의존하지 말고, 파일을 작성한 뒤에는 반드시 `sysctl -p <file>`로 개별 파일을 다시 읽어 검증하세요.

**다른 도구가 값을 설정했을 수도 있습니다.** 이 VM에서 `vm.swappiness`는 `30`이지만 어떤 sysctl 파일에도 언급되어 있지 않습니다. AlmaLinux에서 기본으로 활성화된 `tuned`가 프로파일을 통해 이 값을 적용하고 있기 때문입니다.

```console
$ sysctl -n vm.swappiness
30
$ grep -rn swappiness /etc/sysctl.d/ /usr/lib/sysctl.d/ /etc/sysctl.conf
$ tuned-adm active
Current active profile: virtual-guest
$ grep -n swappiness /usr/lib/tuned/profiles/virtual-guest/tuned.conf
23:vm.swappiness = 30
```

부팅 시 `tuned`는 `systemd-sysctl`보다 **나중에** 실행됩니다. 따라서 `tuned`가 관리하는 매개변수에서는 `99-` 파일이 있더라도 `tuned`가 최종적으로 값을 덮어씁니다. 설정한 값이 계속 유지되지 않는다면 `/etc/sysctl.d/` 바깥도 함께 살펴보세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 조치 방법 |
|---|---|---|
| 재부팅 후 값이 이전으로 되돌아감 | 설정 파일 없이 `-w`로만 변경함 | `/etc/sysctl.d/`에 파일을 작성한 뒤 `sysctl --system` 실행 |
| 파일이 존재하는데도 값이 적용되지 않음 | 사전순으로 더 뒤인 파일이 값을 덮어씀 | `sysctl --system` 출력에서 순서를 확인하고 `99-`로 이름 변경 |
| 파일을 삭제했는데도 변경된 값이 그대로 남음 | 원래 값을 다시 설정해 주는 파일이 없음 | `sysctl -w <key>=<original value>` 실행 또는 재부팅 |
| 오류는 없지만 값이 전혀 바뀌지 않음 | 키 이름 오타를 `--system`이 무시함 | `sysctl -p <file>`로 해당 파일을 직접 검증 |
| `cannot stat /proc/sys/...` | 현재 커널에 존재하지 않는 매개변수 | `sysctl -a --pattern <pattern>`으로 정확한 이름 확인 |
| 부팅 직후에는 유지되다가 값이 바뀜 | `tuned`나 NetworkManager 같은 관리자가 나중에 덮어씀 | sysctl 파일을 쌓지 말고 해당 관리자 쪽에서 수정 |

구체적인 보안 강화(하드닝) 매개변수 값, 각 항목의 설정 근거, 그리고 서버 접속을 끊어 버릴 수 있는 네트워크 설정에 대한 내용은 상단에 링크된 연계 가이드가 기준 자료입니다. CIS 및 ANSSI 기준에 맞춘 전체 설정 목록을 자세히 다루고 있습니다.
