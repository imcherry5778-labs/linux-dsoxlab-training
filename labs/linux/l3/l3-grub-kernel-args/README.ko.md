# 실습 — 영구적인 부팅 커널 매개변수

## 핵심 복습

[**GRUB 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/grub/) (영문)

`grubby --update-kernel=ALL --args="param"`은 설치된 모든 커널에 커널 인자를 추가하고, `--remove-args`는 이를 제거하며, `--info=DEFAULT`는 기본 커널의 인자를 보여 줍니다. **앞으로 설치될** 커널의 템플릿은 `/etc/default/grub` 파일의 `GRUB_CMDLINE_LINUX`입니다.

도달해야 할 상태는 어떤 환경에서든 같습니다. 매개변수가 **두** 위치 모두에 들어 있어야 합니다. 이를 위해 몇 단계를 거쳐야 하는지는 머신에 따라 다릅니다. 본 강의에서 측정한 AlmaLinux 10에서는 `--update-kernel=ALL`이 두 곳을 모두 갱신하지만, 특정 커널이나 `DEFAULT`만 지정하면 지정한 항목만 수정합니다. 따라서 어디서나 통하는 단 하나의 원칙이 있습니다. **두 위치를 모두 다시 읽어 확인**하고, 결코 짐작으로 넘기지 마세요.

## 개념 및 실습 강의

아래 예제에서는 `audit=1`과 `rd.timeout=30` 매개변수를 설정합니다. 실제 챌린지에서는 다른 매개변수를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 내부 동작 원리를 익히고, 무엇보다 **재부팅 전에 결과를 검증하는 방법**을 몸에 익히는 것입니다. 이 문서의 모든 출력 결과는 **UEFI**로 부팅된 **AlmaLinux 10.2**(커널 `6.12.0-211.34.1.el10_2.x86_64`)에서 직접 수집했습니다.

> 잘못된 커널 매개변수는 머신을 부팅 불가능하게 만들며, 콘솔이 없는 VM에서는 되돌릴 방법이 없습니다. 작업을 시작하기 전에 반드시 `/etc/default/grub`을 백업하고, 복구 기준이 되는 `cat /proc/cmdline` 출력을 기록해 두세요. 의미를 모르는 매개변수는 절대 추가하지 말고, 이미 존재하는 매개변수(`console=`, `root=`, `ro`는 플랫폼 동작에 필수입니다)는 절대 **제거**하지 마세요.

### 세 개의 파일, 그리고 예상과 다른 각 파일의 역할

커널이 실제로 전달받은 명령줄은 `/proc/cmdline`에서 읽습니다.

```bash
cat /proc/cmdline
```

```text
BOOT_IMAGE=(hd0,gpt3)/vmlinuz-6.12.0-211.34.1.el10_2.x86_64 root=UUID=1f5fce98-2902-4ac3-b784-b4f10857f44e ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0
```

이 파일은 실행 중인 커널의 상태를 보여 주는 뷰(view)이므로 직접 편집하지 않고, **이 값을 만들어 내는 설정**을 변경해야 합니다. 여기에는 성격이 완전히 다른 세 파일이 관여합니다.

```bash
cat /etc/default/grub
```

```text
GRUB_TIMEOUT=0
GRUB_DEFAULT=saved
[...]
GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0"
GRUB_ENABLE_BLSCFG=true
```

`/etc/default/grub`은 부팅 시 읽히는 파일이 **아니라** `grub2-mkconfig`를 위한 **입력** 파일입니다. 그리고 마지막 줄인 `GRUB_ENABLE_BLSCFG=true`가 나머지 동작 전체를 결정합니다. 부팅 항목이 `grub.cfg` 내부가 아니라 설치된 커널마다 하나씩 생성되는 **BLS**(*BootLoaderSpec*) 파일에 저장되기 때문입니다.

```bash
ls /boot/loader/entries/
sudo cat /boot/loader/entries/*-6.12.0-211.34.1.el10_2.x86_64.conf
```

