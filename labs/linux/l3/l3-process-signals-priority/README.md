# 실습 — Nice로 프로세스 우선순위 제어

## 핵심 복습

[**프로세스 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/operate/processes/) (영문)

nice 값은 `-20`(최고 우선순위)부터 `19`(최저 우선순위)까지 지정할 수 있습니다. `nice -n N cmd`는 지정한 우선순위로 프로세스를 시작하고, `renice N -p PID`는 실행 중인 프로세스의 우선순위를 변경합니다. 서비스의 경우 유닛 파일(또는 `systemctl edit`으로 생성한 드롭인(drop-in))에 `Nice=`를 선언하면 설정이 영구적으로 유지됩니다. `kill -TERM/-HUP/-9` 같은 시그널로 실행 중인 프로세스를 제어하며, `ps -o ni -p <pid>`로 현재 nice 값을 확인할 수 있습니다.

## 개념 및 실습 강의

아래 예제에서는 직접 생성한 시연용 프로세스와 `atelier-veille`라는 서비스를 대상으로 실습을 진행합니다. 실제 챌린지에서는 다른 서비스와 다른 우선순위 값을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 검증 절차를 익히는 것입니다. 아래의 모든 출력 결과는 **단일 코어** 환경의 AlmaLinux VM에서 직접 실행해 얻은 것입니다.

### 시그널은 메시지: 프로세스가 직접 응답하는 원리

`kill`이라는 이름은 다소 오해의 소지가 있습니다. 이 명령어는 프로세스를 무조건 종료하는 것이 아니라 **시그널을 전송**하며, 그 시그널을 어떻게 처리할지는 프로세스가 결정합니다. 이를 직접 확인하려면 기본 동작에 따르는 대신 시그널 핸들러(`trap`)를 등록한 프로세스가 필요합니다.

```bash
mkdir -p ~/atelier-signaux
cat > ~/atelier-signaux/veilleur-atelier.sh <<'EOF'
#!/bin/bash
journal=/tmp/veilleur-atelier.log
trap 'echo "$(date +%T) TERM recu : je range et je sors" >> $journal; exit 0' TERM
trap 'echo "$(date +%T) HUP recu : je relis ma configuration" >> $journal' HUP
echo "$(date +%T) demarrage, PID $$" >> $journal
while true; do sleep 1; done
EOF
chmod +x ~/atelier-signaux/veilleur-atelier.sh
```

이 스크립트를 백그라운드로 실행하고, 항상 마지막 백그라운드 프로세스의 PID를 담고 있는 `$!` 값을 저장합니다.

```bash
~/atelier-signaux/veilleur-atelier.sh &
pid=$!
kill -HUP "$pid"; sleep 2; cat /tmp/veilleur-atelier.log
```

```text
15:33:01 demarrage, PID 21717
15:33:03 HUP recu : je relis ma configuration
```

`SIGHUP`은 프로세스를 종료하지 않았습니다. 등록해 둔 핸들러가 실행되어 설정을 다시 읽겠다는 로그를 남긴 뒤 루프가 계속 이어집니다. 이것이 바로 "서비스를 재시작하지 않고 설정만 다시 불러오기" 기능의 기반이 되는 메커니즘입니다. `ps -o pid,stat,comm -p "$pid"`로 프로세스가 살아 있음을 확인할 수 있으며, 이때 명령어 이름은 15자로 잘려 표시됩니다(`veilleur-atelie`는 오타가 아닙니다).

이제 스크립트가 깔끔하게 종료하기 위해 가로채도록 설정한 `SIGTERM`을 보내 보겠습니다.

```bash
kill -TERM "$pid"; sleep 2; cat /tmp/veilleur-atelier.log
ps -o pid,stat,comm -p "$pid" || echo "(ps ne trouve plus rien)"
```

```text
15:33:03 HUP recu : je relis ma configuration
15:33:05 TERM recu : je range et je sors
    PID STAT COMMAND
(ps ne trouve plus rien)
```

