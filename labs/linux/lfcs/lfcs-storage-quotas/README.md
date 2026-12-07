# 실습 — XFS 사용자 쿼터

## 핵심 복습

[**쿼터 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/storage/quotas/) (영문)

XFS에서는 별도 서비스가 아니라 **마운트 옵션**으로 쿼터를 활성화합니다. 사용자 쿼터는
`uquota`, 그룹 쿼터는 `gquota`를 사용합니다. `xfs_quota -x -c "state -u" <mount>`는 서로
다른 두 상태인 `Accounting`(사용량 집계)과 `Enforcement`(제한 강제)를 함께 보여 줍니다.
제한 값은 `xfs_quota -x -c "limit bsoft=… bhard=… <user>" <mount>`로 설정하고
`report -u -b`로 확인합니다.

이 마운트 옵션은 반드시 `/etc/fstab`에 등록해야 하며, 그렇지 않으면 다음 재부팅 시 쿼터가
사라집니다.

## 개념 및 실습 강의

아래 예제에서는 `/mnt` 아래에 마운트한 두 개의 시연용 파일 시스템에서 사용자 `stagiaire`의
사용량을 몇 메가바이트 수준의 임계값으로 제한합니다. 실제 챌린지에서는 다른 저장 매체,
다른 계정, 다른 수치를 다루게 됩니다. 명령어 한 줄을 그대로 복사하지 말고 전체 절차를
익히세요. 모든 출력 결과는 실습과 동일한 이미지인 **Ubuntu 24.04.4** VM(커널
**6.8.0-134-generic**)에서 직접 실행해 얻은 것입니다.

### 현재 머신의 상태 확인하기

첫 쿼터를 설정하기 전에 세 가지를 먼저 확인합니다. 커널이 쿼터를 지원하는지, 관리 도구가
설치되어 있는지, 그리고 어떤 파일 시스템을 대상으로 하는지 살펴봅니다.

```bash
sudo grep -E '^CONFIG_(QUOTA|QFMT_V2|XFS_QUOTA)=' /boot/config-$(uname -r)
```

```text
CONFIG_XFS_QUOTA=y
CONFIG_QUOTA=y
CONFIG_QFMT_V2=m
```

접미사를 잘 읽어 보면 이 강의의 핵심이 모두 담겨 있습니다. **`y`는** 커널 **내부에**
컴파일되어 포함됨을 뜻하고, **`m`은** 별도의 **모듈**로 제공됨을 뜻합니다. XFS 쿼터 지원은
커널에 기본 내장되어 있지만, ext4가 사용하는 쿼터 파일 형식(`QFMT_V2`)은 모듈이므로
설치되어 있지 않을 수 있습니다. 실제로 이 이미지에는 해당 모듈이 빠져 있음을 곧 확인하게
됩니다.

사용자 공간 도구를 보면 `xfs_quota`는 이미 설치되어 있지만(`xfsprogs` 패키지), 범용 쿼터
도구는 없습니다. `dpkg -l quota`를 실행하면 `un  quota  <none>`이 출력되며, 이는 희망 상태
*Unknown*, 실제 상태 *Not-installed*를 뜻합니다. 추가 종속성 없이 패키지 하나만 설치하면
필요한 도구가 모두 들어옵니다. `sudo apt-get install -y quota`를 실행한 뒤 같은 명령을 다시
실행하면 `ii  quota  4.06-1build6  amd64  disk quota management tools`가 출력되며
`quotacheck`, `quotaon`, `setquota`, `edquota`, `repquota`, `quota`를 사용할 수 있게 됩니다.

### ext4: 전체 설정 절차와 누락된 커널 모듈

ext4에서 쿼터를 가동하려면 네 단계가 필요합니다. **마운트 옵션** 지정, **집계 파일** 생성,
**활성화**, 그리고 마지막으로 제한 값 설정입니다. 시연용 저장 매체로는 실제 디스크를 건드리지
않도록 루프 장치(loop device)로 마운트하는 이미지 파일을 사용합니다.

```bash
sudo truncate -s 512M /var/tmp/coffre-ext4.img
sudo mkfs.ext4 -q -L coffre /var/tmp/coffre-ext4.img && sudo mkdir -p /mnt/coffre
sudo cp -a /etc/fstab /root/fstab.avant-quota          # 항상 백업
echo '/var/tmp/coffre-ext4.img /mnt/coffre ext4 loop,defaults,usrquota,grpquota,nofail 0 2' \
  | sudo tee -a /etc/fstab
sudo systemctl daemon-reload && sudo mount -a && findmnt /mnt/coffre
```