```text
title AlmaLinux (6.12.0-211.34.1.el10_2.x86_64) 10.2 (Lavender Lion)
version 6.12.0-211.34.1.el10_2.x86_64
linux /vmlinuz-6.12.0-211.34.1.el10_2.x86_64
initrd /initramfs-6.12.0-211.34.1.el10_2.x86_64.img $tuned_initrd
options root=UUID=1f5fce98-[...] ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 $tuned_params
[...]
```

실제로 `/proc/cmdline`이 되는 것은 바로 이 **`options` 줄**입니다. 끝에 붙은 `$tuned_params`는 부팅 시 GRUB이 확장하는 변수이므로 정상적인 항목입니다. 삭제하지 마세요.

한편 `grub.cfg`에는 이제 커널 부팅 항목이 하나도 들어 있지 않습니다.

```bash
sudo grep -nE 'insmod blscfg|^blscfg|set kernelopts' /boot/grub2/grub.cfg
```

```text
132:  set kernelopts="root=UUID=1f5fce98-[...] no_timer_check biosdevname=0 net.ifnames=0 "
135:insmod blscfg
136:blscfg
```

`blscfg` 명령어가 `/boot/loader/entries/`를 읽어 들입니다. 132번째 줄의 `set kernelopts`는 `grubenv`와 BLS 항목 양쪽 모두에 변수가 정의되지 않았을 때만 쓰이는 **예비(fallback) 값**일 뿐입니다. 여기서는 각 항목이 자체 `options` 줄을 갖고 있으므로 이 예비 값은 전혀 사용되지 않으며, 바로 이 점이 곧 보게 될 의외의 동작을 설명해 줍니다.

### 생성되는 설정 파일: 짐작하지 말고 직접 찾으세요

실제로 사용되는 `grub.cfg`의 경로는 부팅 모드에 따라 달라지며, 엉뚱한 파일을 대상으로 삼는 실수가 매우 흔합니다. 따라서 먼저 부팅 모드부터 확인하세요.

```bash
ls -d /sys/firmware/efi     # 존재하면 UEFI, 없으면 레거시 BIOS
sudo find /boot -name grub.cfg
```

```text
/sys/firmware/efi
/boot/efi/EFI/almalinux/grub.cfg
/boot/grub2/grub.cfg
```

파일이 두 개나 발견되므로 어느 쪽을 재생성해야 하는지 알아야 합니다. EFI 파티션에 있는 파일은 겨우 네 줄짜리입니다.

```text
search --no-floppy --root-dev-only --fs-uuid --set=dev cea79fb2-[...]
set prefix=($dev)/grub2
export $prefix
configfile $prefix/grub.cfg
```

이 파일은 일종의 **스텁**(stub)입니다. 해당 UUID를 가진 파티션(여기서는 `/boot`에 마운트된 `/dev/vda3`이며, `blkid`와 `findmnt /boot`로 확인할 수 있습니다)을 찾아 `/boot/grub2/grub.cfg`를 불러옵니다. 따라서 UEFI 환경에서도 실제 설정 파일은 `/boot/grub2/` 아래에 있으며, 배포판이 제공하는 심볼릭 링크로도 이를 확인할 수 있습니다.

```bash
ls -l /etc/grub2.cfg /etc/grub2-efi.cfg
```

```text
/etc/grub2.cfg -> ../boot/grub2/grub.cfg
/etc/grub2-efi.cfg -> ../boot/grub2/grub.cfg
```

연계 가이드에 따르면 AlmaLinux 9.8까지만 해도 활성 `grub.cfg`는 여전히 `/boot/efi/EFI/almalinux/`에 있었고 `/boot/grub2/grub.cfg`는 존재하지 않았습니다. 여기서 확인한 AlmaLinux 10.2에서는 경로 통합이 완료되었지만, 핵심 교훈은 변함이 없습니다. **경로를 짐작하지 말고 `find`로 `grub.cfg`를 직접 찾으세요.** 어떤 경우에도 이 파일을 수동으로 편집하지 마세요. 커널이 업데이트될 때마다 덮어씌워집니다.

