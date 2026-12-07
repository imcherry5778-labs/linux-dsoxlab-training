# 실습 — chrony로 시스템 시계 동기화

## 핵심 복습

[**chrony 시간 동기화 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/chrony/) (영문)

`chronyd`는 RHEL 계열 시스템의 NTP 클라이언트입니다. `timedatectl`은 시간대를 확인·설정하고(`set-timezone`) 네트워크 시간 동기화를 켜거나 끕니다(`set-ntp`). 서비스가 재부팅 후에도 다시 시작되려면 반드시 `enabled` 상태여야 하며, 현재 실행 중이라는 사실만으로는 충분하지 않습니다.

## 개념 및 실습 강의

아래 예제에서는 실습용 머신의 시간대를 `Indian/Reunion`으로 설정하고 `time.google.com` 시간 소스를 추가합니다. 실제 챌린지에서는 다른 시간대를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 설정 방법과 출력 읽는 법을 익히는 것입니다. 여기에 실린 모든 출력 결과는 `chrony 4.8`이 설치된 AlmaLinux 10에서 직접 얻은 것입니다.

### 두 개의 시계와 하나의 표시 규칙

머신에는 시계가 하나가 아니라 두 개 있으며, 여기에 시각을 표시하는 규칙이 더해집니다. 인자 없이 `timedatectl`을 실행하면 이 전체 구성을 한눈에 볼 수 있습니다.

```bash
timedatectl
```

```text
               Local time: Wed 2026-07-22 15:52:47 UTC
           Universal time: Wed 2026-07-22 15:52:47 UTC
                 RTC time: Wed 2026-07-22 15:52:47
                Time zone: UTC (UTC, +0000)
System clock synchronized: yes
              NTP service: active
          RTC in local TZ: no
```

- **Local time**과 **Universal time**은 동일한 시스템 시계가 가리키는 같은 순간을 두 번 표시한 것입니다. 하나는 설정된 시간대 기준이고, 다른 하나는 UTC 기준입니다.
- **RTC time**은 메인보드에 탑재된 하드웨어 시계로, 전원이 꺼져도 유지되며 부팅 시 네트워크를 사용할 수 있기 전에 초기 시각을 제공합니다.
- **Time zone**은 화면에 표시할 때 적용하는 변환 규칙일 뿐입니다.
- **System clock synchronized**는 외부 시간 소스에 의해 시계가 유지되고 있는지 알려 주는 유일한 항목입니다. 가장 먼저 확인해야 할 줄입니다.

하드웨어 시계는 `hwclock`으로도 읽을 수 있지만, 이 KVM 가상 머신에서는 `timedatectl`이 RTC 시각을 정상 표시하고 쓰기 작업(`sudo hwclock --systohc`)도 오류 없이 성공하는데도 읽기 명령은 실패합니다.

```bash
sudo hwclock --show
```

```text
hwclock: select() to /dev/rtc0 to wait for clock tick timed out
```

따라서 `hwclock --show`가 실패했다고 해서 머신에 하드웨어 시계가 없다고 단정하지 말고, `timedatectl`의 `RTC time` 항목을 기준으로 판단하세요.

### 시간대를 바꿔도 실제 시각은 변하지 않습니다

가장 흔히 혼동하는 개념입니다. 시간대는 시간 자체를 앞당기거나 되돌리지 않으며, 단지 시각을 표기하는 방식만 바꿉니다. 변경 전후를 세 가지 명령어로 증명해 보겠습니다.

```bash
date +"%F %T %Z (%z)"
date -u +"%F %T %Z (%z)"
date +%s
sudo timedatectl set-timezone Indian/Reunion
```

```text
2026-07-22 15:54:08 UTC (+0000)     <- date, before
2026-07-22 15:54:08 UTC (+0000)     <- date -u, before
1784735648                          <- seconds since the epoch, before

2026-07-22 19:54:08 +04 (+0400)     <- date, after
2026-07-22 15:54:08 UTC (+0000)     <- date -u, after
1784735648                          <- seconds since the epoch, after
```

`date`는 4시간이 바뀌었지만 `date -u`는 단 1초도 변하지 않았고, 유닉스 에포크(epoch) 값도 완전히 동일합니다. 시계 자체에는 아무 일도 일어나지 않았으며 오직 `/etc/localtime` 링크만 다시 쓰였을 뿐입니다.

```bash
ls -l /etc/localtime
```

```text
lrwxrwxrwx. 1 root root 36 Jul 22 19:54 /etc/localtime -> ../usr/share/zoneinfo/Indian/Reunion
```