```text
TARGET      SOURCE     FSTYPE OPTIONS
/mnt/coffre /dev/loop0 ext4   rw,relatime,quota,usrquota,grpquota
```

지금 바로 익혀 두어야 할 두 가지 습관이 있습니다. **편집하기 전에 `/etc/fstab`을 백업**하고,
실험하는 동안에는 잘못된 항목이 부팅을 막지 않도록 **`nofail`** 옵션을 추가하세요.
`sudo mount -a`와 `findmnt --verify`로 검증하여 둘 다 통과하면 재부팅에서도 정상적으로
마운트됩니다.

마운트만으로는 아무것도 제한되지 않습니다. `quotacheck`로 파일 시스템을 훑어 기존 사용량을
집계하고 집계 파일을 생성해야 합니다(`-c`는 새 파일 생성, `-u`와 `-g`는 사용자 및 그룹 대상,
`-m`은 검사 중 읽기 전용 재마운트 생략).

```bash
sudo quotacheck -cugm /mnt/coffre && ls -l /mnt/coffre
```

```text
-rw------- 1 root root  6144 Jul 22 18:08 aquota.group
-rw------- 1 root root  6144 Jul 22 18:08 aquota.user
[...]
```

이제 커널에 제한 적용을 요청하는 `quotaon`만 남았습니다. **바로 여기서 Ubuntu 이미지가
발목을 잡습니다.** cloud-init에서 막 생성된 기본 상태에서는 이 명령이 실패합니다.

```text
quotaon: Your kernel probably supports ext4 quota feature but you are using
external quota files. [...]
quotaon: Quota format not supported in kernel.
```

원인은 명령어 한 줄로 진단할 수 있으며 앞서 확인한 `=m` 설정을 그대로 입증합니다.
`sudo modprobe quota_v2`를 실행하면 `FATAL: Module quota_v2 not found in directory
/lib/modules/6.8.0-134-generic` 오류가 발생합니다. 모듈 자체는 존재하지만 Ubuntu 클라우드
이미지에 기본 설치되지 않는 `linux-modules-extra-$(uname -r)` 패키지에 들어 있습니다.
이 패키지를 설치하면 같은 명령이 정상적으로 성공합니다.

```bash
sudo apt-get install -y linux-modules-extra-$(uname -r)
sudo quotaon -v /mnt/coffre && sudo quotaon -p /mnt/coffre
```

```text
/dev/loop0 [/mnt/coffre]: group quotas turned on
/dev/loop0 [/mnt/coffre]: user quotas turned on
user quota on /mnt/coffre (/dev/loop0) is on
project quota on /mnt/coffre (/dev/loop0) is off
```

실무적인 결론을 꼭 기억하세요. **이 이미지에서 XFS는 `quota` 외에 아무것도 추가로 설치하지
않고 쿼터를 사용할 수 있지만, ext4는 그렇지 않습니다.** 연계 가이드에는 이 점이 언급되어
있지 않습니다.

재부팅 후 유지(영속성) 측면에서 `quotaon`을 수동으로 다시 실행할 필요는 없습니다. systemd
제너레이터가 `/etc/fstab`의 `usrquota` 옵션을 읽어 알맞은 유닛을 자동으로 연결해 주며,
`systemctl show mnt-coffre.mount -p Wants`를 실행하면 `Wants=systemd-quotacheck.service
quotaon.service`가 출력되어 이를 확인할 수 있습니다.

### 제한 값 설정 및 조회

`setquota`는 **블록 소프트 제한, 블록 하드 제한, 아이노드 소프트 제한, 아이노드 하드 제한**
순서로 네 가지 상한을 한 번에 지정합니다. 블록 단위는 1 KiB이며 `0`은 "제한 없음"을
의미합니다.

```bash
sudo setquota -u stagiaire 8192 10240 0 0 /mnt/coffre
sudo repquota -s /mnt/coffre
```

```text
*** Report for user quotas on device /dev/loop0
Block grace time: 7days; Inode grace time: 7days
                        Space limits                File limits
User            used    soft    hard  grace    used  soft  hard  grace
----------------------------------------------------------------------
root      --     20K      0K      0K              2     0     0
stagiaire --      4K   8192K  10240K              1     0     0
```

1 KiB 블록 8192개는 소프트 제한 8 MiB, 10240개는 하드 제한 10 MiB에 해당합니다.
`edquota -u stagiaire`는 완전히 동일한 수치를 편집기 화면에서 보여 주며, 파일 시스템당
한 줄씩 `blocks soft hard`와 `inodes soft hard` 열로 표시합니다.

