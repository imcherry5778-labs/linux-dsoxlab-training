# 실습 — 하드 링크와 심볼릭 링크

## 핵심 복습

[**하드 링크와 심볼릭 링크 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/navigate-filesystem/hard-symbolic-links/) (영문)

**하드 링크**(`ln target name`)는 같은 inode에 붙이는 또 하나의 이름입니다. 동일한 데이터를 가리키며 링크 수가 증가하고, 원본 이름을 삭제해도 데이터는 그대로 유지됩니다. 반면 **심볼릭 링크**(`ln -s target name`)는 대상을 가리키는 경로 문자열을 저장합니다. 서로 다른 파일 시스템을 가로질러 연결하거나 디렉터리를 가리킬 수 있지만, 대상이 이동하면 링크가 끊어집니다. `ls -li` 명령을 사용하면 inode 번호와 링크 수를 함께 확인할 수 있습니다.

## 개념 및 실습 강의

아래 예제에서는 `~/atelier-liens` 디렉터리에서 `rapport.log` 파일과 `stock/archives` 디렉터리를 대상으로 실습합니다. 실제 챌린지에서는 다른 디렉터리에 다른 이름으로 링크를 만들도록 요구합니다. 이 강의의 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 시스템의 동작을 직접 관찰하는 법을 익히는 것입니다.

이 페이지의 모든 출력 결과는 AlmaLinux 10(`coreutils 9.5`, **XFS** 파일 시스템) 환경에서 기록한 것입니다. 여러분의 머신에서는 inode 번호가 다르게 표시될 것입니다. 중요한 것은 숫자 자체가 아니라 본문에서 설명하는 대로 두 번호가 **같은지**, 아니면 **다른지** 확인하는 것입니다.

### 시연 환경 구성

```bash
mkdir -p ~/atelier-liens
cd ~/atelier-liens
printf "ligne 1 du rapport\nligne 2 du rapport\n" > rapport.log
ls -li
```

```text
total 4
309333 -rw-r--r--. 1 ansible ansible 38 Jul 22 13:58 rapport.log
```

`ls`의 **`-i` 옵션**은 출력 맨 앞에 첫 번째 열로 **inode 번호**를 추가합니다. 이 번호가 파일 시스템에서 파일을 식별하는 진짜 ID입니다. `rapport.log`라는 이름은 그 inode를 가리키는 디렉터리 항목일 뿐입니다.

권한 열 바로 뒤에 나오는 숫자(여기서는 `1`)는 연계 가이드의 `ls -l` 범례에서도 설명하듯 **링크 수**입니다. 이 두 열을 꼭 기억해 두세요. 이 실습 전체가 바로 이 두 열을 중심으로 전개됩니다.

### 하드 링크: 같은 inode를 가리키는 두 번째 이름

```bash
ln rapport.log journal-dur.log
ls -li
```

```text
total 8
309333 -rw-r--r--. 2 ansible ansible 38 Jul 22 13:58 journal-dur.log
309333 -rw-r--r--. 2 ansible ansible 38 Jul 22 13:58 rapport.log
```

두 줄이 출력되지만 **inode 번호는 단 하나**, 양쪽 모두 `309333`입니다. 링크 수는 `1`에서 `2`로 늘었습니다. 파일이 복사된 것이 아닙니다. 이제 두 개의 이름이 똑같은 파일 하나를 가리키고 있습니다. `stat` 명령으로 확인하면 이 사실이 더욱 분명하게 드러납니다.

```bash
stat rapport.log journal-dur.log
```

```text
  File: rapport.log
  Size: 38        	Blocks: 8          IO Block: 4096   regular file
Device: 252,4	Inode: 309333      Links: 2
Access: (0644/-rw-r--r--)  Uid: ( 1001/ ansible)   Gid: ( 1001/ ansible)
...
  File: journal-dur.log
  Size: 38        	Blocks: 8          IO Block: 4096   regular file
Device: 252,4	Inode: 309333      Links: 2
Access: (0644/-rw-r--r--)  Uid: ( 1001/ ansible)   Gid: ( 1001/ ansible)
```

`Device`, `Inode`, `Links`, 권한, 소유자가 모두 같습니다. 오직 `File` 필드만 다른데, 파일 이름만이 inode 내부에 저장되지 않는 정보이기 때문입니다.

따라서 한쪽 이름으로 내용을 쓰면 다른 쪽 이름으로 그대로 읽히고, 한쪽 이름으로 속성을 바꾸면 다른 쪽에도 똑같이 반영됩니다.

```bash
echo "ligne 3 ajoutee par le lien" >> journal-dur.log
cat rapport.log
```

```text
ligne 1 du rapport
ligne 2 du rapport
ligne 3 ajoutee par le lien
```

```bash
chmod 640 journal-dur.log
ls -l rapport.log journal-dur.log
```

```text
-rw-r-----. 2 ansible ansible 66 Jul 22 13:58 journal-dur.log
-rw-r-----. 2 ansible ansible 66 Jul 22 13:58 rapport.log
```

`chmod`는 한 이름에만 실행했는데 두 이름의 권한이 모두 바뀌었습니다. 권한 정보는 이름이 아니라 inode에 저장되어 있기 때문입니다.