이 머신의 시간대 목록에는 598개의 항목이 들어 있으므로 전체를 눈으로 읽기보다 `timedatectl list-timezones | grep -i reunion`처럼 필터링해 찾으세요.

스크립트에서 상태를 점검할 때는 `timedatectl show`가 동일한 정보를 `key=value` 형식으로 출력하며, `-p <key> --value`를 사용하면 꾸밈 문자 없이 값 하나만 깔끔하게 추출할 수 있습니다.

```text
Timezone=Indian/Reunion
LocalRTC=no
CanNTP=yes
NTP=yes
NTPSynchronized=yes
[...]
```

`LocalRTC` 항목도 짚고 넘어가야 합니다. `no`이면 하드웨어 시계가 UTC를 저장하고, `yes`이면 현지 시각을 저장합니다. `timedatectl set-local-rtc 1`을 실행해 두 번째 모드로 전환하면 `systemd` 스스로도 이 설정을 만류하는 경고를 출력합니다.

```text
Warning: The system is now being configured to read the RTC time in the local time zone
         This mode cannot be fully supported. It will create various problems
         with time zone changes and daylight saving time adjustments. [...]
         If at all possible, use RTC in UTC
```

서버에서는 반드시 `LocalRTC=no`를 유지하세요. RTC를 현지 시각으로 두면 부팅 시각을 해석할 때 시간대와 서머타임 적용 여부까지 알아야 하므로, 서머타임 전환 시점이나 시간대 변경 시 문제가 생깁니다. `sudo timedatectl set-local-rtc 0`으로 원래 설정으로 되돌릴 수 있습니다.

### 실제로 동기화를 수행하는 주체와 `set-ntp`가 제어하는 대상

`timedatectl set-ntp`는 흔히 "NTP 스위치"로 설명되지만, 실제로 어떤 서비스를 제어하는지는 설치된 패키지에 따라 달라집니다. 먼저 어떤 유닛이 있는지 확인해 보겠습니다.

```bash
systemctl list-unit-files --type=service | grep -Ei "chrony|timesync"
```

```text
chrony-wait.service                          disabled        disabled
chronyd-restricted.service                   disabled        disabled
chronyd.service                              enabled         enabled
```

이 AlmaLinux 10 환경에는 `systemd-timesyncd` 자체가 존재하지 않으므로(`Unit systemd-timesyncd.service could not be found.`), 스위치는 `chronyd`에 작용합니다. 게다가 매우 강력하게 작용합니다. 변경 전 상태는 다음과 같습니다.

```text
timedatectl show -p NTP --value  -> yes
systemctl is-active chronyd      -> active
systemctl is-enabled chronyd     -> enabled
```

`sudo timedatectl set-ntp false`를 실행한 뒤에는 다음과 같이 바뀝니다.

```text
timedatectl show -p NTP --value  -> no
systemctl is-active chronyd      -> inactive
systemctl is-enabled chronyd     -> disabled
```

이 점을 꼭 기억하세요. 이 명령은 서비스를 단순히 중지하는 데 그치지 않고 **비활성화**까지 함께 수행하므로 재부팅 후에도 그 효과가 유지됩니다. 이러한 연동 구조 때문에 튜토리얼에 자주 등장하는 `timedatectl timesync-status`는 chrony를 쓰는 머신에서 실패합니다(`Failed to query server: The name is not activatable`). 이 명령이 `timesyncd`에 질의하기 때문입니다. chrony 기반 시스템에서는 `timedatectl`이 아니라 `chronyc`로 상세 상태를 확인하세요.

### `chronyc`로 동기화 상태 읽기

명령어 두 개면 충분합니다. `chronyc sources -v`는 현재 질의 중인 서버 목록을 보여 주며, 기호의 의미를 잊어버리지 않도록 범례까지 함께 출력합니다.

```bash
chronyc sources -v
```

```text
  .-- Source mode  '^' = server, '=' = peer, '#' = local clock.
 / .- Source state '*' = current best, '+' = combined, '-' = not combined,
| /             'x' = may be in error, '~' = too variable, '?' = unusable.
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^* isere.sd.ysun.co              2   6   377    44  +2922us[+3431us] +/-   20ms
^+ 172-234-184-36.ip.linode>     2   6   357   175  -5219us[-6067us] +/-   47ms
^+ ciran28.fr                    3   6   377    46  -2182us[-1673us] +/-   46ms
```