감시 스크립트를 다시 실행하고 이번에는 `SIGKILL`을 보내 보겠습니다. 프로세스는 즉시 사라지지만 로그에는 아무런 줄도 추가되지 않습니다.

```text
--- kill -KILL 21759
--- log contents:
15:33:15 demarrage, PID 21759
--- process still there? (gone)
```

이것이 시그널에서 가장 근본적인 차이점입니다. `-TERM`을 보내면 프로세스가 시그널을 **직접 수신**해 열린 파일을 닫고 버퍼를 비우며 잠금 파일을 제거할 수 있습니다. 반면 `-KILL`은 커널이 프로세스를 즉시 제거하므로 어떠한 `trap` 핸들러도 실행되지 않습니다. 따라서 먼저 `TERM`을 보내고 잠시 기다린 뒤, 반응이 없을 때만 `KILL`을 사용하는 것이 원칙입니다. `man 7 signal` 매뉴얼에도 다음과 같이 명시되어 있습니다.

```text
The signals SIGKILL and SIGSTOP cannot be caught, blocked, or ignored.
```

시그널에 대해 마지막으로 기억해야 할 점이 있습니다. **이름은 이식성이 있지만 번호는 그렇지 않습니다.** `kill -l`을 실행하면 현재 머신의 시그널 목록을 보여 주며 양방향 변환도 지원합니다(`kill -l TERM`은 `15`를, `kill -l 9`는 `KILL`을 반환합니다).

```text
 1) SIGHUP	 2) SIGINT	 3) SIGQUIT	 4) SIGILL	 5) SIGTRAP
 6) SIGABRT	 7) SIGBUS	 8) SIGFPE	 9) SIGKILL	10) SIGUSR1
11) SIGSEGV	12) SIGUSR2	13) SIGPIPE	14) SIGALRM	15) SIGTERM
```

이 번호들은 **현재 아키텍처 기준**으로만 유효합니다. `man 7 signal` 표의 일부를 발췌하면, 각 열은 순서대로 x86/ARM, Alpha/SPARC, MIPS, PARISC를 나타냅니다.

```text
SIGKILL          9           9       9       9
SIGUSR1         10          30      16      16
SIGTERM         15          15      15      15
```

`SIGUSR1`은 여기서는 10번이지만 Alpha에서는 30번, MIPS에서는 16번입니다. 따라서 `kill -1` 대신 `kill -HUP`처럼 작성하세요. 시그널 이름은 어느 아키텍처에서나 항상 같은 시그널을 가리킵니다.

### 프로세스의 상태와 직접 만들어 보기

`ps`는 `STAT` 열에 프로세스 상태를 요약해 보여 줍니다. `R`은 실행 중(running), `S`는 인터럽트 가능한 대기(interruptible sleep), `T`는 정지(stopped), `Z`는 좀비(zombie), `D`는 인터럽트 불가능한 I/O 대기(uninterruptible I/O) 상태를 뜻합니다. 이 중 두 가지 상태는 손쉽게 직접 만들어 볼 수 있습니다.

먼저 `SIGSTOP`과 `SIGCONT`를 이용해 정지된 프로세스를 만들어 보겠습니다.

```bash
sleep 120 & p=$!
kill -STOP "$p"; sleep 1; ps -o pid,stat,comm -p "$p"
kill -CONT "$p"; sleep 1; ps -o pid,stat,comm -p "$p"
```

```text
-- after kill -STOP
  22497 T    sleep
-- after kill -CONT
  22497 S    sleep
```

이번에는 자식 프로세스가 종료되었는데 부모 프로세스가 이를 회수(reap)하지 않는 상황을 만들어 좀비 프로세스를 생성해 보겠습니다.

```bash
bash -c 'sleep 1 & exec sleep 60' & z=$!
sleep 3; ps -o pid,ppid,stat,comm --ppid "$z"
```

```text
    PID    PPID STAT COMMAND
  22521   22506 Z    sleep
```