### 링크 수와 데이터의 생존

이름 하나를 삭제한다고 해서 파일이 곧바로 지워지는 것은 아닙니다. 삭제는 링크 수를 **1 감소**시킬 뿐이며, 실제 데이터는 링크 수가 0이 될 때 비로소 해제됩니다.

```bash
rm rapport.log
ls -li
cat journal-dur.log
```

```text
total 4
309333 -rw-r-----. 1 ansible ansible 66 Jul 22 13:58 journal-dur.log
ligne 1 du rapport
ligne 2 du rapport
ligne 3 ajoutee par le lien
```

원본 이름은 사라졌지만 inode `309333`과 그 안의 세 줄은 그대로 남아 있고, 링크 수만 다시 `1`로 줄어들었습니다. 바로 이 성질이 하드 링크와 단순 포인터를 가르는 결정적인 차이입니다. 하드 링크에는 원본 이름과 보조 이름의 구분이 없으며, **완전히 대등한 지위의 두 이름**이 존재할 뿐입니다.

살아남은 이름에서 지웠던 원래 이름을 다시 만들고, 이어서 반대쪽 이름을 지울 수도 있습니다.

```bash
ln journal-dur.log rapport.log
ls -li
```

```text
total 8
309333 -rw-r-----. 2 ansible ansible 66 Jul 22 13:58 journal-dur.log
309333 -rw-r-----. 2 ansible ansible 66 Jul 22 13:58 rapport.log
```

```bash
rm journal-dur.log
ls -li
```

```text
total 4
309333 -rw-r-----. 1 ansible ansible 66 Jul 22 13:58 rapport.log
```

링크 수는 늘었다가 줄어들고, inode 번호는 전혀 바뀌지 않습니다.

### 심볼릭 링크: inode가 아니라 경로

```bash
ln -s rapport.log courant.log
ls -li
```

```text
total 4
309334 lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
309333 -rw-r-----. 1 ansible ansible 66 Jul 22 13:58 rapport.log
```

하드 링크와 비교했을 때 네 가지 차이가 한눈에 드러납니다.

1. **서로 다른 inode**(`309334`와 `309333`)를 가집니다. 심볼릭 링크는 고유한 유형을 지닌 독립된 파일입니다.
2. 줄 맨 앞 문자가 `-`가 아니라 `l`입니다. 파일 유형이 "심볼릭 링크"임을 뜻합니다.
3. 표시되는 권한은 언제나 모두에게 `rwxrwxrwx`입니다.
4. `ls -l` 출력에서 화살표 뒤에 **대상**이 표시되며, 대상 파일 크기는 66바이트인데 링크의 **크기는 11**입니다.

11은 문자열 `rapport.log`의 글자 수와 정확히 일치합니다. 심볼릭 링크는 그 경로 문자열 외에 아무것도 담고 있지 않습니다.

```bash
ln -s /home/ansible/atelier-liens/rapport.log absolu.log
ls -l courant.log absolu.log
```

```text
lrwxrwxrwx. 1 ansible ansible 39 Jul 22 13:58 absolu.log -> /home/ansible/atelier-liens/rapport.log
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
```

`/home/ansible/atelier-liens/rapport.log`는 39글자, `rapport.log`는 11글자입니다. 심볼릭 링크의 크기는 **그 안에 저장된 경로 문자열의 길이 자체**입니다.

`ls`를 거치지 않고 이 경로를 읽어 내는 데에는 서로 보완적인 두 명령을 사용합니다.

```bash
readlink courant.log        # 저장된 경로 그대로 출력
readlink -f courant.log     # 모든 링크를 해석한 최종 경로 출력
```

```text
rapport.log
/home/ansible/atelier-liens/rapport.log
```

링크 자체와 링크 대상의 정보를 각각 확인하려면 `stat`을 `-L` 없이, 그리고 `-L`을 붙여 실행합니다.

```bash
stat -c  "%N | type=%F | taille=%s | inode=%i" courant.log
stat -Lc "%N | type=%F | taille=%s | inode=%i" courant.log
```

```text
'courant.log' -> 'rapport.log' | type=symbolic link | taille=11 | inode=309334
'courant.log' | type=regular file | taille=66 | inode=309333
```

`-L`이 없으면 `stat`은 **링크 자체**를 보여 주고, `-L`을 붙이면 **대상 파일**을 보여 줍니다. `cat`, `cp`, `grep`, `chmod` 같은 대부분의 명령은 `stat -L`처럼 기본적으로 링크를 따라갑니다.

그래서 링크에 표시되는 `rwxrwxrwx` 권한은 실제 접근 제어에 아무 역할도 하지 않습니다. 접근 가능 여부를 결정하는 것은 대상 파일의 권한입니다.

```bash
chmod 600 courant.log
ls -l courant.log rapport.log
```

```text
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
-rw-------. 1 ansible ansible 66 Jul 22 13:58 rapport.log
```

`chmod`는 링크를 통과해 `rapport.log`의 권한을 변경했고, 링크 자체는 변하지 않았습니다. 링크 자체를 대상으로 삼기 위해 존재하는 `chmod -h` 역시 Linux에서는 아무것도 바꾸지 않으며, 아무 효과 없이 성공으로 종료합니다.