```text
  Filesystem                   blocks       soft       hard     inodes     soft     hard
  /dev/loop0                        4       8192      10240          1        0        0
```

스크립트 자동화에는 `setquota`, 수동 조정에는 `edquota`를 사용한다는 점이 두 명령의 유일한
차이입니다. 조회할 때는 관리자가 마운트 전체를 보는 `repquota`와, 특정 계정의 모든 마운트
사용량을 보는 `quota -us <user>`를 사용합니다.

### 소프트(soft), 하드(hard), 유예 기간(grace): 세 가지 임계점

소프트 제한 8 MiB는 넘지만 하드 제한 10 MiB보다는 작은 9 MiB 파일을 써 보겠습니다.

```bash
sudo -u stagiaire dd if=/dev/zero of=/mnt/coffre/stagiaire/rapport bs=1M count=9
sudo repquota -s /mnt/coffre | sed -n '7p'      # 직후 확인
sync ; sleep 2
sudo repquota -s /mnt/coffre | sed -n '7p'      # 데이터가 디스크에 기록된 뒤 확인
```

```text
stagiaire --      4K   8192K  10240K              2     0     0
stagiaire +-   9220K   8192K  10240K  7days       2     0     0
```

이 두 줄에는 두 가지 중요한 교훈이 들어 있습니다. 첫째, 사용량 집계는 **지연 반영**됩니다.
데이터가 쓰기 캐시에 머무는 동안(ext4는 지연 할당을 사용함) `repquota`는 여전히 4 KiB를
표시하므로 몇 초간 `du`와 `repquota` 결과가 다를 수 있습니다. 둘째, 집계가 갱신되면 상태
열이 **`+-`** 표시로 바뀌고(`+`는 블록 제한 초과, `-`는 아이노드 정상 범위) `grace` 열이
`7days`로 카운트다운을 시작합니다. 쓰기 자체는 거부되지 **않았으며**, 바로 이것이 소프트
제한과 하드 제한의 핵심 차이입니다. 이제 하드 제한까지 채워 보겠습니다.

```bash
sudo -u stagiaire dd if=/dev/zero of=/mnt/coffre/stagiaire/archive bs=1M count=5
```

```text
dd: error writing '/mnt/coffre/stagiaire/archive': Disk quota exceeded
1044480 bytes (1.0 MB, 1020 KiB) copied
```

`Disk quota exceeded`(`EDQUOT`) 오류가 발생합니다. 커널은 정확히 상한선까지만 쓰기를
허용한 뒤 나머지를 거부했습니다. 이때 `sudo quota -us stagiaire`를 확인하면 값 옆에 별표가
붙어 `10240K*`로 표시되며 이는 "제한 도달"을 뜻합니다.

이제 가장 주의해야 할 함정입니다. **유예 기간(grace period)이 만료되면 소프트 제한도
쓰기를 차단합니다.** 유예 기간은 `setquota -t`(또는 `edquota -t`)로 마운트 단위로 초(second)
단위로 설정합니다. 시연을 위해 2분으로 줄여 보겠습니다.

```bash
sudo setquota -t 120 604800 /mnt/coffre       # 블록은 120초, 아이노드는 7일
sudo -u stagiaire dd if=/dev/zero of=/mnt/coffre/stagiaire/rapport bs=1M count=9
sudo repquota -s /mnt/coffre | sed -n '7p'    # 직후 확인
sleep 130
sudo repquota -s /mnt/coffre | sed -n '7p'    # 유예 기간 만료 후 확인
```

```text
stagiaire +-   9220K   8192K  10240K  00:02       2     0     0
stagiaire +-   9220K   8192K  10240K   none       2     0     0
```

여기서 `none`은 "초과 없음"이 아니라 "**남은 유예 기간 없음**"을 뜻합니다. 이 시점에는
허용량 10240 KiB 중 9220 KiB만 사용 중이라 겉보기에는 1 MiB가 남아 있는 것처럼 보이지만,
512 KiB를 쓰려고 해도 **단 1바이트도 기록되지 않고** `dd: error writing
'/mnt/coffre/stagiaire/note': Disk quota exceeded` 오류가 발생합니다. 현장에서 장애 티켓이
자주 접수되는 전형적인 시나리오입니다. 사용자는 하드 제한 아래에 있다고 생각하지만 일주일
동안 초과 상태를 방치해 소프트 제한이 잠겨 버린 것입니다. 해결 방법은 불필요한 파일을
정리해 소프트 임계값 아래로 내려가는 것뿐이며, 그러면 카운터가 해제됩니다.