좀비 프로세스는 CPU도 메모리도 소비하지 않습니다. 남아 있는 것은 부모 프로세스가 아직 읽어 가지 않은 종료 코드뿐입니다. 따라서 죽일 대상 자체가 없으며, 좀비에 `kill`을 보내도 아무 일이 일어나지 않습니다. 조치를 취해야 할 대상은 **부모 프로세스**입니다. PID 22506에 `kill -TERM`을 보내면 두 프로세스가 모두 사라지며, `systemd`가 고아 프로세스를 인수해 회수합니다.

반면 `D` 상태는 인위적으로 깔끔하게 재현하기 어렵습니다. 응답이 돌아오지 않는 I/O(고장 난 디스크, 연결이 끊긴 네트워크 마운트 등)가 발생해야 합니다. 이 상태는 `kill -9`조차 효과가 없는 유일한 상태입니다. 커널이 장치 응답을 기다리는 동안에는 프로세스를 중단할 수 없기 때문입니다. 오래 지속되는 `D` 상태는 프로세스 문제가 아니라 하드웨어나 네트워크 장애의 징후입니다.

### `nice`와 `renice`: 우선순위 지정과 실행 중 변경

`nice -n N command`는 프로세스 **실행 시점**에 우선순위를 지정하고, `renice -n N -p PID`는 **실행 도중**에 우선순위를 변경합니다. 일반 사용자는 자신의 프로세스 우선순위를 낮출 수만 있으며, 다시 높일 수는 없습니다.

```bash
sleep 300 & p=$!
renice -n 12 -p "$p"
renice -n 5 -p "$p"; echo "code retour = $?"
sudo renice -n 5 -p "$p"
```

```text
22089 (process ID) old priority 0, new priority 12
renice: failed to set priority for 22089 (process ID): Permission denied
code retour = 1
22089 (process ID) old priority 12, new priority 5
```

실행 시점에도 같은 규칙이 적용됩니다. 일반 사용자가 `nice -n -5 sleep 2`를 실행하면 `nice: cannot set niceness: Permission denied` 오류를 출력하지만 명령어 자체는 nice 0으로 그대로 실행됩니다. 이 상한선은 `ulimit -e` 값으로 결정되며, 이 머신의 일반 계정에서는 `0`입니다. 실무적으로 기억할 점은 `sudo` 없이는 우선순위를 낮추는 것이 되돌릴 수 없는 일방통행이라는 사실입니다.

여기에 더해 처음 보는 사람들을 헷갈리게 하는 열이 하나 더 있습니다. 바로 `NI` 옆에 표시되는 `PRI` 열입니다.

```bash
for n in 0 5 19; do nice -n $n sleep 60 & done
sudo nice -n -5 sleep 60 &
ps -o pid,ni,pri,stat,comm -C sleep
```

```text
    PID  NI PRI STAT COMMAND
  22601   0  19 S    sleep
  22602   5  14 SN   sleep
  22603  19   0 SN   sleep
  22607  -5  24 S<   sleep
```

`ps` 출력에서 `PRI`는 `19 - NI` 값과 같습니다. 즉 `NI`가 낮아질수록 `PRI`는 올라갑니다. 두 열은 같은 우선순위를 서로 반대 방향으로 표현할 뿐이며, 관리자가 직접 설정하는 값은 `NI`입니다. 참고로 `STAT` 열의 보조 플래그도 함께 눈여겨보세요. `N`은 낮은 우선순위, `<`는 높은 우선순위를 의미합니다.

### 경합 상황에서만 드러나는 우선순위

유휴 상태의 머신에서는 nice 값을 바꿔도 눈에 띄는 변화가 **전혀** 없습니다. 중재해야 할 대기열 자체가 없기 때문입니다. 가능한 가장 낮은 우선순위로 혼자 실행되는 연산 루프도 프로세서 자원을 온전히 차지합니다.