```bash
chmod -h 777 courant.log ; echo "rc=$?"
ls -l courant.log
```

```text
rc=0
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
```

따라서 심볼릭 링크의 권한을 조정해 보안을 강화하려 시도하지 마세요. 그 권한 표시는 장식일 뿐입니다.

### 끊어진 링크(dangling link)와 탐지 방법

심볼릭 링크는 경로 문자열만 담고 있으므로, 그 경로가 더 이상 유효하지 않게 되면 허공을 가리키게 됩니다. 이를 **끊어진 링크**(dangling link)라고 합니다.

```bash
mv rapport.log rapport-2026.log
ls -l
```

```text
total 4
lrwxrwxrwx. 1 ansible ansible 39 Jul 22 13:58 absolu.log -> /home/ansible/atelier-liens/rapport.log
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
-rw-------. 1 ansible ansible 66 Jul 22 13:58 rapport-2026.log
```

일반 `ls -l` 텍스트 출력만으로는 링크가 끊어졌다는 신호가 보이지 않으며, 두 링크 모두 여전히 대상을 당당하게 표시합니다. 문제는 실제로 링크를 사용할 때 드러납니다.

```bash
cat courant.log ; echo "rc=$?"
```

```text
cat: courant.log: No such file or directory
rc=1
```

오류 메시지가 다소 헷갈릴 수 있습니다. 없는 것은 `courant.log`가 아니라 그 링크가 가리키는 대상입니다. 셸의 조건 검사는 이 둘을 정확히 구분합니다.

```bash
test -e courant.log && echo "-e vrai" || echo "-e faux"
test -L courant.log && echo "-L vrai" || echo "-L faux"
```

```text
-e faux
-L vrai
```

**`-e` 옵션**은 링크 **끝에 있는 대상**을 검사하고, **`-L` 옵션**은 링크 자체를 검사합니다. 따라서 하나의 항목이 동시에 "존재하지 않음"이면서 "존재함"으로 판정될 수 있습니다.

디렉터리 트리 전체를 훑으며 찾아낼 때는 `find`의 전용 옵션을 사용합니다.

```bash
find . -type l                       # 모든 심볼릭 링크
find . -xtype l                      # 끊어진 링크만 출력
find . -xtype l -printf "%p -> %l\n" # 저장된 경로와 함께 출력
```

```text
./courant.log
./absolu.log
./courant.log -> rapport.log
./absolu.log -> /home/ansible/atelier-liens/rapport.log
```

`-xtype l`은 점검(audit)할 때 반드시 기억해 둘 옵션입니다. 오직 끊어진 링크만 골라내어 보여 줍니다. 대상을 원래 자리로 되돌리면 아무것도 출력되지 않습니다.

```bash
mv rapport-2026.log rapport.log
find . -xtype l
```

```text
```

### 상대 경로와 절대 경로: 무엇이 언제 끊어지는가

상대 경로 심볼릭 링크는 명령을 실행한 디렉터리가 아니라 **링크 파일이 위치한 디렉터리를 기준으로** 해석됩니다. 따라서 링크 자체를 다른 곳으로 옮기기만 해도 상대 경로 링크는 끊어지지만, 절대 경로 링크는 그대로 유지됩니다.

```bash
mkdir -p sous-dossier
mv courant.log absolu.log sous-dossier/
cd sous-dossier
ls -l
```

```text
total 0
lrwxrwxrwx. 1 ansible ansible 39 Jul 22 13:58 absolu.log -> /home/ansible/atelier-liens/rapport.log
lrwxrwxrwx. 1 ansible ansible 11 Jul 22 13:58 courant.log -> rapport.log
```

```bash
cat courant.log  >/dev/null ; echo "courant rc=$?"
cat absolu.log   >/dev/null ; echo "absolu  rc=$?"
```

```text
cat: courant.log: No such file or directory
courant rc=1
absolu  rc=0
```

두 방식은 각각 적합한 용도가 다릅니다.

- **상대 경로** 링크는 링크와 대상을 **통째로 함께** 옮길 때(디렉터리 트리 전체를 다른 곳에 복사하거나 마운트 지점이 바뀔 때) 유지됩니다.
- **절대 경로** 링크는 **링크 파일만 단독으로** 옮길 때 유지되지만, 전체 디렉터리 트리가 다른 경로에 다시 마운트되면 끊어집니다.

### 하드 링크의 한계

여기서부터 하드 링크와 심볼릭 링크는 더 이상 서로 대체할 수 없게 됩니다. 하드 링크는 inode를 직접 가리키는 디렉터리 항목이므로, 그 inode에 접근할 수 있는 범위 안에서만 존재할 수 있습니다.

**첫 번째 한계: 디렉터리에는 하드 링크를 만들 수 없습니다.**

```bash
mkdir -p stock/archives
ln stock/archives archives-dur ; echo "rc=$?"
sudo ln stock/archives archives-dur ; echo "rc=$?"
```

```text
ln: stock/archives: hard link not allowed for directory
rc=1
ln: stock/archives: hard link not allowed for directory
rc=1
```

이 거부는 커널 차원의 제약이므로 `sudo`를 붙여도 달라지지 않습니다. 그 이유는 시스템이 이미 사용하고 있는 디렉터리의 링크 수에서 확인할 수 있습니다.