첫 번째 문자는 모드(`^` = 서버), 두 번째 문자는 상태입니다. `*`는 현재 선택된 최적 소스, `+`는 이전 소스와 결합해 사용하는 유효 소스, `-`는 계산에서 제외된 소스, `?`는 연결할 수 없는 소스를 뜻합니다. **Reach**는 최근 8회 폴링 결과를 담은 8진 레지스터로, `377`은 8회 중 8회 모두 응답했음을, `0`은 한 번도 응답하지 않았음을 의미합니다. **Stratum**은 기준 시계로부터의 거리(계층)를, **Poll**은 폴링 간격의 밑이 2인 로그값(6이면 64초)을 나타냅니다.

`chronyc tracking`은 또 다른 질문, 즉 "현재 시스템 시계가 얼마나 어긋나 있고 어느 정도로 드리프트(drift)하고 있는가?"에 답해 줍니다.

```bash
chronyc tracking
```

```text
Reference ID    : 17A16885 (isere.sd.ysun.co)
Stratum         : 3
System time     : 0.000176131 seconds slow of NTP time
Last offset     : +0.000508828 seconds
Frequency       : 74.489 ppm slow
Update interval : 65.3 seconds
Leap status     : Normal
```

`System time`이 현재 오차로, 여기서는 176마이크로초입니다. 시계가 정상 상태임을 입증하는 핵심 수치입니다. `Frequency`는 수정 발진자(crystal)의 고유 편차로, chrony가 이를 지속적으로 측정·보정하고 다음 부팅 때 다시 활용하도록 `driftfile`에 기록해 둡니다. 여기에 `chronyc sourcestats`를 더해 각 소스별로 유지된 샘플 수와 표준 편차까지 확인할 수 있습니다.

### 시계를 어긋나게 만든 뒤 복구 과정 관찰하기

이 실습에서 가장 인상적인 작업입니다. 네트워크 시간 동기화가 켜져 있는 동안에는 시스템이 수동 시각 변경을 거부합니다. `sudo timedatectl set-time "2020-01-01 00:00:00"`을 실행하면 `Failed to set time: Automatic time synchronization is enabled` 오류를 반환합니다.

따라서 먼저 동기화를 끈 뒤 시계를 되돌려야 합니다. **오차는 몇 분 이내의 작은 값으로 유지하세요.** 몇 시간이나 며칠씩 크게 점프시키면 로그가 뒤엉키고 예약 작업이 예기치 않게 실행되며 SSH 세션이 만료될 수도 있습니다.

```bash
sudo timedatectl set-ntp false
sudo timedatectl set-time "$(date -d '-3 minutes' '+%Y-%m-%d %H:%M:%S')"
timedatectl
```

```text
               Local time: Wed 2026-07-22 19:51:41 +04
[...]
System clock synchronized: no
              NTP service: inactive
```

시계가 3분 어긋났고 시스템도 그 사실을 인지하고 있습니다. 이제 동기화를 다시 켜 보겠습니다.

```bash
sudo timedatectl set-ntp true
sleep 8
date "+%F %T"
```

```text
2026-07-22 19:51:47     <- just before
2026-07-22 19:54:56     <- eight seconds later
```

서비스 저널을 보면 그 과정에서 무슨 일이 벌어졌는지, 그리고 시계가 한 번에 점프할 때 어떤 대가가 따르는지 확인할 수 있습니다.

```bash
sudo journalctl -u chronyd --since "-3 min" --no-pager | tail -3
```

```text
Jul 22 19:51:53 atelier chronyd[2076]: Selected source 162.159.200.1 (2.almalinux.pool.ntp.org)
Jul 22 19:51:53 atelier chronyd[2076]: System clock wrong by 180.536616 seconds
Jul 22 19:54:53 atelier chronyd[2076]: System clock was stepped by 180.536616 seconds
```

연속된 세 줄의 타임스탬프를 살펴보세요. 19:51에서 곧바로 19:54로 건너뛰었습니다. 이제 저널에는 3분짜리 공백이 생겼습니다. 운영 환경에서 가장 피하고 싶은 상황이 바로 이것입니다.

### 점프 대신 속도 조절로 보정하기

chrony에는 시계를 보정하는 두 가지 방식이 있습니다. **슬루**(slew)는 오차가 해소될 때까지 시계 속도를 미세하게 조절하는 방식으로, 시간이 단조롭게 흐르며 어떤 초도 반복되거나 건너뛰지 않습니다. 반면 **스텝**(step)은 시계를 한 번에 옮겨 놓으며, 방금 본 것처럼 시간의 공백이나 중첩이 발생합니다.

