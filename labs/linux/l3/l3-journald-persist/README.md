# 실습 — 영구 journald 설정

## 핵심 복습

[**systemd 저널 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/systemd/journald/) (영문)

`systemd-journald`는 로그를 `/run/log/journal`(메모리 기반, 재부팅 시 소멸) 또는 `/var/log/journal`(디스크 기반)에 기록합니다. 어느 방식으로 동작할지는 journald 설정의 `Storage=` 지시어**와** 대상 디렉터리의 존재 여부에 따라 결정됩니다. `journalctl --list-boots`와 `journalctl -b -1`을 실행해 보면 현재 어느 상태인지 즉시 알 수 있습니다. 영구 저널이 없으면 머신은 현재 자신의 부팅 기록 딱 하나만 기억합니다.

## 개념 및 실습 강의

아래 측정 결과는 AlmaLinux 10.2(systemd 257) 실습 머신에서 `99-atelier.conf` 드롭인(drop-in) 파일과 시연용 크기 값(64 MiB, 16 MiB, 1주일)을 사용해 직접 확인한 것입니다. 실제 챌린지에서는 다른 설정 값을 요구합니다. 여기에서의 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 **무엇이 어떤 동작을 촉발하는지** 정확히 이해하는 것입니다.

### journald가 로그를 기록하는 위치와 확인 방법

몇 가지 명령어만으로 현재 저장 방식, 사용 중인 용량, 보관된 이력을 모두 파악할 수 있습니다.

```bash
ls -ld /run/log/journal /var/log/journal
journalctl --disk-usage
journalctl --list-boots
journalctl -b -1
```

```text
drwxr-sr-x+ 3 root systemd-journal 60 Jul 22 13:29 /run/log/journal
ls: cannot access '/var/log/journal': No such file or directory
Archived and active journals take up 12M in the file system.
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 8bad63d36f3c4974a4d73a72649a4d20 Wed 2026-07-22 13:29:55 UTC Wed 2026-07-22 15:30:58 UTC
Specifying boot ID or boot offset has no effect, no persistent journal was found.
```

목록에 표시되는 부팅은 단 하나뿐이며, 이전 부팅 로그를 요청하면 명확한 진단 메시지와 함께 실패합니다. 한편 journald는 부팅할 때마다 자신이 선택한 저장 방식을 로그에 직접 알리는데, 이 한 줄이 전체 실습에서 가장 유용한 정보입니다.

```bash
journalctl -u systemd-journald | tail -2
```

```text
systemd-journald[2085]: Journal started
systemd-journald[2085]: Runtime Journal (/run/log/journal/0848e893...) is 2.3M, max 18.9M, 16.6M free.
```

`Runtime Journal`은 메모리 저장, `System Journal`은 디스크 저장을 뜻합니다. 이보다 더 직접적으로 상태를 알려 주는 명령어는 없습니다.

### 재부팅으로 영속성 검증

로그가 실제로 사라지는 모습을 직접 확인해야 이후 강의 내용이 와닿습니다. 표시용 로그를 하나 남기고 재부팅한 뒤 다시 찾아보겠습니다.

```bash
logger -t atelier "REPERE-AVANT-REBOOT"     # Jul 22 15:30:58 atelier[22856]: REPERE-AVANT-REBOOT
sudo systemctl reboot
```

휘발성 저널을 사용하는 이 머신에서 재부팅한 뒤 확인해 보면 다음과 같습니다.

```text
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 23936a39b031438a85852d0580cb2752 Wed 2026-07-22 15:31:07 UTC Wed 2026-07-22 15:31:18 UTC
```

```bash
journalctl -t atelier      # -- No entries --
journalctl --disk-usage    # Archived and active journals take up 3M in the file system.
```

남겨 둔 로그는 사라졌고, 부팅 ID는 바뀌었으며, 사용량도 초기 수준으로 줄어들었습니다. 밤사이에 서버가 스스로 재부팅된 뒤 아침에 출근해 보니 장애 원인이 흔적도 없이 사라져 있는 상황이 바로 이것입니다.