### `/etc/default/grub`만 수정해서는 부족합니다: 직접 검증하기

아무것도 재생성하지 않은 채 템플릿에 `audit=1`만 추가해 보겠습니다. 아래 `sed` 명령어는 큰따옴표 안의 기존 내용을 그대로 보존하면서 맨 끝에 매개변수를 덧붙이므로 기존 인자가 삭제될 위험이 없습니다.

```bash
sudo cp /etc/default/grub /root/grub.bak
sudo sed -i 's/^GRUB_CMDLINE_LINUX="\(.*\)"/GRUB_CMDLINE_LINUX="\1 audit=1"/' /etc/default/grub
grep GRUB_CMDLINE_LINUX /etc/default/grub
```

```text
GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 audit=1"
```

디스크의 다른 어떤 파일도 변하지 않았습니다. `grub.cfg`와 두 BLS 항목의 체크섬 모두 그대로입니다. `sudo reboot` 이후에도 `/proc/cmdline`은 페이지 맨 위에서 본 것과 완전히 같으며 `audit=1`은 **전혀 반영되지 않았습니다**. 방금 편집한 파일은 부팅 과정에서 아무도 읽지 않기 때문입니다.

이제 설정 파일을 재생성해 보겠습니다.

```bash
sudo grub2-mkconfig -o /boot/grub2/grub.cfg
```

```text
Generating grub configuration file ...
Adding boot menu entry for UEFI Firmware Settings ...
done
```

BLS 시스템 특유의 두 번째 의외의 결과가 여기서 나타납니다. `grub.cfg`의 **예비 값**에만 매개변수가 반영되었습니다.

```text
132:  set kernelopts="root=UUID=1f5fce98-[...] net.ifnames=0 audit=1 "
```

BLS 항목 파일들의 `options` 줄은 체크섬이 그대로이고, `grubby --info=DEFAULT`에서도 여전히 `audit=1`이 보이지 않습니다. 두 번째 재부팅을 해 보아도 `/proc/cmdline`은 처음과 똑같습니다. BLS 모드로 동작하는 머신에서는 `grub2-mkconfig`가 **이미 설치된 부팅 항목을 다시 쓰지 않습니다**.

반면 재생성 작업이 실제로 갱신한 것은 **앞으로 설치될** 커널용 템플릿입니다.

```bash
sudo cat /etc/kernel/cmdline
```

```text
root=UUID=1f5fce98-[...] ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 audit=1
```

새 커널이 설치될 때 `/usr/lib/kernel/install.d/20-grub.install` 스크립트가 BLS 항목을 생성하기 위해 읽는 파일이 바로 이것입니다. 스크립트 내부를 보면 이 동작이 그대로 드러나며, `/etc/default/grub`이 더 최신이면 함께 동기화까지 수행합니다.

```text
if [[ /etc/kernel/cmdline -ot /etc/default/grub ]]; then
    grub2-mkconfig -o /etc/grub2.cfg      # user modified /etc/default/grub manually; sync
fi
read -r -d '' -a BOOT_OPTIONS < /etc/kernel/cmdline
```

### `grubby`: 기존 부팅 항목을 직접 수정하는 도구

기본 설치된 `grubby`(`grubby` 패키지)는 부팅 항목을 직접 읽고 쓰는 도구입니다.

```bash
sudo grubby --default-kernel        # 기본으로 부팅되는 커널 확인
sudo grubby --info=DEFAULT          # 해당 커널의 부팅 인자 확인
sudo grubby --info=ALL              # 모든 부팅 항목과 인덱스 확인
```

```text
index=1
kernel="/boot/vmlinuz-6.12.0-211.34.1.el10_2.x86_64"
args="ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 $tuned_params"
root="UUID=1f5fce98-[...]"
[...]
```

이제 설치된 커널들에 매개변수를 추가해 보겠습니다.