```bash
mkdir -p stock/archives/2025 stock/archives/2026
stat -c "%n : %h liens, inode %i" stock/archives stock/archives/. stock/archives/2025/..
```

```text
stock/archives : 4 liens, inode 25672520
stock/archives/. : 4 liens, inode 25672520
stock/archives/2025/.. : 4 liens, inode 25672520
```

세 경로가 모두 하나의 동일한 inode를 가리킵니다. 디렉터리는 **기본 링크 2개**(상위 디렉터리에 있는 자신의 이름과 자기 안의 `.`)에 더해 **하위 디렉터리 하나당 1개씩**(각 하위 디렉터리의 `..`)을 가집니다. 여기서는 2 + 2 = 4입니다. 디렉터리에 임의의 하드 링크를 허용하면 어떤 탐색 프로그램도 빠져나올 수 없는 순환 고리(loop)가 만들어질 수 있기 때문입니다.

**두 번째 한계: 서로 다른 파일 시스템 사이에는 하드 링크를 만들 수 없습니다.** inode 번호는 하나의 파일 시스템 내부에서만 의미를 가집니다. 서로 다른 두 디스크에 있는 전혀 무관한 파일 두 개가 똑같은 inode 번호를 가질 수도 있습니다.

> 아래 명령은 `/dev/vdb`의 내용을 **모두 지웁니다**. 실행하기 전에 `lsblk`로 이 디스크가 실제로 비어 있고 마운트 지점이 없는지 반드시 확인하세요.

```bash
sudo mkfs.xfs -q -L ANNEXE /dev/vdb
sudo mkdir -p /mnt/annexe
sudo mount /dev/vdb /mnt/annexe
sudo chown "$USER":"$USER" /mnt/annexe
df -hT /mnt/annexe /
```

```text
Filesystem     Type  Size  Used Avail Use% Mounted on
/dev/vdb       xfs   2.0G   71M  1.9G   4% /mnt/annexe
/dev/vda4      xfs   8.8G  1.1G  7.7G  13% /
```

이제 각자 고유한 inode 테이블을 가진 두 개의 파일 시스템이 마운트되었습니다. 한쪽에서 다른 쪽으로 하드 링크를 만들려 하면 반드시 알아볼 수 있어야 하는 오류 메시지와 함께 실패합니다.

```bash
cd ~/atelier-liens
ln rapport.log /mnt/annexe/rapport-dur.log ; echo "rc=$?"
```

```text
ln: failed to create hard link '/mnt/annexe/rapport-dur.log' => 'rapport.log': Invalid cross-device link
rc=1
```

**`Invalid cross-device link`** — "이 두 경로는 같은 파일 시스템 위에 있지 않습니다"라는 뜻의 정확한 오류 메시지입니다. 반면 심볼릭 링크는 경로 문자열만 저장하므로 아무 문제 없이 생성됩니다.

```bash
ln -s /home/ansible/atelier-liens/rapport.log /mnt/annexe/rapport-lien.log
cat /mnt/annexe/rapport-lien.log
```

```text
ligne 1 du rapport
ligne 2 du rapport
ligne 3 ajoutee par le lien
```

오류 메시지의 "device"라는 단어는 `stat`이 출력하는 장치 번호를 가리킵니다.

```bash
cp ~/atelier-liens/rapport.log /mnt/annexe/rapport-copie.log
stat -c "%n : device %D, inode %i, liens %h" ~/atelier-liens/rapport.log /mnt/annexe/rapport-copie.log
```

```text
/home/ansible/atelier-liens/rapport.log : device fc04, inode 309333, liens 1
/mnt/annexe/rapport-copie.log : device fc10, inode 132, liens 1
```

두 파일의 `device` 번호가 다르므로 두 파일 사이에는 하드 링크를 만들 수 없습니다. 이 경계는 `mv`의 동작 방식도 함께 설명해 줍니다. `mv`는 같은 파일 시스템 안에서는 디렉터리 항목 이름만 바꾸지만, 파일 시스템 경계를 넘어가면 파일을 복사한 뒤 원본을 삭제해야 합니다.

```bash
echo x > f.txt ; stat -c "avant    : inode %i" f.txt
mv f.txt g.txt ; stat -c "meme fs  : inode %i" g.txt
mv g.txt /mnt/annexe/h.txt ; stat -c "autre fs : inode %i" /mnt/annexe/h.txt
```

```text
avant    : inode 17458674
meme fs  : inode 17458674
autre fs : inode 134
```

같은 파일 시스템에서의 이름 변경은 inode를 유지하지만, 다른 파일 시스템으로 이동하면 새로운 inode가 만들어집니다.

**세 번째 한계(덜 알려져 있지만 중요): 커널이 하드 링크를 보호합니다.** 최신 Linux 배포판에서는 자신이 소유하지 않았고 쓰기 권한도 없는 파일에 하드 링크를 만들 수 없습니다.

```bash
sysctl fs.protected_hardlinks fs.protected_symlinks
ln /etc/hostname /tmp/hostname-dur ; echo "rc=$?"
```

```text
fs.protected_hardlinks = 1
fs.protected_symlinks = 1
ln: failed to create hard link '/tmp/hostname-dur' => '/etc/hostname': Operation not permitted
rc=1
```