### 영구 저장을 결정하는 요소: 세 가지 값과 하나의 디렉터리

AlmaLinux 10에서는 `/etc/systemd/journald.conf` 파일이 **존재하지 않습니다**. 패키지가 제공하는 기본 파일은 `/usr/lib/systemd/journald.conf`에 있으며, 기본값을 설명하는 주석 처리된 항목만 들어 있습니다.

```bash
ls /etc/systemd/journald.conf
grep -E '^#(Storage|SystemMaxUse|SystemKeepFree)' /usr/lib/systemd/journald.conf
```

```text
ls: cannot access '/etc/systemd/journald.conf': No such file or directory
#Storage=auto
#SystemMaxUse=
#SystemKeepFree=
```

따라서 기존 파일을 수정하는 대신 `/etc/systemd/journald.conf.d/` 아래에 드롭인(drop-in) 파일을 추가해 기본 설정 위에 덮어씌웁니다. 다음 표는 머신에서 직접 측정한 `Storage=` 각 값의 동작을 정리한 것입니다.

| `Storage=` | 관찰된 동작 |
|---|---|
| `volatile` | **심지어 `/var/log/journal`이 존재하고 파일이 들어 있어도** `Runtime Journal (/run/...)` 사용 |
| `auto` (기본값) | `/var/log/journal`이 존재할 때만 디스크에 저장(**필요충분조건**); journald가 디렉터리를 직접 생성하지 않음 |
| `persistent` | flush 시점에 journald가 `/var/log/journal`을 직접 생성함(단순 서비스 재시작 시에는 생성하지 않음). 단, 배포판 표준 권한으로 생성되지 않음(아래 설명 참고) |

첫 번째 결론은 `auto` 기본값에서는 디렉터리만 만들어 주어도 별도 지시어 없이 영구 저장이 작동한다는 점입니다. 두 번째 결론은 모두가 습관적으로 복사해 쓰는 다음 명령어에 관한 것입니다.

```bash
sudo systemd-tmpfiles --create --prefix /var/log/journal
echo "rc=$?" ; ls -ld /var/log/journal
```

```text
rc=0
ls: cannot access '/var/log/journal': No such file or directory
```

`systemd-tmpfiles`는 **이 디렉터리를 생성하지 않습니다.** 명령어가 성공으로 끝나면서도 아무것도 하지 않는데, 해당 규칙이 `d`(생성)가 아니라 `z`(권한 조정)로 정의되어 있기 때문입니다.

```bash
grep 'var/log/journal' /usr/lib/tmpfiles.d/systemd.conf
```

```text
z /var/log/journal 2755 root systemd-journal - -
a+ /var/log/journal - - - - d:group:adm:r-x,d:group:wheel:r-x,group:adm:r-x,group:wheel:r-x
```

이 명령어의 역할은 디렉터리를 새로 만드는 것이 아니라 이미 존재하는 디렉터리의 권한을 **올바르게 보정**하는 것입니다. 반대로 일반 `mkdir`만 실행하면 필요한 속성이 갖춰지지 않습니다.

```bash
sudo mkdir -p /var/log/journal && ls -ld /var/log/journal
sudo systemd-tmpfiles --create --prefix /var/log/journal && ls -ld /var/log/journal
```

```text
drwxr-xr-x. 2 root root            6 Jul 22 15:31 /var/log/journal
drwxr-sr-x+ 2 root systemd-journal 6 Jul 22 15:31 /var/log/journal
```

명령어 한 번으로 세 가지가 바뀝니다. 그룹이 `systemd-journal`로 변경되고, **set-GID** 비트(그룹 권한의 `s`, 모드 `2755`, 내부에 생성되는 모든 파일이 이 그룹을 상속하도록 함)가 설정되며, 맨 끝의 `+`는 `adm`과 `wheel` 그룹에 읽기 권한을 부여하는 ACL이 적용되었음을 나타냅니다.

이는 단순한 형식상의 차이가 아닙니다. 위 그룹 중 어디에도 속하지 않은 사용자가 `journalctl`을 실행하면 다음과 같은 안내가 출력됩니다.