```bash
sudo grubby --update-kernel=ALL --args="audit=1"
sudo grep -h ^options /boot/loader/entries/*.conf
```

```text
options root=UUID=1f5fce98-[...] net.ifnames=0 $tuned_params audit=1
options root=UUID=1f5fce98-[...] net.ifnames=0 audit=1
```

별도의 재생성 과정 없이도 부팅 항목 파일에 즉시 반영됩니다. 재부팅해 보면 마침내 매개변수가 적용되어 있습니다.

```text
BOOT_IMAGE=(hd0,gpt3)/vmlinuz-6.12.0-211.34.1.el10_2.x86_64 root=UUID=[...] ro console=tty0 console=ttyS0,115200n8 no_timer_check biosdevname=0 net.ifnames=0 audit=1
```

`grubby`의 두 가지 동작 특성은 본 실습에서 직접 검증한 내용이자 가이드에는 나와 있지 않은 부분으로, 반드시 알아 두어야 합니다. 첫째, `--update-kernel=ALL` 옵션을 쓰면 `grubby`가 `/etc/default/grub`의 `GRUB_CMDLINE_LINUX` **및** `/etc/kernel/cmdline`까지 함께 갱신합니다. 즉 명령어 한 번으로 현재 설치된 커널과 앞으로 설치될 커널을 모두 처리합니다. 둘째, 이 동작은 **오직** `ALL`일 때만 해당합니다. 특정 커널 경로나 `DEFAULT` 키워드를 지정하면 해당 항목만 바뀌고 템플릿 파일은 전혀 수정되지 않습니다.

```bash
sudo grubby --update-kernel=/boot/vmlinuz-6.12.0-211.7.3.el10_2.x86_64 --args="rd.timeout=30"
grep GRUB_CMDLINE_LINUX /etc/default/grub    # 변경되지 않음
```

매개변수를 제거할 때도 같은 규칙이 적용되며, `ALL`에 `--remove-args`를 사용하면 세 위치를 모두 정리합니다.

```bash
sudo grubby --update-kernel=/boot/vmlinuz-6.12.0-211.7.3.el10_2.x86_64 --remove-args="rd.timeout=30"
sudo grubby --update-kernel=ALL --remove-args="audit=1"
```

그렇다고 "`ALL`을 쓰면 알아서 다 된다"고만 외우고 끝내지 마세요. 작업 뒤에 두 위치를 모두 다시 읽어 확인하는 습관이 `grubby` 버전별로 동작이 다른 머신에서 여러분을 지켜 줍니다.

### 재부팅 전 확인, 그리고 재부팅 후 확인

안전한 운영 작업과 도박을 가르는 결정적인 차이입니다. 재부팅 **전에** 실제로 부팅에 쓰일 줄을 다시 읽어 `root=`, `ro`, 그리고 기존 매개변수들이 그대로 남아 있는지 확인하세요.

```bash
sudo grep -h ^options /boot/loader/entries/*.conf
sudo grubby --info=DEFAULT
```

`root=`가 빠진 `options` 줄은 곧 부팅 불능을 뜻합니다. BLS를 쓰지 않는 시스템(`GRUB_ENABLE_BLSCFG=false` 설정 또는 Debian 계열)에서는 생성된 `grub.cfg`의 `linux` 줄을 같은 방식으로 점검합니다.

```bash
sudo grep -E '^[[:space:]]+linux' /boot/grub2/grub.cfg
```

재부팅 **후에는** `/proc/cmdline`이 최종 기준입니다. 커널 로그에서도 같은 정보를 확인할 수 있으며, 여기에 유용한 추가 정보까지 함께 볼 수 있습니다.

```bash
sudo journalctl -k -b | grep -i 'command line'
```

```text
kernel: Kernel command line: BOOT_IMAGE=[...] net.ifnames=0 audit=1
kernel: Unknown kernel command line parameters "BOOT_IMAGE=(hd0,gpt3)/vmlinuz-6.12.0-211.34.1.el10_2.x86_64 biosdevname=0", will be passed to user space.
```