대상 디렉터리에 쓰기 권한이 있는데도 `ln`에서 `Operation not permitted` 오류가 난다면, 다른 곳을 뒤지기 전에 이 커널 매개변수부터 떠올리세요.

**마지막으로, 하드 링크는 대상 파일이 이미 존재해야 하지만**, 심볼릭 링크는 대상 파일이 존재하는지 전혀 신경 쓰지 않습니다.

```bash
ln absent.log copie.log ; echo "rc=$?"
ln -s absent.log futur.log ; echo "rc=$?"
ls -l futur.log
```

```text
ln: failed to access 'absent.log': No such file or directory
rc=1
rc=0
lrwxrwxrwx. 1 ansible ansible 10 Jul 22 13:59 futur.log -> absent.log
```

이 특성은 나중에 생성될 파일을 미리 가리키는 링크를 만들어 둘 때 유용하지만, 대상 파일 이름에 오타를 하나만 내도 눈치채지 못한 채 끊어진 링크를 만들게 되는 원인이 되기도 합니다.

### 디렉터리를 가리키는 심볼릭 링크

심볼릭 링크에는 앞선 세 가지 한계가 모두 없습니다. 특히 디렉터리를 가리키는 링크도 문제없이 만들 수 있습니다.

```bash
echo "sauvegarde du 22" > stock/archives/backup-22.txt
ln -s stock/archives dernier
ls -l dernier
```

```text
lrwxrwxrwx. 1 ansible ansible 14 Jul 22 13:59 dernier -> stock/archives
```

이제부터 `dernier`는 대상 디렉터리와 똑같이 사용할 수 있습니다. 다만 `ls`의 동작은 **끝 슬래시(`/`)** 유무에 따라 달라지므로 주의하세요.

```bash
ls dernier          # 내부 목록 출력
ls -l dernier       # 링크 자체의 정보 출력
ls -l dernier/      # 내부 목록을 자세히(긴 형식으로) 출력
```

```text
2025
2026
backup-22.txt
```

```text
lrwxrwxrwx. 1 ansible ansible 14 Jul 22 13:59 dernier -> stock/archives
```

```text
total 4
drwxr-xr-x. 2 ansible ansible  6 Jul 22 13:59 2025
drwxr-xr-x. 2 ansible ansible  6 Jul 22 13:59 2026
-rw-r--r--. 1 ansible ansible 17 Jul 22 13:59 backup-22.txt
```

규칙은 명확합니다. **끝 슬래시는 링크를 따라 대상 안으로 진입하도록 강제합니다.** `dernier`는 링크 자체를 가리키고, `dernier/`는 링크 끝에 있는 대상 디렉터리를 가리킵니다. 이 차이는 뒤에서도 다시 등장하며, 그때는 치명적인 사고로 이어질 수 있습니다.

한편 셸은 여러분이 어느 경로를 거쳐 들어왔는지 기억합니다.

```bash
cd dernier
pwd        # 논리 경로(직접 입력한 경로)
pwd -P     # 물리 경로(링크를 모두 해석한 실제 경로)
cd ..
pwd
```

```text
/home/ansible/atelier-liens/dernier
/home/ansible/atelier-liens/stock/archives
/home/ansible/atelier-liens
```

`cd ..`를 실행했을 때 실제 상위 디렉터리인 `stock`이 아니라 **링크의 상위 디렉터리**인 `~/atelier-liens`로 이동했습니다. 이것이 `cd`의 기본 동작이며, 상대 경로 명령을 연달아 실행할 때 실수가 생기는 원인이 됩니다. 링크를 즉시 해석해 이동하려면 `cd -P`를 사용합니다.

```bash
cd ~/atelier-liens
cd -P dernier
pwd
cd ..
pwd
```

```text
/home/ansible/atelier-liens/stock/archives
/home/ansible/atelier-liens/stock
```

이번에는 `cd ..`를 실행하면 실제 상위 디렉터리인 `stock`으로 올라갑니다.

### 함정에 빠지지 않고 심볼릭 링크 대상 바꾸기

링크가 다른 대상을 가리키도록 바꾸는 작업은 심볼릭 링크에서 가장 흔한 활용법입니다(예를 들어 `dernier`가 항상 최신 백업을 가리키게 하는 경우). 동시에 링크가 디렉터리를 가리킬 때 가장 많이 함정에 빠지는 작업이기도 합니다.

출력 결과를 깔끔하게 확인하기 위해 새 디렉터리에서 실험을 진행합니다.

```bash
mkdir -p /tmp/essai/stock/archives /tmp/essai/stock/archives-2025
cd /tmp/essai
ln -s stock/archives dernier
ls -l
```

```text
total 0
lrwxrwxrwx. 1 ansible ansible 14 Jul 22 14:00 dernier -> stock/archives
drwxr-xr-x. 4 ansible ansible 43 Jul 22 14:00 stock
```

이제 흔히 쓰는 `-f` 옵션으로 `dernier`가 `stock/archives-2025`를 가리키도록 바꿔 보겠습니다.

```bash
ln -sf stock/archives-2025 dernier ; echo "rc=$?"
ls -l dernier
```

