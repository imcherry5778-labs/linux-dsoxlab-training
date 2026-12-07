# 실습 — LUKS로 디스크 암호화

## 핵심 복습

[**LUKS를 이용한 디스크 암호화**](https://www.stephane-robert.info/en/docs/linux/storage/luks-encryption/) (영문)

LUKS는 블록 장치를 암호화합니다. 키가 없으면 데이터를 읽을 수 없습니다. 작업 순서는 항상 포맷 -> 열기 -> 매핑에 mkfs -> 마운트입니다. 재부팅 후 유지(영속성)는 `/dev/mapper/...` 매핑을 생성하는 `/etc/crypttab` 파일과 `/etc/fstab` 파일에 함께 선언합니다.

## 개념 및 실습 강의

아래 예제에서는 256 MiB 크기의 시연용 컨테이너 `/srv/archives.img` 파일을 `voute` 이름으로 열고 `/mnt/archives`에 마운트합니다. 실제 챌린지에서는 다른 장치, 다른 매핑 이름, 다른 마운트 지점, 다른 파일 시스템을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 절차와 원리를 익히는 것입니다.

> **`cryptsetup luksFormat` 명령은 대상 장치의 내용을 되돌릴 수 없게 완전히 파괴합니다.** 이 강의의 각 명령어를 실행하기 전에 `lsblk`와 `losetup -a`로 대상을 반드시 확인하고, 본인이 직접 만든 장치에만 작업하세요. 디스크를 잘못 선택하면 해당 디스크의 데이터가 모두 사라집니다.

### 현재 머신 상태 확인

사용할 도구는 `cryptsetup`입니다. 최소 설치 AlmaLinux 이미지에는 기본적으로 설치되어 있지 않습니다.

```bash
cryptsetup --version          # 설치 전에는 "command not found" 출력
sudo dnf -y install cryptsetup
```

설치하고 나면 버전과 함께 컴파일 시 포함된 기능 목록을 출력합니다.

```text
cryptsetup 2.8.1 flags: UDEV BLKID KEYRING FIPS KERNEL_CAPI PWQUALITY HW_OPAL
```

**`PWQUALITY`** 플래그를 기억해 두세요. 이 빌드는 너무 취약하다고 판단되는 패스프레이즈를 거부하며, 바로 아래에서 이를 직접 확인해 보겠습니다.

그런 다음 현재 어떤 장치가 존재하고 어떤 장치가 비어 있는지 확인합니다.

```bash
lsblk
sudo losetup -a
```

### 시연용 매체: 컨테이너 파일

실습을 위해 여유 디스크가 꼭 필요한 것은 아닙니다. LUKS는 `losetup`을 통해 커널에 블록 장치로 연결한 **파일**도 디스크와 똑같이 암호화할 수 있습니다.

```bash
sudo dd if=/dev/zero of=/srv/archives.img bs=1M count=256 status=none
sudo losetup --find --show /srv/archives.img
```

```text
/dev/loop1
```

`--find`는 사용 가능한 첫 번째 루프 번호를 선택하고, `--show`는 그 이름을 출력합니다. **이 장치 이름을 메모해 두세요. 이어지는 모든 작업의 대상이 됩니다.** 즉시 이 장치가 본인이 만든 파일만 가리키고 다른 것을 가리키지 않는지 확인하세요.

```bash
sudo losetup -a
lsblk
```

```text
/dev/loop1: [64516]:8590690 (/srv/archives.img)
```

```text
NAME    MAJ:MIN RM  SIZE RO TYPE  MOUNTPOINTS
loop1     7:1    0  256M  0 loop
```

### 볼륨 암호화: `luksFormat`

작업 순서는 고정되어 있습니다. **포맷, 열기, 매핑 위에 파일 시스템 생성, 마운트** 순서로 진행합니다. 파일 시스템은 항상 `/dev/mapper/...` 위에 생성해야 하며, 암호화된 원본 블록 장치 위에 직접 생성해서는 안 됩니다.

```bash
sudo cryptsetup luksFormat --type luks2 /dev/loop1
```

이 명령은 경고 메시지를 표시하고 대문자 확인 문구를 요구한 뒤 패스프레이즈를 두 번 입력받습니다.

```text
WARNING!
========
This will overwrite data on /dev/loop1 irrevocably.

Are you sure? (Type 'yes' in capital letters): Enter passphrase for /srv/archives.img:
Verify passphrase:
```

이 출력에서 두 가지 세부 사항을 읽어 낼 수 있습니다. 입력해야 하는 확인 문구는 반드시 대문자로 된 **`YES`여야** 하며, 소문자 `yes`는 받아들여지지 않습니다. 또한 두 번째 프롬프트가 `/dev/loop1`이 아니라 `/srv/archives.img`를 표시합니다. `cryptsetup`이 루프 장치 뒤에 연결된 실제 파일까지 추적해 보여 주므로, 올바른 매체를 대상으로 작업하고 있는지 자연스럽게 한 번 더 확인할 수 있습니다.

패스프레이즈 자체도 품질 검사를 거칩니다. 다섯 글자만 입력해 보면 다음과 같이 거부됩니다.

```text
Password quality check failed:
 The password is shorter than 8 characters
```

앞서 확인한 `PWQUALITY` 플래그가 작동한 결과입니다. `cryptsetup`은 검증을 `libpwquality`에 위임하며 8자 미만인 패스프레이즈는 거부합니다. 포맷은 실행되지 않으며 반환 코드는 `2`입니다.

포맷을 마치면 장치에 LUKS 서명이 기록됩니다.

```bash
sudo blkid /dev/loop1
```

```text
/dev/loop1: UUID="ce57a15e-cd9b-463b-975c-3a1c9b7b2736" TYPE="crypto_LUKS"
```

### 헤더 읽기: `luksDump`

생성한 구성을 막연히 추정하는 대신 실제로 증명해 주는 명령어입니다.

```bash
sudo cryptsetup luksDump /dev/loop1
```

```text
LUKS header information
Version:       	2
Epoch:         	3
Metadata area: 	16384 [bytes]
Keyslots area: 	16744448 [bytes]
UUID:          	ce57a15e-cd9b-463b-975c-3a1c9b7b2736
Label:         	(no label)

Data segments:
  0: crypt
	offset: 16777216 [bytes]
	length: (whole device)
	cipher: aes-xts-plain64
	sector: 512 [bytes]

Keyslots:
  0: luks2
	Key:        512 bits
	Cipher:     aes-xts-plain64
	Cipher key: 512 bits
	PBKDF:      argon2id
	Time cost:  54
	Memory:     136594
	Threads:    2
	AF stripes: 4000
	AF hash:    sha256
```

(일부 발췌: 솔트와 다이제스트 항목은 생략했습니다.)

별도 옵션을 지정하지 않았는데도 이 출력으로 다음 사항을 확인할 수 있습니다.

- **`Version: 2`**: 실제로 LUKS2 형식입니다. 연계 가이드에서 설명하듯 `cryptsetup` 2.1부터 기본 포맷으로 채택되었으며, 헤더를 이중으로 저장하고 키 슬롯을 최대 32개까지 지원합니다(LUKS1은 8개).
- **`aes-xts-plain64`** 및 **512비트 키**: XTS 모드는 두 개의 키를 사용하므로, 존재하지 않는 AES-512가 아니라 실제로는 AES-256 암호화입니다.
- 키 유도 함수 **`argon2id`**: GPU를 이용한 크래킹에 저항하도록 설계되었으며, LUKS1에서는 PBKDF2만 사용할 수 있었습니다. `Time cost`, `Memory`, `Threads` 값은 생성 시점의 머신 성능에 맞춰 자동 보정되며, 이 때문에 볼륨을 열 때 의도적으로 시간이 걸립니다.
- **`offset: 16777216 [bytes]`**: 실제 데이터는 시작 지점에서 **16 MiB** 뒤부터 시작합니다. 그 앞쪽 영역이 모두 헤더이며, 바로 이 크기가 다음 단계에서 나타나는 차이를 설명해 줍니다.

### 열기, 포맷, 마운트

```bash
sudo cryptsetup open /dev/loop1 voute
```

```text
Enter passphrase for /srv/archives.img:
```

복호화된 매핑이 `/dev/mapper/` 아래에 나타납니다.

```bash
lsblk
ls -l /dev/mapper/
```

```text
NAME    MAJ:MIN RM  SIZE RO TYPE  MOUNTPOINTS
loop1     7:1    0  256M  0 loop
└─voute 253:0    0  240M  0 crypt
```

```text
lrwxrwxrwx. 1 root root 7 Jul 22 12:39 voute -> ../dm-0
```

컨테이너 전체 크기는 256 MiB인데 매핑 크기는 **240 MiB**뿐입니다. 사라진 16 MiB가 바로 `luksDump`에서 확인한 헤더 크기입니다. 고정적으로 차지하는 영역이므로 실제 대용량 디스크에서는 미미하지만, 작은 컨테이너에서는 눈에 띄게 드러납니다.

`cryptsetup status`를 실행하면 열려 있는 매핑의 전체 정보를 확인할 수 있습니다.

```bash
sudo cryptsetup status voute
```

```text
/dev/mapper/voute is active.
  type:    LUKS2
  cipher:  aes-xts-plain64
  keysize: 512 [bits]
  key location: keyring
  device:  /dev/loop1
  loop:    /srv/archives.img
  sector size:  512 [bytes]
  offset:  32768 [512-byte units] (16777216 [bytes])
  size:    491520 [512-byte units] (251658240 [bytes])
  mode:    read/write
```

이제 남은 작업은 **매핑 위에** 파일 시스템을 생성하고 마운트하는 것입니다.

```bash
sudo mkfs.ext4 /dev/mapper/voute
sudo mkdir -p /mnt/archives
sudo mount /dev/mapper/voute /mnt/archives
findmnt -n /mnt/archives
```

```text
/mnt/archives /dev/mapper/voute ext4 rw,relatime,seclabel
```

두 개의 계층이 겹쳐진 구조가 `lsblk -f` 출력에 명확히 드러납니다.

```bash
lsblk -f /dev/loop1
```

```text
NAME    FSTYPE      FSVER LABEL UUID                                 FSAVAIL FSUSE% MOUNTPOINTS
loop1   crypto_LUKS 2           ce57a15e-cd9b-463b-975c-3a1c9b7b2736
└─voute ext4        1.0         ba884bb7-2159-4d7e-b126-ea2f11fc3318  202.9M     0% /mnt/archives
```

**서로 다른 두 개의 UUID가 존재하며, 이후 단계에서 이 구분이 매우 중요합니다.** 암호화된 컨테이너(`crypto_LUKS`)의 UUID는 `/etc/crypttab`에서 사용하고, 파일 시스템의 UUID는 UUID 기준으로 마운트할 때 `/etc/fstab`에서 사용합니다. 두 UUID를 혼동하는 것이 가장 흔한 실수입니다.

### 암호화가 실제로 보호하는지 확인하기

말로만 믿고 넘어갈 필요는 없습니다. 볼륨 안에 표시 문자열을 기록한 뒤 원본 컨테이너 파일에서 직접 검색해 보겠습니다.

```bash
echo "SECRET-DE-DEMONSTRATION-42" | sudo tee /mnt/archives/dossier.txt
sudo sync
sudo grep -c "SECRET-DE-DEMONSTRATION" /srv/archives.img
```

```text
0
```

볼륨이 **아직 마운트되어 있고** `cat`으로 파일을 문제없이 읽을 수 있는 상태인데도 검색 결과는 0건입니다. 검색 방법 자체에 문제가 없다는 점을 확실히 하기 위해 암호화하지 않은 컨테이너에 똑같은 테스트를 실행해 보면 일치하는 결과가 나옵니다.

```bash
sudo dd if=/dev/zero of=/srv/temoin.img bs=1M count=32 status=none
sudo mkfs.ext4 -q /srv/temoin.img
sudo mkdir -p /mnt/temoin && sudo mount -o loop /srv/temoin.img /mnt/temoin
echo "SECRET-DE-DEMONSTRATION-42" | sudo tee /mnt/temoin/dossier.txt >/dev/null
sudo sync && sudo umount /mnt/temoin
sudo grep -c "SECRET-DE-DEMONSTRATION" /srv/temoin.img
```

```text
1
```

평문 대조군에서는 해당 문자열이 검색되지만, 암호화된 컨테이너에서는 나오지 않습니다. 이제 볼륨을 닫아 보겠습니다.

```bash
sudo umount /mnt/archives
sudo cryptsetup close voute
lsblk -f /dev/loop1
```

```text
NAME  FSTYPE      FSVER LABEL UUID                                 FSAVAIL FSUSE% MOUNTPOINTS
loop1 crypto_LUKS 2           ce57a15e-cd9b-463b-975c-3a1c9b7b2736
```

파일 시스템과 그 UUID가 화면에서 사라졌습니다. 데이터는 그대로 남아 있지만 읽을 수 없는 상태이며, 키가 없으면 커널은 오직 `crypto_LUKS`만 인식합니다.

마운트 해제 순서는 예외 없이 지켜야 합니다. 아직 마운트된 볼륨을 닫으려 하면 다음과 같이 깔끔하게 실패합니다.

```bash
sudo cryptsetup close voute
```

```text
Device voute is still in use.
```

### 키 파일 추가 및 슬롯 관리

LUKS2는 여러 개의 독립적인 키를 *키 슬롯*(key slots)에 보관합니다. 여러 관리자에게 개별 접근 키를 부여한 뒤 다른 키에는 영향을 주지 않고 특정 키만 폐기할 수 있습니다. 아무것도 입력하지 않고 잠금을 해제하려면 패스프레이즈 대신 **키 파일**을 등록합니다.

```bash
sudo dd if=/dev/urandom of=/root/archives.key bs=512 count=4
sudo chmod 0400 /root/archives.key
sudo cryptsetup luksAddKey /dev/loop1 /root/archives.key
```

```text
Enter any existing passphrase:
```

이 프롬프트가 핵심을 말해 줍니다. 새 키를 **추가**하려면 이미 유효한 키를 알고 있어야 합니다. LUKS는 현재 접근 권한이 없는 볼륨에 새 키를 등록하는 것을 허용하지 않습니다.

`chmod 0400`은 형식적인 절차가 아닙니다. 이 파일은 패스프레이즈와 똑같이 볼륨을 열 수 있으므로, 누구나 읽을 수 있게 두면 암호화의 이점이 전부 사라집니다.

사용 중인 슬롯은 `luksDump`에서 확인할 수 있습니다.

```bash
sudo cryptsetup luksDump /dev/loop1 | grep -E "^  [0-9]+: luks2"
```

```text
  0: luks2
  1: luks2
```

이제 별도 입력 없이 볼륨을 열 수 있습니다.

```bash
sudo cryptsetup open /dev/loop1 voute --key-file /root/archives.key
```

나머지 키 관리 작업도 같은 원리를 따릅니다.

```bash
sudo cryptsetup luksAddKey    /dev/loop1        # 패스프레이즈 추가
sudo cryptsetup luksChangeKey /dev/loop1        # 패스프레이즈 변경
sudo cryptsetup luksRemoveKey /dev/loop1        # 입력한 패스프레이즈 삭제
sudo cryptsetup luksKillSlot  /dev/loop1 2      # 2번 슬롯 삭제
```

`luksKillSlot` 역시 삭제 대상 슬롯의 키가 아닌 **다른** 유효한 키를 요구하므로, 아래처럼 `--key-file`을 함께 지정합니다.

```bash
sudo cryptsetup luksKillSlot /dev/loop1 2 --key-file /root/archives.key
sudo cryptsetup luksDump /dev/loop1 | grep -E "^  [0-9]+: luks2"
```

```text
  0: luks2
  1: luks2
```

### 헤더 백업과 그 중요성

헤더에는 암호화된 마스터 키가 담겨 있습니다. **헤더가 유실되거나 손상되면 올바른 패스프레이즈를 알고 있어도 데이터는 영구히 복구할 수 없습니다.** 장치 시작 부분에 실수로 데이터를 덮어쓰기만 해도 이런 일이 발생하며, 매핑 대신 암호화된 원본 장치에 `mkfs`를 실행할 때 일어나는 사고가 바로 이것입니다.

```bash
sudo mkdir -p /root/secours
sudo cryptsetup luksHeaderBackup /dev/loop1 --header-backup-file /root/secours/archives-header.img
sudo ls -l --block-size=M /root/secours/archives-header.img
```

```text
-r--------. 1 root root 16M Jul 22 12:44 /root/secours/archives-header.img
```

`luksDump`에서 확인한 헤더 크기 그대로 16 MiB입니다. `cryptsetup`이 파일 권한을 자동으로 `0400`으로 생성한다는 점도 눈여겨보세요. 이 파일이 민감하다는 사실을 도구 자체가 알고 있기 때문입니다.

얼마나 민감한지 직접 확인해 보겠습니다. 연계 가이드에서는 헤더 백업 이후에 폐기한 패스프레이즈라도 **백업 시점에 유효했던** 패스프레이즈라면 백업 헤더를 통해 여전히 사용할 수 있다고 경고합니다. 먼저 0번 슬롯의 패스프레이즈를 삭제합니다.

```bash
sudo cryptsetup luksRemoveKey /dev/loop1
sudo cryptsetup luksDump /dev/loop1 | grep -E "^  [0-9]+: luks2"
sudo cryptsetup open --test-passphrase /dev/loop1
```

```text
  1: luks2
```

```text
No key available with this passphrase.
```

0번 슬롯이 확실히 사라졌고 해당 패스프레이즈는 더 이상 쓸 수 없습니다. 이제 삭제 전에 받아 둔 헤더 백업을 복원해 보겠습니다.

```bash
sudo cryptsetup luksHeaderRestore /dev/loop1 --header-backup-file /root/secours/archives-header.img
sudo cryptsetup luksDump /dev/loop1 | grep -E "^  [0-9]+: luks2"
sudo cryptsetup open --test-passphrase /dev/loop1 ; echo "rc=$?"
```

```text
  0: luks2
  1: luks2
```

```text
rc=0
```

"폐기된" 패스프레이즈로 볼륨이 다시 열립니다. **따라서 `luksRemoveKey`는 오래된 헤더 백업에 대해서는 아무런 보호 효과도 제공하지 못합니다.** 헤더 백업은 실제 데이터와 똑같은 수준으로 취급해 암호화하고 오프라인에 보관하며, 기한이 지나면 즉시 파기하세요.

한편 `--test-passphrase` 옵션도 함께 기억해 둘 가치가 있습니다. 매핑을 생성하지 않고 키의 유효성만 검증하므로 가장 안전한 진단 도구입니다.

### 부팅 시 잠금 해제: `crypttab` 설정 후 `fstab` 설정

두 파일은 역할이 명확히 다릅니다. **`/etc/crypttab` 파일이 매핑을 생성하고**, **`/etc/fstab` 파일이 그 매핑을 마운트합니다**. 암호화된 원본 장치를 `fstab`에 직접 적어서는 절대 안 됩니다.

`crypttab` 항목은 매핑 이름, 장치, 키, 옵션의 네 개 필드로 구성됩니다.

```bash
sudo cryptsetup luksUUID /dev/loop1
```

```text
ce57a15e-cd9b-463b-975c-3a1c9b7b2736
```

```text title="/etc/crypttab"
voute UUID=ce57a15e-cd9b-463b-975c-3a1c9b7b2736 /root/archives.key luks
```

세 번째 필드는 키 파일의 경로입니다. 이 자리에 **`none`** 키워드를 입력하면 부팅 시 대화형으로 패스프레이즈를 요청합니다.

```text title="/etc/fstab"
/dev/mapper/voute /mnt/archives ext4 defaults,nofail 0 2
```

**`nofail`** 옵션은 볼륨이 연결되어 있지 않거나 잠금이 해제되지 않았더라도 부팅이 멈추지 않도록 막아 주므로, 이동식 매체에서는 필수입니다.

설정을 테스트하기 위해 재부팅할 필요는 없습니다. `systemd`는 `crypttab`의 각 줄마다 유닛을 자동 생성하므로, 이 유닛을 수동으로 시작해 검증할 수 있습니다.

```bash
sudo systemctl daemon-reload
sudo systemctl start systemd-cryptsetup@voute.service
sudo systemctl is-active systemd-cryptsetup@voute.service
ls -l /dev/mapper/voute
```

```text
active
lrwxrwxrwx. 1 root root 7 Jul 22 12:44 /dev/mapper/voute -> ../dm-0
```

`cryptsetup open`을 직접 입력하지 않았는데도 매핑이 생성되었습니다. `crypttab` 항목이 제대로 작동했다는 증거입니다. 이어서 마운트 지점만 지정해 `mount`가 `fstab`을 읽어 마운트하도록 테스트합니다.

```bash
sudo mount /mnt/archives
findmnt -n /mnt/archives
```

```text
/mnt/archives /dev/mapper/voute ext4 rw,relatime,seclabel
```

자동 생성된 유닛의 내용은 매우 유익하며, 별도 도구 없이 바로 읽어 볼 수 있습니다.

```bash
sudo systemctl cat systemd-cryptsetup@voute.service
```

```text
# /run/systemd/generator/systemd-cryptsetup@voute.service
# Automatically generated by systemd-cryptsetup-generator
...
SourcePath=/etc/crypttab
RequiresMountsFor=/root/archives.key
BindsTo=dev-disk-by\x2duuid-ce57a15e\x2dcd9b\x2d463b\x2d975c\x2d3a1c9b7b2736.device
```

여기서 세 가지 교훈을 얻을 수 있습니다. 첫째, 이 유닛은 `/run/` 아래에 생성되며 **`daemon-reload`를 실행할 때마다 다시 만들어집니다.** 따라서 유닛 파일을 직접 수정하지 말고 `crypttab`을 수정하세요. 둘째, 키 파일에 걸린 `RequiresMountsFor` 지시어는 잠금 해제 시점에 키 파일이 **이미 마운트된** 파일 시스템 위에 있어야 함을 요구합니다. 즉, 열어야 할 암호화 볼륨 자체 안에 키 파일을 둘 수는 없습니다. 셋째, `BindsTo`는 `crypttab`의 UUID가 `/dev/disk/by-uuid/`를 통해 해석된다는 사실을 보여 줍니다. UUID에 오타가 하나라도 있으면 유닛은 결코 나타나지 않을 장치를 끝없이 기다리게 됩니다.

연계 가이드는 이 실습 환경에서는 검증할 수 없는 한 가지 절차를 추가로 안내합니다. 설정을 변경한 뒤에는 부팅 초기 단계에서도 잠금 해제가 동작하도록 **initramfs를 재생성**해야 하며, RHEL 및 AlmaLinux에서는 `sudo dracut --force`, Debian 및 Ubuntu에서는 `sudo update-initramfs -u` 명령을 사용합니다. 루트 파일 시스템이 마운트되기 전에 볼륨을 열어야 하는 상황이라면 반드시 필요한 과정입니다.

### LUKS가 보호하지 않는 영역

LUKS는 **저장 상태**(at rest)의 데이터를 보호합니다. 볼륨의 잠금이 해제되어 마운트되고 나면, 위에서 원본 콘텐츠는 읽을 수 없었음에도 단순한 `cat`으로 파일이 읽혔듯 권한이 있는 모든 프로세스에는 파일이 평문으로 보입니다. 즉, LUKS는 디스크 도난에 대한 방어 수단이지 실행 중인 시스템에 침입한 공격자를 막는 수단은 아닙니다.

암호화는 적용 단위의 문제이기도 합니다. LUKS는 **볼륨 전체**를 암호화하므로 디스크, 파티션, 스왑 공간에 적합합니다. 클라우드와 동기화하는 특정 하위 디렉터리만 암호화하려면 연계 가이드에서 안내하듯 `gocryptfs` 같은 파일 단위 도구를 사용하는 편이 좋으며, 지원이 중단된(deprecated) `eCryptfs`는 권장하지 않습니다.

성능 비용 측면에서는 AES-NI 하드웨어 가속 덕분에 디스크 속도와 비교하면 오버헤드가 무시할 만한 수준입니다. 스토리지를 건드리지 않고 명령어 한 줄로 성능을 측정할 수 있습니다.

```bash
cryptsetup benchmark
```

```text
argon2id     52 iterations, 127546 memory, 4 parallel threads (CPUs) for 256-bit key (requested 2000 ms time)
#     Algorithm |       Key |      Encryption |      Decryption
        aes-cbc        256b      1298.5 MiB/s      5603.4 MiB/s
        aes-xts        256b      8087.8 MiB/s      8237.9 MiB/s
        aes-xts        512b      7439.7 MiB/s      7696.7 MiB/s
    serpent-xts        512b       778.5 MiB/s       789.7 MiB/s
```

(이 실습 VM에서 측정한 일부 발췌 결과입니다.) 기본값으로 선택되는 512비트 키 기반 `aes-xts`는 초당 수 기가바이트 속도를 유지하는 반면, `serpent-xts`는 그보다 10배 낮은 수준에 머뭅니다. 기본 설정은 안전할 뿐만 아니라 속도도 가장 빠릅니다.

마지막으로 알아 두어야 할 설정이 있습니다. 암호화된 볼륨에서는 **TRIM**이 기본적으로 비활성화되어 있으며, 실제로 앞선 `cryptsetup status` 출력에서도 `discards` 플래그가 보이지 않습니다. 이를 활성화(`cryptsetup open --allow-discards` 또는 `crypttab`의 `discard` 옵션)하면 SSD 성능은 좋아지지만, 물리적 수준에서 어떤 블록이 사용 중인지가 노출됩니다. 민감한 시스템에서는 비활성화 상태로 두세요.

마지막으로 연계 가이드는 머신이 Tang 서버에 연결할 수 있는 동안 키를 네트워크로 직접 전송하지 않고도 볼륨을 자동으로 잠금 해제하는 **NBDE**(Clevis와 Tang), 그리고 **TPM2**에 바인딩하는 방식을 소개합니다. 이 VM에는 `clevis`와 `tang` 패키지가 설치되어 있지 않으므로, 이 부분은 실습이 아닌 참고 읽기 자료로 이해하세요.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `Password quality check failed: The password is shorter than 8 characters` | `cryptsetup`이 `PWQUALITY` 기능과 함께 빌드되어 최소 8자 이상이 필요함 |
| `No key available with this passphrase` | 잘못된 패스프레이즈이거나 삭제된 슬롯: `luksDump`와 `open --test-passphrase`로 확인 |
| `Device voute already exists` | 매핑이 이미 열려 있음: 다시 열기 전에 `cryptsetup close voute` 실행 |
| `Device voute is still in use` | 볼륨이 아직 마운트되어 있음: `umount`로 마운트 해제 후 `close` 실행 |
| `luksAddKey`가 완료되지 않음 | 새 키를 등록하려면 **이미 유효한** 키를 먼저 제공해야 함 |
| 매핑 크기가 원본 장치보다 작음 | 정상 동작: LUKS2 헤더가 앞쪽 16 MiB를 차지함 |
| `mkfs` 실행 후 볼륨이 손상됨 | `/dev/mapper/...`가 아니라 원본 블록 장치에 파일 시스템을 생성함 |
| 부팅 시 볼륨 잠금이 해제되지 않음 | `crypttab` 항목이 누락되었거나 오류가 있음, 또는 initramfs 미재생성(`dracut --force`) |
| `systemd-cryptsetup@…` 유닛이 대기 상태에 머무름 | `crypttab`의 UUID와 일치하는 장치가 없음: `cryptsetup luksUUID` 결과와 비교 |
| 부팅 시 키 파일을 찾을 수 없음 | 해당 시점에 아직 마운트되지 않은 파일 시스템에 키 파일이 위치함 |
| 헤더 사고 이후 데이터를 읽을 수 없음 | `cryptsetup luksHeaderRestore`로 헤더 백업 복원 |
| 볼륨을 여는 속도가 느림 | `argon2id`가 무차별 대입 공격 방어를 위해 의도적으로 RAM과 CPU를 소모함 |

모든 구성을 원복하고 처음부터 다시 시작하려면 다음 명령을 실행하세요.

```bash
sudo umount /mnt/archives
sudo systemctl stop systemd-cryptsetup@voute.service   # 또는: sudo cryptsetup close voute
sudo sed -i '/^voute /d' /etc/crypttab
sudo sed -i '\|^/dev/mapper/voute |d' /etc/fstab
sudo systemctl daemon-reload
sudo losetup -d /dev/loop1
sudo rm -f /srv/archives.img /root/archives.key /root/secours/archives-header.img
sudo rmdir /root/secours /mnt/archives
```

`losetup -d`는 결코 사소한 단계가 아닙니다. 이 명령을 생략하면 루프 장치가 이미 삭제된 파일에 연결된 채로 남아 재부팅 전까지 장치 번호를 계속 차지합니다. `lsblk`, `sudo losetup -a`, `sudo dmsetup ls`로 초기 상태로 깨끗이 돌아왔는지 확인하세요.