어느 방식을 쓸지는 `/etc/chrony.conf`의 `makestep 1.0 3` 지시문이 결정합니다. 오차가 1초를 초과하고 서비스 시작 후 처음 3회의 갱신 이내일 때만 점프를 허용한다는 뜻입니다. 그 이후에는 모든 오차를 속도 조절로 보정합니다. 임계값보다 작은 0.5초만 어긋나게 한 뒤 5초 간격으로 `System time`을 읽어 확인해 보겠습니다.

```text
T+05s  System time     : 0.481129944 seconds fast of NTP time
T+10s  System time     : 0.000181024 seconds slow of NTP time
T+15s  System time     : 0.000000226 seconds fast of NTP time
```

오차가 점진적으로 줄어들며, 이번에는 저널에 `System clock was stepped by` 줄이 **단 한 줄도** 남지 않습니다. 보정이 부드럽게 이루어진 것입니다.

운영 서버에서는 이 방식을 지향해야 합니다. 데이터베이스, 클러스터, 분산 파일 시스템은 타임스탬프가 과거로 되돌아가는 상황에 매우 취약하기 때문입니다. 다만 부팅 직후 오차가 너무 커서 합리적인 시간 안에 따라잡기 어려울 때는 스텝 방식이 여전히 유용하며, `sudo chronyc makestep`으로 수동 실행할 수도 있습니다(정상 처리 시 `200 OK` 응답).

### 시간 소스 선언과 실수하기 쉬운 함정들

첫 번째 함정은 설정 파일의 경로입니다. 이 AlmaLinux 환경에서는 설정 파일이 `/etc/chrony.conf`이며 `/etc/chrony/` 디렉터리는 존재하지 않습니다(`ls: cannot access '/etc/chrony/': No such file or directory`). 연계 가이드에 언급되는 `/etc/chrony/chrony.conf`는 Debian과 Ubuntu의 경로입니다. 편집하기 전에 항상 두 경로 중 어느 쪽이 존재하는지 먼저 확인하세요.

두 번째 함정은 시간을 허비하기 쉬운 지점입니다. **추가한 소스는 서비스를 재시작하기 전에는 반영되지 않습니다.** 파일에 한 줄을 추가한 직후에도 `chronyc sources`는 여전히 기존 네 개의 소스만 보여 주며 새 소스를 알지 못합니다.

```bash
echo 'server time.google.com iburst' | sudo tee -a /etc/chrony.conf
chronyc sources | grep -c .    # 변화 없음
sudo chronyc reload sources    # 200 OK이지만 여기서는 효과 없음
```

`chronyc reload sources`는 `chrony.conf`가 아니라 `sourcedir` 디렉터리(`/run/chrony-dhcp`) 안의 파일만 다시 읽습니다. 변경 사항을 적용하려면 반드시 `sudo systemctl restart chronyd`로 서비스를 재시작해야 합니다.

```text
^+ 27.ip-51-68-44.eu             4   6    17     1  -7934us[-8296us] +/-   43ms
^+ time.cloudflare.com           3   6    17     2   -883us[-1245us] +/-   15ms
^* time4.google.com              1   6    17     1   -678us[-1040us] +/-   12ms
```

새 소스가 stratum 1로 나타났고 chrony가 이를 최적 소스(`^*`)로 선택하기까지 했습니다. 이처럼 빠르게 동기화되는 이유는 `iburst` 옵션 덕분으로, 시작 시 일반 폴링 간격을 기다리지 않고 짧은 간격으로 요청을 연속 전송합니다.

세 번째 함정은 도달할 수 없는 소스를 구별하는 것입니다. 라우팅되지 않는 주소를 선언해도 목록에 줄 자체는 나타나지만, `Reach`가 0이고 상태 표시가 `?`로 표시됩니다.

```text
^? 192.0.2.1                     0   7     0     -     +0ns[   +0ns] +/-    0ns
```

따라서 목록에 소스가 표시된다고 해서 응답하는 소스라는 뜻은 아닙니다. `chronyc activity`로 전체 요약(`5 sources online`)을 확인할 수 있으며, 정상적인 시계는 최소 하나 이상의 `^*` 항목을 보여 줍니다.

마지막으로 실행 중인 상태와 활성화(enabled)된 상태의 차이를 꼭 기억하세요. `systemctl start`는 현재 세션에만 적용되고, `systemctl enable`은 부팅 시 자동 시작을 등록합니다. 두 상태는 `systemctl is-active chronyd`와 `systemctl is-enabled chronyd`로 각각 확인합니다. 그리고 의심의 여지가 없는 최종 증거는 `timedatectl`의 단 한 줄, 바로 `System clock synchronized: yes`입니다.