```text
rc=0
lrwxrwxrwx. 1 ansible ansible 14 Jul 22 14:00 dernier -> stock/archives
```

명령은 성공했다고 나왔는데 `dernier`는 여전히 원래 자리를 가리키고 있습니다. 방금 실행한 명령은 도대체 어디로 갔을까요?

```bash
ls -l stock/archives
```

```text
total 0
lrwxrwxrwx. 1 ansible ansible 19 Jul 22 14:00 archives-2025 -> stock/archives-2025
```

`ln`이 링크를 따라가 `dernier`를 대상 디렉터리로 간주하고, **그 디렉터리 안에** 새 링크를 만들어 버렸습니다. `-f` 옵션은 그 내부 링크를 덮어쓰는 용도로만 쓰였습니다. 결과는 이중으로 최악입니다. 원래 바꾸려던 링크는 전혀 바뀌지 않았고, 디렉터리 트리 안에 원치 않던 링크(심지어 끊어진 링크)가 생겨 버렸습니다.

이 문제를 해결하는 옵션은 **`-n`** (`--no-dereference`)입니다. 이 옵션을 주면 디렉터리를 가리키는 심볼릭 링크가 목적지로 지정되었을 때 이를 일반 파일처럼 취급합니다.

```bash
rm -f stock/archives/archives-2025
ln -sfn stock/archives-2025 dernier ; echo "rc=$?"
ls -l dernier
```

```text
rc=0
lrwxrwxrwx. 1 ansible ansible 19 Jul 22 14:00 dernier -> stock/archives-2025
```

따라서 디렉터리를 가리키는 심볼릭 링크의 대상을 바꿀 때는 **`ln -sfn` 명령**을 습관처럼 사용하세요. 기존 링크를 먼저 삭제한 뒤 다시 만드는 방법도 똑같이 안전합니다.

### 링크 삭제하기: 끝 슬래시(`/`)의 함정

디렉터리를 가리키는 심볼릭 링크에 `rm`을 실행하면 `-r` 옵션 유무와 끝 슬래시 유무에 따라 네 가지 다른 결과가 나타납니다. 아래 네 가지 시도는 모두 **똑같은 초기 구조**에서 출발합니다.

```text
.
./cible
./cible/sous
./cible/sous/b.txt
./cible/a.txt
./lien          (lien -> cible)
```

**`rm lien`** — 정상적인 경우이자 올바른 방법입니다.

```bash
rm lien ; echo "rc=$?" ; find .
```

```text
rc=0
.
./cible
./cible/sous
./cible/sous/b.txt
./cible/a.txt
```

링크만 사라지고 대상 디렉터리와 내부 파일은 모두 그대로 보존됩니다.

**`rm -r lien`** — 위와 완전히 동일합니다. 끝 슬래시가 없으면 `-r`을 붙이더라도 `rm`은 링크를 따라 들어가지 않습니다.

```text
rc=0
.
./cible
./cible/sous
./cible/sous/b.txt
./cible/a.txt
```

**`rm lien/`** — 즉시 거부되며 아무것도 건드리지 않습니다.

```bash
rm lien/ ; echo "rc=$?" ; find .
```

```text
rm: cannot remove 'lien/': Is a directory
rc=1
.
./cible
./cible/sous
./cible/sous/b.txt
./cible/a.txt
./lien
```

**`rm -r lien/`** — 바로 여기가 함정입니다.

```bash
rm -r lien/ ; echo "rc=$?" ; find .
```

```text
rm: cannot remove 'lien/': Not a directory
rc=1
.
./cible
./lien
```

마지막 출력 결과를 두 번 확인하세요. `rm`은 **오류**를 보고하며 종료 코드 **1**을 반환했지만, 그에 앞서 `cible/` 내부를 재귀적으로 싹 비워 버렸습니다. `a.txt`, `sous/`, `b.txt`가 모두 사라졌습니다. 반면 링크는 여전히 남아 있고, 대상 디렉터리도 빈 껍데기만 남아 있습니다. 즉, 지우라고 한 것은 지우지 못했고 잃어버리면 안 되는 데이터만 깔끔하게 날려 버린 셈입니다.

이유는 앞서 살펴본 규칙과 같습니다. 끝 슬래시가 링크를 따라 대상 안으로 진입하게 만들기 때문입니다. 그래서 `-r`이 **링크 끝의 대상 디렉터리**에 적용되어 내부를 전부 삭제한 뒤, 마지막에 디렉터리가 아닌 항목 `lien/`을 지우려다 실패합니다.

> 삭제하려는 심볼릭 링크 뒤에 끝 슬래시를 절대 붙이지 마세요. 연계 가이드에서도 `rm`은 되돌릴 수 없다고 강조합니다. 여기서는 글자 하나를 더 붙인 것만으로 그 위험성이 여실히 드러납니다.

의심의 여지를 원천 차단하는 명령도 있습니다. 디렉터리 항목 하나를 지우는 일만 할 수 있고, 디렉터리 자체는 거부하는 명령입니다.

```bash
unlink lien ; echo "rc=$?"
unlink cible ; echo "rc=$?"
```

```text
rc=0
unlink: cannot unlink 'cible': Is a directory
rc=1
```

### 한 파일의 모든 이름 찾기