참고로 소프트 임계값을 넘었을 때 사용자 세션 화면에는 아무런 경고도 출력되지 않습니다.
경고 알림 기능 자체는 존재하지만 기본으로 실행되지 않는 `quota_nld` 데몬(`quota` 패키지
포함)이 전달하는 방식이므로, 이 데몬이 없으면 `repquota`의 `grace` 열이 유일한 신호입니다.

### 452 MiB가 남았는데 차단되는 상황: 아이노드(inode) 쿼터

`setquota`의 마지막 두 인자는 파일 크기가 아니라 **파일 개수**를 제한합니다. 쉽게 잊히는
항목이지만, 막상 걸리면 가장 원인을 알기 어려운 쓰기 거부를 일으킵니다. 블록은 무제한으로
두고 파일 개수만 소프트 5개, 하드 8개로 설정해 보겠습니다.

```bash
sudo setquota -u stagiaire 0 0 5 8 /mnt/coffre
sudo -u stagiaire bash -c 'for i in $(seq 1 10); do touch /mnt/coffre/stagiaire/f$i; done'
sudo repquota -s /mnt/coffre | sed -n '7p' ; df -h /mnt/coffre | tail -1
```

```text
touch: cannot touch '/mnt/coffre/stagiaire/f8': Disk quota exceeded
touch: cannot touch '/mnt/coffre/stagiaire/f9': Disk quota exceeded
touch: cannot touch '/mnt/coffre/stagiaire/f10': Disk quota exceeded
stagiaire -+      4K      0K      0K              8     5     8  7days
/dev/loop0      488M   44K  452M   1% /mnt/coffre
```

파일 7개만 생성되고 여덟 번째 파일부터 거부됩니다. `stagiaire` 디렉터리 자체도 아이노드
1개를 차지하므로 파일 7개와 합쳐 보고서에는 8개로 집계되기 때문입니다. 디스크 사용률은
**1%에** 불과하고 여유 공간이 **452 MiB** 남아 있는데도 더 이상 아무 파일도 만들 수
없습니다. 플래그가 `+-`에서 **`-+`** 로 뒤집힌 점에 주목하세요. 아이노드 쪽이 초과되었다는
뜻입니다. 이유를 알 수 없는 `Disk quota exceeded` 오류를 만나면 가장 먼저 `quota -us`를
실행하고 표의 오른쪽 절반을 확인하세요.

### XFS: 같은 목적, 다른 메커니즘

지금까지 살펴본 내용은 모두 ext4에 해당하는 방식입니다. XFS는 쿼터 집계를 **내부적으로**
관리하므로 `quotacheck`, `quotaon`, `aquota.*` 파일이 전혀 없습니다. XFS 쿼터는 오직
**마운트 시점에만** 활성화되며, 바로 여기에 함정이 있습니다. 쿼터 옵션 없이 마운트한 뒤
운영 중에 `remount`로 옵션을 추가해 보겠습니다.

```bash
sudo mount -o loop /var/tmp/coffre-xfs.img /mnt/coffre-xfs
sudo xfs_quota -x -c 'state -u' /mnt/coffre-xfs ; echo "rc=$?"
sudo mount -o remount,uquota /mnt/coffre-xfs ; echo "rc=$?"
findmnt -no OPTIONS /mnt/coffre-xfs
```

```text
rc=0
rc=0
rw,relatime,attr2,inode64,logbufs=8,logbsize=32k,noquota
```

두 가지를 눈여겨보세요. 첫째, 활성화된 쿼터가 없을 때 `state -u`는 **아무것도 출력하지
않고** 종료 코드 0으로 끝납니다. 오류가 아니라 빈 출력 자체가 "쿼터 비활성" 증상입니다.
둘째, `remount` 명령은 오류 없이 **성공**(`rc=0`)하지만 실제로는 아무것도 바뀌지 않고
아무 메시지 없이 옵션이 여전히 `noquota`로 남아 있습니다. 오직 완전히 마운트 해제한 뒤
다시 마운트해야만 적용됩니다.

```bash
sudo umount /mnt/coffre-xfs
sudo mount -o loop,uquota /var/tmp/coffre-xfs.img /mnt/coffre-xfs
findmnt -no OPTIONS /mnt/coffre-xfs
sudo xfs_quota -x -c 'state -u' /mnt/coffre-xfs | head -3
```