```text
Users in groups 'adm', 'systemd-journal', 'wheel' can see all messages.
No journal files were opened due to insufficient permissions.
```

journald가 디렉터리를 스스로 만들었을 때는 상태가 더 좋지 않습니다. 디렉터리는 `drwxr-xr-x. 3 root root`, 파일은 `-rw-r----- root root` 권한으로 생성되어 set-GID도, `systemd-journal` 그룹도, ACL도 전혀 붙지 않습니다. 따라서 디렉터리를 어떤 방식으로 만들었든 그 뒤에 반드시 `systemd-tmpfiles --create`를 실행하고, `ls -ld` 출력에 `s`와 `+`가 모두 보이는지 확인하는 습관을 들이세요.

이제 이 실습에서 가장 직관에 반하는 측정 결과가 남았습니다. 디렉터리를 만들고, 권한을 보정하고, 서비스까지 재시작했습니다.

```bash
sudo systemctl restart systemd-journald
sudo find /var/log/journal -type f | wc -l
journalctl -u systemd-journald -n 1
```

```text
0
systemd-journald[2085]: Runtime Journal (/run/log/journal/0848e893...) is 2.3M, max 18.9M, 16.6M free.
```

파일은 0개이고 journald는 여전히 메모리에 기록하고 있습니다. 디스크로의 전환을 실제로 일으키는 것은 명시적인 flush 요청입니다.

```text
# sudo journalctl --flush
systemd-journald[2085]: Received client request to flush runtime journal.
systemd-journald[2085]: Time spent on flushing to /var/log/journal/0848e893... is 3.327ms for 56 entries.
systemd-journald[2085]: System Journal (/var/log/journal/0848e893...) is 8M, max 894.9M, 886.8M free.
```

`Runtime Journal`이 `System Journal`로 바뀌면서 전환이 완료되었습니다. 다음 부팅부터는 `/var`가 마운트된 뒤 `systemd-journal-flush.service` 유닛이 이 flush 작업을 자동으로 수행합니다. 수동으로 실행해야 하는 경우는 이미 부팅된 머신에서 영구 저장을 처음 활성화할 때뿐입니다.

두 번째 재부팅을 마치고 나면 드디어 기대했던 결과가 나타납니다. 두 개의 부팅 이력이 표시되고, 이전 부팅에서 남긴 표시용 로그도 그대로 살아 있습니다.

```text
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
 -1 23936a39b031438a85852d0580cb2752 Wed 2026-07-22 15:31:07 UTC Wed 2026-07-22 15:32:05 UTC
  0 a6570b953d054a07a38240da3092b148 Wed 2026-07-22 15:32:08 UTC Wed 2026-07-22 15:32:17 UTC
# journalctl -b -1 -t atelier
Jul 22 15:32:03 atelier atelier[1376]: REPERE-AVANT-REBOOT-2
```

트러블슈팅할 때 알아 두면 유용한 세부 사항이 있습니다. `journalctl`은 두 위치를 **모두 읽습니다**. `Storage=volatile`로 되돌린 뒤에도 `/var/log/journal`에 남아 있는 예전 파일은 계속 읽을 수 있으며 `--list-boots`에도 그대로 표시되지만, journald는 더 이상 그곳에 새 로그를 쓰지 않습니다. 따라서 `--list-boots` 결과만 보고 영구 저장이 활성화되어 있다고 단정하지 말고, 반드시 서비스 로그의 `Journal started` 줄을 확인하세요.

### 자주 건너뛰는 부분: 용량 제한 설정

용량 제한 없는 영구 저널은 언젠가 터질 운영 장애를 예약해 두는 것과 같습니다. 이때 "System"이 무엇을 뜻하는지 모르면 지시어를 잘못 이해하기 쉽습니다. 매뉴얼(`man journald.conf`)은 이를 명확히 정의하고 있습니다.