두 번째 줄에는 커널이 직접 해석하지 않은 인자들이 나열되며, 철자가 틀린 매개변수가 바로 이곳에 표시됩니다. 물론 사용자 공간으로 넘기기 위한 정상 인자(여기서는 `BOOT_IMAGE`와 `biosdevname=0`)도 원래 포함되어 있으므로 성급히 오해하지는 마세요. 하지만 방금 추가한 커널 매개변수가 이 줄에 나타난다면 커널이 해당 매개변수를 무시했다는 뜻입니다.

### GRUB 메뉴에서의 일회성 변경

GRUB 메뉴에서 `e` 키를 누르면 선택한 부팅 항목을 편집할 수 있습니다. `linux`로 시작하는 줄로 이동해 매개변수를 추가하거나 제거한 뒤 `Ctrl+X`(또는 `F10`)를 누르면 수정한 내용으로 부팅됩니다. 디스크에는 아무것도 기록되지 않으므로, 다음 재부팅에서는 원래 항목으로 그대로 돌아옵니다.

이 방법은 이 영역의 핵심 복구 기술이자, 연계 가이드에서 GRUB 비밀번호 설정을 다루는 이유이기도 합니다. 이 메뉴에 접근할 수 있는 사람이라면 누구나 `init=/bin/bash`를 덧붙여 인증 없이 root 셸을 얻을 수 있기 때문입니다.

**이 작업은 본 강의를 작성하면서 직접 실행하지 않았습니다.** 그래픽 콘솔이나 시리얼 콘솔이 필요한데 실습 머신에는 콘솔이 없고, 게다가 이 이미지의 `GRUB_TIMEOUT=0` 설정 때문에 메뉴가 표시될 대기 시간도 없습니다. 꼭 기억해야 할 차이는 저장 매체입니다. 메뉴 편집은 1회 부팅 동안 메모리에만 유지되지만, `grubby`와 `/etc/default/grub`은 디스크에 기록되어 재부팅 후에도 유지됩니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `/etc/default/grub`을 편집했는데 `/proc/cmdline`이 바뀌지 않음 | 설정을 재생성하지 않았거나, BLS 모드에서 `grub2-mkconfig`가 기존 항목을 수정하지 않기 때문: `grubby` 사용 필요 |
| `grubby --info=DEFAULT`에 매개변수가 보이지 않음 | `/etc/default/grub`만 수정한 상태 |
| 지금은 매개변수가 적용되어 있으나 커널 업데이트 후 사라짐 | 템플릿 파일이 갱신되지 않음: `/etc/default/grub`과 `/etc/kernel/cmdline` 확인 필요 |
| 매개변수가 `Unknown kernel command line parameters`에 나타남 | 오타 또는 사용자 공간용 매개변수 |
| 패키지 업데이트 후 변경 사항이 사라짐 | 자동 재생성되는 `grub.cfg`를 수동 편집함: `/etc/default/grub`을 통해 수정 필요 |
| 예상 경로에 `grub.cfg`가 없음 | BIOS와 UEFI에 따라 경로가 다름: `find /boot -name grub.cfg`로 확인 |
| 머신이 더 이상 부팅되지 않음 | `options` 줄에 `root=`가 빠졌거나 디스크·네트워크·init 관련 매개변수 오류: 콘솔 없이는 복구 불가하므로 재부팅 **전** 체계적 검증 필수 |

실습 내용을 모두 되돌리고 초기 상태로 원복하려면 다음 명령어를 실행합니다.

```bash
sudo grubby --update-kernel=ALL --remove-args="audit=1"
sudo cp /root/grub.bak /etc/default/grub
sudo grub2-mkconfig -o /boot/grub2/grub.cfg
sudo reboot
```

재부팅 후 다시 접속했을 때 `cat /proc/cmdline` 출력이 처음에 기록해 둔 값과 정확히 일치해야 합니다. 그것이 유일하게 중요한 최종 검증입니다.