심볼릭 링크는 `ls -l`에서 바로 눈에 띕니다. 반면 하드 링크는 두 이름을 구분할 표시가 전혀 없습니다. 오직 링크 수만 다른 이름이 하나 더 있다는 사실을 암시할 뿐, 그 이름이 어디에 있는지는 알려 주지 않습니다. 이 질문에 답하는 세 가지 명령이 있습니다.

```bash
cd ~/atelier-liens
ln rapport.log stock/archives/backup-rapport.log
ls -li rapport.log stock/archives/backup-rapport.log
```

```text
309333 -rw-------. 2 ansible ansible 66 Jul 22 13:58 rapport.log
309333 -rw-------. 2 ansible ansible 66 Jul 22 13:58 stock/archives/backup-rapport.log
```

```bash
find ~/atelier-liens -samefile rapport.log         # 파일 비교로 찾기
find ~/atelier-liens -xdev -inum 309333            # inode 번호로 찾기
find ~/atelier-liens -type f -links +1 -printf "%n %p\n"   # 이름이 둘 이상인 모든 파일 찾기
```

```text
/home/ansible/atelier-liens/rapport.log
/home/ansible/atelier-liens/stock/archives/backup-rapport.log
/home/ansible/atelier-liens/rapport.log
/home/ansible/atelier-liens/stock/archives/backup-rapport.log
2 /home/ansible/atelier-liens/rapport.log
2 /home/ansible/atelier-liens/stock/archives/backup-rapport.log
```

`-samefile` 옵션이 가장 안전합니다. inode 번호를 미리 알 필요가 없기 때문입니다. `-inum` 옵션은 같은 파일 시스템 안에 머물러야 정확하므로 `-xdev`와 함께 사용합니다.

링크 수는 디스크 사용량 계산에도 실용적인 영향을 미칩니다. `du`는 여러 이름으로 만나더라도 같은 inode는 **딱 한 번만** 계산합니다.

```bash
du -ch  --apparent-size rapport.log stock/archives/backup-rapport.log
du -clh --apparent-size rapport.log stock/archives/backup-rapport.log
```

```text
66	rapport.log
66	total
```

```text
66	rapport.log
66	stock/archives/backup-rapport.log
132	total
```

`-l`이 없으면 `du`는 두 번째 이름을 출력조차 하지 않으며 합계도 66으로 유지됩니다. 이것이 실제로 점유한 공간입니다. `-l`을 붙이면 각 이름을 따로 계산해 132로 보고하는데, 디스크 점유량 관점에서는 과장된 수치입니다. 하드 링크 기반 백업이 디렉터리 트리의 "복사본" 열 개를 보관하면서도 디스크 공간을 열 배나 쓰지 않는 원리가 바로 이것입니다.

### 복사하기: 링크를 따라가는 옵션과 유지하는 옵션

링크를 만들어 둔 뒤에는 복사할 때 어떤 옵션을 쓰느냐에 따라 결과물이 완전히 달라집니다.

```bash
mkdir -p /tmp/essai-copie && cd /tmp/essai-copie
echo contenu > source.txt
ln -s source.txt lien.txt
cp    lien.txt clone-defaut.txt     # 링크를 따라가 원본 내용 복사
cp -P lien.txt clone-P.txt          # 심볼릭 링크 자체를 유지
cp -a lien.txt clone-a.txt          # 아카이브 모드: 링크도 함께 유지
cp -l source.txt clone-dur.txt      # 복사가 아니라 하드 링크 생성
ls -li
```

```text
total 12
17458672 lrwxrwxrwx. 1 ansible ansible 10 Jul 22 14:01 clone-a.txt -> source.txt
17458670 -rw-r--r--. 1 ansible ansible  8 Jul 22 14:01 clone-defaut.txt
17458668 -rw-r--r--. 2 ansible ansible  8 Jul 22 14:01 clone-dur.txt
17458671 lrwxrwxrwx. 1 ansible ansible 10 Jul 22 14:01 clone-P.txt -> source.txt
17458669 lrwxrwxrwx. 1 ansible ansible 10 Jul 22 14:01 lien.txt -> source.txt
17458668 -rw-r--r--. 2 ansible ansible  8 Jul 22 14:01 source.txt
```

네 가지 명령이 서로 다른 네 가지 결과를 만들어 냈습니다.

- `clone-defaut.txt`는 새 inode를 가진 **일반 파일**입니다. `cp`가 링크를 따라가 원본 내용을 복사했습니다.
- `clone-P.txt`와 `clone-a.txt`는 각자 고유한 inode를 가지면서 같은 대상을 가리키는 **심볼릭 링크**입니다.
- `clone-dur.txt`는 `source.txt`와 inode `17458668`을 공유하며 링크 수가 `2`로 늘었습니다. `cp -l`은 데이터를 전혀 복사하지 않았습니다.

링크 구조를 훼손하지 않고 디렉터리 트리를 복사할 때는 `cp -a`를, 명시적으로 두 번째 이름을 만들고 싶을 때는 `cp -l`을 기억해 두세요.

### 시스템 곳곳에 쓰이는 링크

이 두 메커니즘은 연습 문제에만 나오는 특이한 개념이 아닙니다. 실제 Linux 시스템 곳곳이 링크로 이루어져 있습니다.