> `System` 접두사가 붙은 옵션은 영구 파일 시스템, 구체적으로는 `/var/log/journal`에 저장되는 저널 파일에 적용됩니다. `Runtime` 접두사가 붙은 옵션은 휘발성 메모리 파일 시스템, 구체적으로는 `/run/log/journal`에 저장되는 저널 파일에 적용됩니다.

즉 시스템 서비스와 사용자 서비스를 구분하는 이름이 아닙니다. 디스크에 기록되기만 하면 사용자 저널도 마찬가지로 `SystemMaxUse`의 제한을 받습니다.

별도 설정이 없으면 journald는 시작 시 계산된 기본 상한인 **파일 시스템 용량의 10%를** 표시합니다(여기서는 8.8 GiB 루트 기준으로 894.9 MiB). 이 값은 드롭인(drop-in) 파일 하나로 변경할 수 있습니다.

```bash
sudo mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=64M\nSystemMaxFileSize=16M\nSystemKeepFree=1G\nMaxRetentionSec=1week\n' \
  | sudo tee /etc/systemd/journald.conf.d/99-atelier.conf
sudo systemctl restart systemd-journald
journalctl -u systemd-journald -n 1
# System Journal (/var/log/journal/0848e893...) is 16M, max 64M, 48M free.
```

| 지시어 | 제한 대상 |
|---|---|
| `SystemMaxUse` | 디스크에 저장되는 모든 저널 파일의 총 크기 |
| `SystemKeepFree` | 파일 시스템에서 journald가 침범하지 않고 남겨 두어야 할 최소 여유 공간 |
| `SystemMaxFileSize` | 로테이션 전 개별 저널 파일의 크기(정리 단위의 세밀도 결정) |
| `MaxRetentionSec` | 보관(archived) 파일이 삭제되기까지의 보존 기간 |

함정이 숨어 있는 지시어는 `SystemKeepFree`입니다. 실제로 적용되는 상한은 **두 조건 중 더 엄격한 쪽**이기 때문입니다. 전체 8.8 GiB 중 7.7 GiB가 비어 있는 이 머신에서 `SystemKeepFree`를 `7880M`으로 높여 보겠습니다.

```text
System Journal (/var/log/journal/0848e893...) is 16M, max 16M, 0B free.
```

설정 파일에는 여전히 `SystemMaxUse=64M`이 적혀 있지만, 실제 적용 상한은 16 MiB로 줄어들었고 더 이상 기록할 여유가 0B가 되었습니다. 이 값을 잘못 잡으면 디스크가 가득 차는 대신, 보관하고 있다고 믿었던 로그 이력이 조용히 사라져 버립니다. 설정 파일 내용만 믿지 말고, 변경 후마다 `System Journal` 로그 줄을 다시 읽어 확인해야 하는 이유가 여기에 있습니다.

한편 수동 정리는 즉시 적용됩니다.

```bash
journalctl --disk-usage          # Archived and active journals take up 40.1M
sudo journalctl --vacuum-size=24M
```

```text
Deleted archived journal /var/log/journal/0848e893.../system@cfb8915f...journal (3.7M).
Deleted archived journal /var/log/journal/0848e893.../user-1001@cfb8915f...journal (8.2M).
[...]
Vacuuming done, freed 24.1M of archived journals from /var/log/journal/0848e893...
# journalctl --disk-usage : Archived and active journals take up 16M
```

알아 두어야 할 두 가지 한계가 있습니다. 첫째, `--vacuum-size`와 `--vacuum-time`은 **보관(archived)** 파일만 삭제하고 현재 활성(active) 파일은 건드리지 않으므로, 요청한 목표 용량까지 항상 줄어들지는 않습니다. 더 줄이려면 먼저 `sudo journalctl --rotate`로 강제 로테이션을 실행해야 합니다. 둘째, 무엇보다 지나치게 넓게 정리하면 영구 저장을 켜 둔 목적인 과거 이력 자체가 지워집니다. 실제로 `--rotate` 뒤에 `--vacuum-size=8M`을 실행하자 `--list-boots`에는 첫날처럼 부팅 기록 하나만 남게 되었습니다.

### 설정 검증: 적용 전과 적용 후