```text
--- alone on the machine, at nice 19, for 5 s:
    PID  NI PRI STAT     TIME COMMAND
  22061  19   0 RN   00:00:04 boucle-atelier.
```

nice 19 상태에서도 실제 경과 시간 5초 중 4초의 CPU 시간을 확보했습니다. nice의 효과를 관찰하려면 코어 수보다 실행 가능한 프로세스가 더 많아야 합니다. `nproc`로 코어 수를 확인할 수 있으며, 이 머신에서는 `1`이므로 루프 두 개면 충분합니다.

```bash
cat > ~/atelier-signaux/boucle-atelier.sh <<'EOF'
#!/bin/bash
while :; do :; done
EOF
chmod +x ~/atelier-signaux/boucle-atelier.sh
nice -n 0  ~/atelier-signaux/boucle-atelier.sh & a=$!
nice -n 19 ~/atelier-signaux/boucle-atelier.sh & b=$!
sleep 10
ps -o pid,ni,pri,stat,time,comm -p "$a" -p "$b"
kill -TERM "$a" "$b"
```

```text
    PID  NI PRI STAT     TIME COMMAND
  22030   0  19 R    00:00:09 boucle-atelier.
  22031  19   0 RN   00:00:00 boucle-atelier.
```

CPU 시간 9초 대 0초로 표시됩니다. nice 값의 격차가 최대치에 가깝기 때문에 배분 차이도 극명하게 벌어집니다. 정확한 수치는 테스트 시점의 부하에 따라 달라지며 VM은 호스트와 프로세서를 공유하므로, 이 수치를 그대로 인용하기보다 직접 다시 측정해 보세요. 그리고 **항상 이 루프들을 종료하세요**. 스스로 멈추지 않으며, 확인에는 몇 초면 충분합니다.

### CPU 우선순위와 I/O 우선순위의 차이

`nice`는 **CPU 시간**을 중재합니다. 따라서 CPU는 거의 쓰지 않고 디스크만 포화시키는 백업 작업은 `nice` 값을 아무리 높여도 진정되지 않습니다. I/O에 대응하는 도구는 `ionice`이며, 별도의 스케줄링 클래스를 가집니다.

```text
 -c, --class <class>    name or number of scheduling class,
                          0: none, 1: realtime, 2: best-effort, 3: idle
 -n, --classdata <num>  priority (0..7) in the specified scheduling class,
                          only for the realtime and best-effort classes
```

지정한 클래스는 커널에 정상적으로 기록됩니다. `ionice -c 3 sleep 30 &`를 실행한 뒤 `ionice -p $!`를 조회하면 `idle`이 반환됩니다.

반면 **실제로 의존하기 전에 사용하는 스토리지 환경에서 효과가 나타나는지 반드시 확인하세요**. 이 VM에서 `oflag=direct` 옵션으로 800 MiB 쓰기 작업 두 개를 동시에 실행하되 하나는 `best-effort`, 다른 하나는 `idle`로 지정해 측정한 결과 처리량 편차가 매우 컸습니다. 게다가 **둘 다** `best-effort`로 실행한 대조군 테스트에서도 똑같은 편차가 나타났습니다.

```text
essai   A[-c 2 -n 0] :  2.0 GB/s   B[-c 3]      :  1.5 GB/s
temoin  A[-c 2 -n 0] :  876 MB/s   B[-c 2 -n 0] :  2.2 GB/s
```

대조군 결과가 측정의 유효성을 무효화합니다. 호스트 캐시가 받쳐 주는 virtio 디스크와 `mq-deadline` 스케줄러(`cat /sys/block/vda/queue/scheduler`) 조합에서는 `idle` 클래스가 무언가를 실제로 늦춘다고 단정할 수 없습니다. CPU와 I/O 우선순위가 별개라는 원칙 자체는 분명히 기억하되, 결론을 내리기 전에 반드시 자신의 스토리지 환경에서 직접 측정하세요.

### 서비스의 우선순위를 영구적으로 유지하기