```text
rw,relatime,attr2,inode64,logbufs=8,logbsize=32k,usrquota
User quota state on /mnt/coffre-xfs (/dev/loop1)
  Accounting: ON
  Enforcement: ON
```

놓치기 쉬운 세부 사항이 있습니다. 명령어에는 `uquota`라고 적었지만 `findmnt`에는
**`usrquota`가** 표시됩니다. 커널이 옵션 이름을 정규화해 표시할 뿐 둘은 같은 의미입니다.
`Accounting`(사용량 집계)과 `Enforcement`(제한 강제)는 서로 구분되는 두 상태이며, 앞쪽만
켜져 있으면 사용량을 세기만 하고 어떤 쓰기도 막지 않습니다. 이후 관리는 전문가 모드(`-x`)의
`xfs_quota`로 수행하며, 1 KiB 블록 수 대신 읽기 쉬운 용량 접미사를 그대로 쓸 수 있습니다.

```bash
sudo xfs_quota -x -c 'limit -u bsoft=12m bhard=15m stagiaire' /mnt/coffre-xfs
sudo -u stagiaire dd if=/dev/zero of=/mnt/coffre-xfs/stagiaire/archive bs=1M count=13
sync ; sudo xfs_quota -x -c 'report -u -b' /mnt/coffre-xfs | tail -2
```

```text
User ID          Used       Soft       Hard    Warn/Grace
stagiaire       13312      12288      15360     00  [7 days]
```

ext4와 마찬가지로 유예 기간 카운터가 작동하며, `repquota -s`로도 이 마운트를 조회할 수
있습니다. 반면 `quotacheck`는 단호히 거부하면서 더 이상 ext4 환경이 아님을 일깨워 주는
메시지를 출력합니다(`Cannot find filesystem to check or filesystem not mounted with
quota option.`).

마지막으로 쿼터 옵션은 앞에서와 마찬가지로 `/etc/fstab`의 네 번째 필드에 선언해야 합니다.
이 항목이 빠져 있으면 다음 부팅 시 `noquota` 상태로 마운트되며, 제한 값은 기록되어 있더라도
실제로는 전혀 적용되지 않아 아무것도 보호하지 못합니다.

### 문제 해결 (트러블슈팅) 및 초기 상태 원복

| 증상 | 추정 원인 | 해결 방법 |
|---|---|---|
| `quotaon: Quota format not supported in kernel` | `quota_v2` 커널 모듈 누락(Ubuntu 클라우드 이미지) | `sudo apt-get install linux-modules-extra-$(uname -r)` |
| `quotacheck: Cannot find filesystem to check` | 마운트에 쿼터 옵션 누락 또는 XFS 파일 시스템 | `findmnt <mount>` 확인, XFS라면 `xfs_quota` 사용 |
| `xfs_quota -x -c 'state -u'`가 아무 출력도 없음 | 해당 마운트에 활성화된 쿼터 없음 | 마운트 해제 후 `uquota` 옵션으로 다시 마운트 |
| `mount -o remount` 후에도 XFS 쿼터가 비활성 상태 | XFS는 최초 마운트 시점에만 쿼터 옵션을 읽음 | `umount` 후 `mount` 실행 |
| 여유 공간이 있는데도 `Disk quota exceeded` 발생 | **아이노드** 쿼터 도달 또는 소프트 임계값의 유예 기간 만료 | `quota -us <user>`로 오른쪽 열 확인 |
| `repquota`와 `du` 결과가 일치하지 않음 | 쓰기 캐시가 아직 디스크로 플러시되지 않음 | `sync` 실행 후 다시 조회 |

모든 구성을 원복할 때는 쿼터 중지, 마운트 해제, 편집 **전** 백업본으로 `/etc/fstab` 복원,
검증 순서로 진행하세요.

```bash
sudo quotaoff /mnt/coffre
sudo umount /mnt/coffre /mnt/coffre-xfs
sudo cp -a /root/fstab.avant-quota /etc/fstab && sudo systemctl daemon-reload
findmnt --verify | tail -1        # 0 parse errors, 0 errors
```

마지막으로 꼭 챙겨야 할 습관이 있습니다. 사용자를 삭제해도 해당 사용자의 쿼터는 UID에
남아 있어 나중에 같은 UID를 부여받는 새 계정이 이를 그대로 물려받을 수 있습니다. ext4에서는
`userdel`을 실행하기 **전에** `sudo setquota -u <user> 0 0 0 0 <mount>`로 카운터를 초기화하세요.