사전 유효성 검사 도구는 **존재하지 않습니다**. `systemd-analyze cat-config systemd/journald.conf`는 설정 파일들을 단순히 합쳐서 보여 줄 뿐, 존재하지 않는 지시어(`Compresss=yes`)를 넣어도 아무 경고 없이 그대로 출력하고 종료 코드 0을 반환합니다. 무중단 리로드도 지원되지 않습니다.

```bash
sudo systemctl reload systemd-journald
# Failed to reload systemd-journald.service: Job type reload is not applicable for unit systemd-journald.service.
```

따라서 유일하게 믿을 수 있는 검증은 **서비스를 재시작할 때** 이루어지며, 결과도 오직 저널에만 나타납니다. 오타가 있어도 서비스는 그대로 시작되고 `systemctl restart`는 0을 반환하며 터미널에는 아무것도 출력되지 않습니다.

```bash
sudo systemctl restart systemd-journald && journalctl -u systemd-journald -n 5
```

```text
systemd-journald[2021]: .../99-atelier.conf:4: Unknown key 'Compresss' in section [Journal], ignoring.
systemd-journald[1252]: .../99-atelier.conf:2: Failed to parse Storage=persistant, ignoring: Invalid argument
```

첫 번째 메시지는 알 수 없는 키를, 두 번째 메시지는 올바른 키에 잘못된 값이 들어갔음을 알립니다. 두 경우 모두 해당 줄은 **무시**되고 기본값이 적용됩니다. 결국 오타는 겉으로 드러나지 않고, 그저 한 번도 적용되지 않은 설정으로 남아 버립니다. 그러므로 서비스를 재시작한 뒤에는 항상 오류 메시지 유무와 뒤이어 나오는 `Journal started` 줄을 한 쌍으로 함께 확인하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `journalctl -b -1` 실행 시 `no persistent journal was found` 출력 | 저널이 메모리에만 저장 중이며 디스크 디렉터리가 없음 |
| `/var/log/journal`을 만들었는데 journald가 여전히 `Runtime Journal`을 출력함 | flush를 실행하지 않았거나 `Storage=volatile`이 전환을 막고 있음 |
| 디렉터리를 만들고 서비스를 재시작했는데 안에 파일이 없음 | `restart`만으로는 전환되지 않으므로 `journalctl --flush` 실행 필요 |
| `systemd-tmpfiles --create`가 종료 코드 0으로 끝나는데 아무것도 생성되지 않음 | 규칙이 `z`(권한 조정)이므로 디렉터리가 미리 존재해야 함 |
| `No journal files were opened due to insufficient permissions` | 사용자가 `adm`, `systemd-journal`, `wheel` 그룹 중 어디에도 속하지 않음 |
| `ls -ld /var/log/journal` 출력에 `s`와 `+`가 없음 | 수동 또는 journald가 직접 생성한 상태이므로 `systemd-tmpfiles --create` 재실행 필요 |
| 지시어가 효과가 없는데 화면에 오류도 안 보임 | 키 또는 값이 무시된 상태이므로 재시작 후 `journalctl -u systemd-journald` 확인 필요 |
| 실제 상한이 `SystemMaxUse`보다 훨씬 낮게 잡힘 | `SystemKeepFree`가 더 엄격하게 작용 중이므로 `System Journal` 줄 확인 필요 |
| `--vacuum-size`가 목표 용량까지 줄이지 못함 | 보관 파일만 삭제되므로 먼저 `journalctl --rotate` 실행 필요 |
| 휘발성 저널인데 `--list-boots`에 과거 이력이 표시됨 | `journalctl`이 `/var/log/journal`에 남아 있는 이전 파일도 함께 읽기 때문 |

휘발성 상태로 되돌리고 처음부터 다시 시작하려면 다음 명령어를 실행합니다.

```bash
sudo rm -rf /etc/systemd/journald.conf.d /var/log/journal
sudo systemctl restart systemd-journald
journalctl -u systemd-journald -n 1   # 다시 "Runtime Journal"이 출력되어야 함
```