서비스 프로세스에 직접 실행한 `renice`는 서비스가 한 번만 재시작되어도 사라집니다.

```bash
sudo renice -n 3 -p "$(systemctl show -p MainPID --value atelier-veille)"
sudo systemctl restart atelier-veille
ps -o pid,ni,comm -p "$(systemctl show -p MainPID --value atelier-veille)"
```

```text
22768 (process ID) old priority 15, new priority 3
--- service restart
  22803  15 sleep
```

영구적인 우선순위 값은 유닛에 선언해야 하며, 원본 유닛 파일을 건드리지 않고 유지하려면 `systemctl edit <service>`로 생성하는 드롭인(drop-in)을 사용하는 것이 좋습니다.

```bash
sudo systemctl edit atelier-veille     # [Service] 섹션과 Nice=15 추가
sudo systemctl daemon-reload
sudo systemctl restart atelier-veille
```

`systemctl cat`을 실행하면 systemd가 실제로 조합한 전체 구성을 확인할 수 있습니다.

```text
# /etc/systemd/system/atelier-veille.service.d/priorite.conf
[Service]
Nice=15
```

여기서 꼭 전체 흐름을 눈으로 확인해 두어야 할 함정이 있습니다. `daemon-reload`만 실행한 직후에는 설정 조회 결과에 새 값이 표시되지만, 정작 실행 중인 프로세스의 우선순위는 바뀌지 않은 상태입니다.

```text
--- daemon-reload alone:
Nice=15                      <- systemctl show -p Nice
  22685   0 sleep            <- ps -o ni on the MainPID
```

프로세스가 새 우선순위를 부여받아 시작되게 하려면 반드시 서비스를 **재시작**해야 합니다.

```text
--- after restart:
MainPID=22768
  22768  15   4 sleep        <- NI=15, PRI=4
```

따라서 설정 확인과 실제 상태 확인, 이 두 가지를 항상 함께 점검하는 습관을 들이세요.

```bash
systemctl show -p Nice <service>
ps -o ni= -p "$(systemctl show -p MainPID --value <service>)"
```

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 | 조치 방법 |
|---|---|---|
| `systemctl show -p Nice`는 올바른 값을 보이지만 `ps -o ni`는 다름 | 프로세스가 여전히 이전 우선순위로 실행 중 | `systemctl restart` 실행(우선순위는 프로세스 시작 시점에 적용됨) |
| 드롭인(drop-in)을 작성했지만 `systemctl cat`에 나타나지 않음 | `daemon-reload`를 실행하지 않았거나 파일이 `<service>.service.d/` 디렉터리 밖에 있음 | `sudo systemctl daemon-reload` 실행 후 `systemctl cat`으로 재확인 |
| `renice: failed to set priority ... Permission denied` | 일반 계정은 프로세스 우선순위를 다시 높일 수 없음 | `sudo`를 사용하거나 프로세스를 재시작 |
| `kill -TERM`이 아무 효과가 없음 | 프로세스가 `SIGTERM`을 가로채 정리 중이거나 `D` 상태에 있음 | 몇 초 기다린 뒤 `kill -KILL` 전송. 상태가 `D`라면 디스크나 네트워크 마운트 점검 |
| `MainPID`가 `0`으로 표시됨 | 서비스가 활성 상태가 아님 | 우선순위를 다루기 전에 `systemctl status <service>`와 로그 확인 |
| 서로 다른 nice 값을 준 두 프로세스가 똑같이 진행됨 | 자원 경합이 없음(실행 가능한 프로세스 수가 코어 수보다 적음) | 최소 `nproc` + 1개의 활성 프로세스로 부하를 준 상태에서 비교 |
| `pkill pattern`을 실행했더니 현재 세션이 종료됨 | 현재 셸의 명령줄에도 해당 패턴이 포함되어 있음 | PID로 직접 지정하거나 실행 명령어 자체에 포함되지 않는 패턴 선택 |