```bash
ls -l /etc/localtime
readlink -f /etc/localtime
ls -l /usr/bin/python3
```

```text
lrwxrwxrwx. 1 root root 25 May 26 15:21 /etc/localtime -> ../usr/share/zoneinfo/UTC
/usr/share/zoneinfo/UTC
lrwxrwxrwx. 1 root root 10 Apr 16 00:00 /usr/bin/python3 -> python3.12
```

시간대 설정은 `zoneinfo` 데이터베이스 안의 파일을 가리키는 **상대 경로** 심볼릭 링크입니다. 시간대를 바꾼다는 것은 곧 이 링크의 대상을 바꾸는 일입니다. `/usr/bin/python3`은 실제로 설치된 버전을 가리키는 링크이므로, 스크립트에 구체적인 버전 번호를 하드코딩할 필요가 없습니다.

`namei -l` 명령은 전체 경로를 링크 하나하나까지 펼쳐 보여 줍니다.

```bash
namei -l /etc/localtime
```

```text
f: /etc/localtime
dr-xr-xr-x root root /
drwxr-xr-x root root etc
lrwxrwxrwx root root localtime -> ../usr/share/zoneinfo/UTC
dr-xr-xr-x root root   ..
drwxr-xr-x root root   usr
drwxr-xr-x root root   share
drwxr-xr-x root root   zoneinfo
-rw-r--r-- root root   UTC
```

하드 링크는 겉으로 덜 드러날 뿐 역시 시스템 안에 존재하며, 하나의 바이너리가 여러 명령 이름으로 동작하게 만들 때 자주 쓰입니다.

```bash
find /usr/bin -maxdepth 1 -type f -links +1 -printf "%n %i %p\n" | sort -k2
```

```text
2 17458311 /usr/bin/named-checkzone
2 17458311 /usr/bin/named-compilezone
```

두 개의 명령어이지만 디스크에는 단 하나의 프로그램만 존재합니다. 그리고 이 프로그램은 호출된 이름에 따라 실제로 동작을 바꿉니다.

```bash
named-checkzone   2>&1 | head -1 | cut -c1-40
named-compilezone 2>&1 | head -2 | tail -1 | cut -c1-40
```

```text
usage: named-checkzone [-djqvD] [-c clas
usage: named-compilezone [-djqvD] [-c cl
```

한쪽은 `-o` 없이도 실행되지만, 다른 쪽은 먼저 `output file required, but not specified`라고 응답합니다. 같은 inode로 두 가지 인터페이스를 제공하는 사례입니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `hard link not allowed for directory` | 디렉터리에 `-s` 없이 `ln` 실행. 디렉터리 링크는 심볼릭 링크만 허용됨 |
| `Invalid cross-device link` | 원본과 대상이 서로 다른 파일 시스템에 위치. `df` 또는 `stat -c %D`로 확인 |
| `ln` 실행 시 `failed to access '…': No such file or directory` | 하드 링크는 존재하는 대상이 필요함. `ln -s`는 없는 대상도 허용 |
| 디렉터리에 쓰기 권한이 있는데 `ln`에서 `Operation not permitted` 발생 | `fs.protected_hardlinks = 1` 설정 때문에 소유하지 않은 파일에 하드 링크 불가 |
| `ls` 목록에는 보이는데 `cat: …: No such file or directory` 발생 | 끊어진 링크임. `test -L`로 확인하고 `find -xtype l`로 일괄 탐지 |
| 파일을 옮긴 뒤 링크가 작동하지 않음 | 대상 없이 상대 경로 링크만 이동함. 링크를 다시 만들거나 절대 경로로 전환 |
| 디렉터리를 가리키는 링크에 `ln -sf`를 써도 변하지 않음 | 링크를 따라 들어가 그 내부에 새 링크를 생성함. `ln -sfn` 사용 필요 |
| `rm: cannot remove 'lien/': Not a directory` | 링크 뒤에 끝 슬래시를 붙임. **대상 디렉터리 내부가 이미 삭제된 상태** |
| `rm: cannot remove 'lien/': Is a directory` | `-r` 없이 끝 슬래시를 붙임. 아무것도 삭제되지 않았으므로 슬래시 제거 후 재실행 |
| 디렉터리의 링크 수가 1이 아님 | 정상 동작임. `.`과 `..` 때문에 기본 2에 하위 디렉터리 수만큼 더해짐 |
| `du` 결과가 파일 크기 합계보다 작게 나옴 | 하드 링크들이 같은 inode를 공유하므로 한 번만 계산됨 |
| 복사 후 심볼릭 링크가 사라짐 | `cp`는 기본적으로 링크를 따라가 내용을 복사함. `cp -a` 또는 `cp -P` 사용 |

### 시연 환경 원복

```bash
cd ~
rm -rf ~/atelier-liens /tmp/essai /tmp/essai-copie
sudo umount /mnt/annexe
sudo rmdir /mnt/annexe
sudo wipefs -a /dev/vdb
```

남은 흔적이 없는지 확인하세요. `lsblk` 출력에서 `vdb`에 마운트 지점이 더 이상 보이지 않아야 하며, `find ~ -xtype l`도 아무것도 출력하지 않아야 합니다.
