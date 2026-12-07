# 실습 — 리다이렉션과 파이프

## 핵심 복습

[**리다이렉션과 파이프 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/fundamentals/files-and-text/redirections-pipes/) (영문)

모든 명령어는 표준 입력(0), 표준 출력(1), 표준 오류(2)라는 세 가지 스트림을 가집니다. `>`는 표준 출력을 파일로 보내 덮어쓰고, `>>`는 파일 끝에 이어 쓰며, `2>`는 표준 오류를 보냅니다. `2>&1`은 표준 오류를 표준 출력에 병합하고, `|`는 한 명령어의 출력을 다음 명령어의 입력으로 전달합니다. 연산자를 잘못 사용하면 경고 없이 데이터가 유실됩니다.

## 개념 및 실습 강의

아래 예제에서는 `~/demo-flux` 디렉터리의 시연용 파일 `releve.txt`를 대상으로 실습합니다. 실제 챌린지에서는 다른 파일이 주어지고 다른 결과물을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 방법을 익히는 것입니다.

여기에 실린 모든 출력 결과는 `bash` 5.2가 설치된 AlmaLinux 10 환경에서 직접 실행해 얻은 것입니다. 리다이렉션은 결코 미리 경고해 주지 않습니다. 아무 말 없이 파일을 덮어쓰고, 내용을 비우고, 오류 메시지를 흘려보냅니다. 이를 막는 유일한 방법은 각 연산자가 정확히 무엇을 하는지 이해하는 것이며, 이는 두 줄의 명령어만으로 직접 검증할 수 있습니다.

### 시연 환경 구성

```bash
mkdir -p ~/demo-flux && cd ~/demo-flux
cat > releve.txt <<'EOF'
2026-07-20 OK sauvegarde quotidienne
2026-07-20 WARN espace disque faible
2026-07-21 OK sauvegarde quotidienne
2026-07-21 WARN certificat bientot expire
2026-07-22 OK sauvegarde quotidienne
EOF
```

이 첫 번째 블록에서도 이미 리다이렉션을 사용하고 있습니다. `cat > releve.txt`는 표준 입력(여기서는 `<<'EOF'` 히어 도큐먼트)을 받아 파일에 기록합니다. 총 다섯 줄이며, 그중 두 줄이 `WARN`입니다.

많은 혼동을 피하기 위해 꼭 짚고 넘어가야 할 핵심 원리가 있습니다. **리다이렉션은 명령어가 아니라 셸이 수행합니다**. `ls`는 자신이 파일에 출력하고 있다는 사실조차 모릅니다. `ls`를 실행하기 전에 `bash`가 먼저 파일을 열고 출력 디스크립터를 그 파일에 연결해 두기 때문입니다. 앞으로 나올 모든 동작은 이 단 하나의 사실에서 비롯됩니다.

### 프로세스 관점에서 본 세 가지 스트림

가이드에 나오는 표는 직접 눈으로 확인할 수 있습니다. `/proc/self/fd`는 실행 중인 프로세스의 각 디스크립터가 어디를 가리키는지 보여 줍니다.

```bash
bash -c 'ls -l /proc/self/fd' > rapport.out 2> defauts.err
cat rapport.out
```

```text
total 0
lr-x------. 1 ansible ansible 64 Jul 22 14:15 0 -> pipe:[52264]
l-wx------. 1 ansible ansible 64 Jul 22 14:15 1 -> /home/ansible/demo-flux/rapport.out
l-wx------. 1 ansible ansible 64 Jul 22 14:15 2 -> /home/ansible/demo-flux/defauts.err
lr-x------. 1 ansible ansible 64 Jul 22 14:15 3 -> /proc/13792/fd
```

디스크립터 `1`(표준 출력)은 `rapport.out`을, `2`(표준 오류)는 `defauts.err`를 가리키고 있습니다. 리다이렉션을 지정하지 않았다면 둘 다 터미널을 가리켰을 것입니다. `0`은 표준 입력이고, `3`은 `ls`가 디렉터리를 읽기 위해 임시로 연 디스크립터입니다. 명령어 실행 중 오류가 전혀 발생하지 않았으므로 `defauts.err`는 비어 있습니다.

### `>`는 덮어쓰기, `>>`는 이어 쓰기

```bash
grep OK releve.txt > alertes.out
cat alertes.out
```

```text
2026-07-20 OK sauvegarde quotidienne
2026-07-21 OK sauvegarde quotidienne
2026-07-22 OK sauvegarde quotidienne
```

같은 파일에 `>`를 다시 실행하면 기존 내용 뒤에 덧붙이지 않고 전체를 새로 교체합니다.

```bash
grep WARN releve.txt > alertes.out
cat alertes.out
```

```text
2026-07-20 WARN espace disque faible
2026-07-21 WARN certificat bientot expire
```

앞서 기록했던 세 줄의 `OK` 항목은 사라졌습니다. 대신 `>>`를 사용하면 기존 내용 뒤에 이어 붙일 수 있습니다.

```bash
grep OK releve.txt >> alertes.out
cat alertes.out
```

```text
2026-07-20 WARN espace disque faible
2026-07-21 WARN certificat bientot expire
2026-07-20 OK sauvegarde quotidienne
2026-07-21 OK sauvegarde quotidienne
2026-07-22 OK sauvegarde quotidienne
```

표준 입력은 `<`로 리다이렉션하며, 파일 이름을 인자로 직접 넘길 때와 결과가 미묘하게 다릅니다.

```bash
wc -l releve.txt      # 5 releve.txt
wc -l < releve.txt    # 5
```

첫 번째 경우 `wc`는 파일 이름을 알고 있으므로 함께 출력하지만, 두 번째 경우 이름 없는 스트림을 읽어 숫자만 출력합니다. 오직 숫자만 담긴 파일이 필요할 때는 `<`를 사용하는 것이 알맞습니다.

### `>`의 함정: 명령어 실행 전 파일 비우기

이 주제 전체에서 가장 값비싼 실수로 이어지는 부분입니다. 셸은 대상 파일을 **먼저** 열어 내용을 비운(truncate) 다음 명령어를 실행합니다. 따라서 명령어가 실패하더라도 파일은 이미 비워진 뒤입니다.

```bash
printf 'ligne A\nligne B\n' > important.txt
wc -c < important.txt                       # 16
grep MOTIF-ABSENT-XYZ absent.txt > important.txt
```

```text
grep: absent.txt: No such file or directory
```

```bash
echo $?                 # 2
wc -c < important.txt   # 0
```

`grep`이 아무것도 출력하지 않고 심지어 실패했는데도 `important.txt`는 비어 버렸습니다. 더 심각한 것은 존재하지 않는 명령어를 실행했을 때도 똑같이 발생한다는 점입니다.

```bash
printf 'ligne A\nligne B\n' > important.txt
commande-qui-nexiste-pas > important.txt
```

```text
bash: commande-qui-nexiste-pas: command not found
```

```bash
echo $?                 # 127
wc -c < important.txt   # 0
```

셸은 해당 명령어가 존재하지 않는다는 사실을 알아채기도 전에 먼저 파일을 비워 버렸습니다. 이 원리를 거꾸로 활용하면 **명령어 없는** 리다이렉션만으로 파일을 깔끔하게 비울 수 있습니다.

```bash
printf 'du contenu\n' > jetable.txt
wc -c < jetable.txt   # 11
> jetable.txt
wc -c < jetable.txt   # 0
```

`bash`는 이런 사고를 방지하기 위해 기존 파일 덮어쓰기를 거부하는 `noclobber` 옵션을 제공합니다.

```bash
set -o noclobber
echo ecrase > protege.txt
```

```text
bash: protege.txt: cannot overwrite existing file
```

종료 코드는 `1`이며 원본 내용은 온전히 보존됩니다. `noclobber`가 켜져 있더라도 `>|`를 사용하면 강제로 덮어쓸 수 있으며, `set +o noclobber`로 원래 동작으로 되돌릴 수 있습니다. 다만 이는 현재 세션에 적용되는 안전장치일 뿐 파일 자체의 속성이 아니므로, 직접 설정하지 않은 머신에서는 이 옵션에 의존하지 마세요.

### `2>`로 오류 리다이렉션하기

실패한 명령어의 오류 메시지는 표준 출력으로 나가지 않습니다. 하나의 명령어에서 나오는 두 스트림을 서로 다른 파일로 분리해 보겠습니다.

```bash
ls releve.txt absent.txt > part1.out 2> part2.err
cat part1.out
```

```text
releve.txt
```

```bash
cat part2.err
```

```text
ls: cannot access 'absent.txt': No such file or directory
```

각 파일의 크기를 기억해 두세요. 뒤에서 유용하게 쓰입니다. 표준 출력은 11바이트, 표준 오류는 58바이트입니다.

### 두 스트림 병합하기: 순서가 중요합니다

`2>&1`은 "stdout과 stderr를 병합하는 것"이 아니라, "디스크립터 2가 **바로 이 시점에** 디스크립터 1이 가리키는 곳을 가리키도록 연결하는 것"을 의미합니다. 셸은 리다이렉션을 왼쪽에서 오른쪽으로 처리하므로 `2>&1`의 위치에 따라 결과가 완전히 달라집니다.

올바른 형식은 `2>&1`을 출력 리다이렉션 **뒤에** 두는 것입니다.

```bash
ls releve.txt absent.txt > fusion.out 2>&1
cat fusion.out
```

```text
ls: cannot access 'absent.txt': No such file or directory
releve.txt
```

두 스트림이 모두 파일에 기록되어 화면에는 아무것도 남지 않습니다. 참고로 오류 메시지가 정상 출력보다 먼저 나타납니다. 두 스트림을 병합한 파일에서는 줄 순서가 명령줄에 적은 인자 순서와 일치하지 않습니다. 여기서는 `ls`가 정상 목록을 출력하기 전에 접근 불가 오류를 먼저 보고하며, `stdbuf -o0`으로 버퍼링을 강제로 꺼도 이 순서는 바뀌지 않습니다.

함정에 빠지기 쉬운 잘못된 형식은 `2>&1`을 **앞에** 두는 것입니다.

```bash
ls releve.txt absent.txt 2>&1 > fusion2.out
```

```text
ls: cannot access 'absent.txt': No such file or directory
```

```bash
cat fusion2.out
```

```text
releve.txt
```

오류는 화면에 그대로 출력되었고 파일에는 표준 출력만 들어갔습니다. `2>&1`을 처리하는 시점에 디스크립터 1은 여전히 터미널을 가리키고 있으므로 디스크립터 2도 터미널에 연결됩니다. 그다음에 나오는 `> fusion2.out`은 디스크립터 1만 파일로 옮기며, 디스크립터 2는 처음 연결된 터미널에 그대로 남습니다.

호출한 셸의 두 스트림을 따로 캡처해 보면 이 동작을 명확히 증명할 수 있습니다.

```bash
bash -c 'ls releve.txt absent.txt 2>&1 > fusion2.out' > echappe.out 2> reste.err
cat echappe.out
```

```text
ls: cannot access 'absent.txt': No such file or directory
```

```bash
cat reste.err    # 비어 있음
```

오류 메시지는 표준 오류가 아니라 **이전의** 표준 출력으로 흘러갔습니다. 그래서 `reste.err`는 비어 있습니다.

### `> f 2> f`는 `&> f`와 다릅니다

같은 파일 이름을 향해 두 개의 리다이렉션을 나란히 쓰고 싶은 유혹이 들 수 있습니다. 하지만 그렇게 하면 파일이 손상됩니다.

```bash
ls releve.txt absent.txt > double.out 2> double.out
cat double.out
```

```text
releve.txt
access 'absent.txt': No such file or directory
```

오류 메시지의 앞부분인 `ls: cannot `가 정확히 11글자만큼 잘려 나갔습니다. 이는 `releve.txt`와 줄바꿈 문자를 합친 길이와 같습니다. 두 개의 `>`가 파일을 **두 번** 따로 열었고, 각각의 열기가 오프셋 0에서 시작하는 독립된 쓰기 위치를 가졌기 때문에 두 스트림이 서로의 내용을 덮어써 버린 것입니다.

바이트 수를 계산해 보면 확실해집니다.

```bash
wc -c < double.out    # 58
```

두 스트림을 합치면 69바이트여야 하는데 오류 메시지 하나의 크기인 58바이트밖에 되지 않습니다. 11바이트가 유실되었습니다.

반면 `&>`(또는 이식성이 높은 `> f 2>&1`)는 파일을 단 한 번만 열고 두 디스크립터가 동일한 쓰기 위치를 공유하게 합니다.

```bash
ls releve.txt absent.txt &> simple.out
wc -c < simple.out    # 69
cat simple.out
```

```text
ls: cannot access 'absent.txt': No such file or directory
releve.txt
```

58 + 11 = 69바이트로 단 1바이트도 유실되지 않았습니다. 덮어쓰기 대신 이어 쓰기를 하려면 `&>>` 또는 `>> file 2>&1` 형식을 사용합니다.

주의할 미묘한 점이 하나 있습니다. `ls -l /proc/self/fd`로 확인해 보면 두 방식 모두 같은 대상 파일이 표시됩니다. 실제로 달라지는 것은 대상 파일이 아니라 내부 쓰기 위치이며, 이는 겉으로 드러나지 않습니다. 따라서 단순하고 확실한 원칙을 기억하세요. **절대 같은 파일에 두 개의 리다이렉션을 지정하지 마세요**.

### 파이프는 표준 출력만 전달합니다

`|`는 왼쪽 명령어의 표준 출력을 오른쪽 명령어의 표준 입력에 연결합니다. 반면 표준 오류는 파이프로 들어가지 않고 그대로 화면으로 출력됩니다.

```bash
bash -c 'ls releve.txt absent.txt | wc -l' 2> tube-erreurs.err
```

```text
1
```

```bash
cat tube-erreurs.err
```

```text
ls: cannot access 'absent.txt': No such file or directory
```

`wc -l`은 오직 한 줄만 셌습니다. 오류 메시지는 파이프를 비껴 나갔기 때문입니다. 이 때문에 `command | grep pattern`으로는 오류 메시지를 절대 찾을 수 없으며, 파이프 끝에서 줄 수를 세는 명령은 실패를 조용히 무시하게 됩니다.

표준 오류까지 파이프 안으로 들여보내려면 파이프 앞에서 먼저 병합해야 합니다.

```bash
ls releve.txt absent.txt 2>&1 | wc -l    # 2
ls releve.txt absent.txt |& wc -l        # 2
```

`|&`는 `2>&1 |`의 `bash` 축약 표현입니다. 이때 `2>&1`을 잘못된 쪽에 두지 않도록 주의하세요. `ls releve.txt absent.txt | grep cannot 2>&1`처럼 작성하면 리다이렉션이 `ls`가 아니라 `grep`에 적용되므로 `grep`은 아무것도 찾지 못합니다(종료 코드 1).

파이프는 필요한 만큼 여러 단계로 연결할 수 있으며, 각 단계는 한 가지 역할만 담당합니다.

```bash
cut -d' ' -f2 releve.txt | sort | uniq -c
```

```text
      3 OK
      2 WARN
```

`cut`이 두 번째 필드를 추출하고, `sort`가 같은 값끼리 모은 뒤, `uniq -c`가 개수를 셉니다. 중간 파일은 단 하나도 생성되지 않았습니다.

### 파이프의 종료 코드, `PIPESTATUS`, 그리고 `pipefail`

파이프 전체의 종료 코드는 **마지막** 명령어의 종료 코드입니다. 따라서 앞쪽 단계에서 발생한 실패는 겉으로 드러나지 않습니다.

```bash
grep MOTIF-ABSENT-XYZ releve.txt | wc -l
echo $?
```

```text
0
0
```

`grep`은 일치하는 줄을 찾지 못해 종료 코드 1을 반환했지만, `wc`는 0줄을 세는 작업을 완벽하게 성공했으므로 전체 결과로는 `wc`의 코드인 0이 돌아옵니다. 이 상황에서 `$?`만 검사하는 스크립트는 모든 작업이 정상이었다고 잘못 판단합니다.

`bash`는 파이프 내 각 명령어의 종료 코드를 `PIPESTATUS` 배열에 모두 보관합니다.

```bash
grep MOTIF-ABSENT-XYZ releve.txt | wc -l > /dev/null
echo "${PIPESTATUS[@]}"
```

```text
1 0
```

가장 극명한 사례는 파이프 맨 앞에 존재하지 않는 명령어가 올 때입니다.

```bash
commande-absente-xyz | wc -l > /dev/null
```

```text
bash: commande-absente-xyz: command not found
```

```bash
echo "$? / ${PIPESTATUS[@]}"
```

```text
0 / 127 0
```

첫 번째 명령어가 127로 실패했는데도 전체 종료 코드는 `0`입니다. `PIPESTATUS`는 **즉시** 읽어야 합니다. 뒤에 어떤 명령어라도 하나 실행되면 값이 덮어써집니다.

`pipefail` 옵션을 켜면 이 동작을 전역적으로 바로잡아, 파이프 안에서 실패한 마지막 명령어의 종료 코드를 반환하도록 바꿀 수 있습니다.

```bash
bash -c 'set -o pipefail; grep MOTIF-ABSENT-XYZ releve.txt | wc -l > /dev/null; echo $?'
bash -c '                  grep MOTIF-ABSENT-XYZ releve.txt | wc -l > /dev/null; echo $?'
```

```text
1
0
```

제대로 작성된 스크립트들이 첫머리에서 `set -o pipefail`(보통 `set -euo pipefail` 형태)을 설정하는 이유가 바로 여기에 있습니다.

### `tee`: 화면 출력과 파일 기록을 동시에 처리하기

`>` 리다이렉션은 모든 출력을 파일로만 보내므로 화면에는 아무것도 표시되지 않습니다. `tee`는 두 가지를 동시에 수행해 파일에 기록하면서 동시에 표준 출력으로도 복사해 내보냅니다.

```bash
grep WARN releve.txt | tee suivi.log
```

```text
2026-07-20 WARN espace disque faible
2026-07-21 WARN certificat bientot expire
```

내용이 화면에 표시되었고 `suivi.log`에도 똑같은 두 줄이 기록되었습니다. 옵션 없는 `tee`는 `>`처럼 파일을 **덮어쓰고**, `tee -a`는 `>>`처럼 파일 끝에 이어 씁니다.

```bash
grep OK releve.txt | tee -a suivi.log
cat suivi.log
```

```text
2026-07-20 WARN espace disque faible
2026-07-21 WARN certificat bientot expire
2026-07-20 OK sauvegarde quotidienne
2026-07-21 OK sauvegarde quotidienne
2026-07-22 OK sauvegarde quotidienne
```

`tee`는 파이프 끝에 놓이므로 파이프의 다른 모든 명령어와 마찬가지로 표준 출력만 받습니다. 따라서 `command | tee log`는 오류 메시지를 기록하지 않으며, 오류까지 함께 저장하려면 `command 2>&1 | tee log`로 작성해야 합니다.

### `sudo`는 리다이렉션에 적용되지 않습니다

자주 겪는 전형적인 실수가 있습니다. 명령줄에 `sudo`를 적었으니 보호된 파일에 쓸 수 있을 것이라 생각하지만 셸이 이를 거부하는 경우입니다.

```bash
sudo mkdir -p /etc/demo-flux.d
sudo touch /etc/demo-flux.d/reglage.conf     # root 소유, 권한 0644
sudo echo "parametre=1" > /etc/demo-flux.d/reglage.conf
```

```text
bash: /etc/demo-flux.d/reglage.conf: Permission denied
```

종료 코드는 `1`이며 파일에는 아무것도 기록되지 않았습니다. 원인은 강의 첫머리에서 배운 것과 같습니다. **리다이렉션은 현재 사용자 계정으로 실행 중인 호출 셸이 수행하기 때문입니다**. `sudo`는 `echo` 명령어에만 권한을 높여 주는데, `echo`는 시작되기도 전에 이미 리다이렉션 단계에서 실패한 뒤입니다. 올바른 해결 방법은 다음 두 가지입니다.

```bash
echo "parametre=1" | sudo tee /etc/demo-flux.d/reglage.conf
sudo sh -c 'echo parametre=2 > /etc/demo-flux.d/reglage.conf'
```

두 명령어 모두 종료 코드 `0`을 반환하며 파일에 값이 정상적으로 기록됩니다. 첫 번째 방식에서는 `sudo`로 실행된 `tee`가 직접 파일을 열고, 두 번째 방식에서는 리다이렉션까지 포함해 전체 셸이 root 권한으로 실행됩니다. `tee`는 기록한 내용을 화면에도 그대로 출력하므로 화면 중복 출력을 막으려면 보통 뒤에 `> /dev/null`을 붙입니다. 기존 파일을 덮어쓰지 않고 한 줄을 추가할 때는 `sudo tee -a`를 사용하세요.

### `/dev/null`: 출력 버리기 vs. 오류 버리기

`/dev/null`은 전달되는 모든 데이터를 그대로 삼켜 버리는 특수 파일입니다. 중요한 것은 **어느** 스트림을 그곳으로 보내는지 정확히 구분하는 일이며, 선택에 따라 완전히 다른 동작이 됩니다.

```bash
find /etc -name '*.conf' 2>&1 | wc -l        # 114
find /etc -name '*.conf' 2>/dev/null | wc -l # 99
bash -c "find /etc -name '*.conf' > /dev/null" 2>&1 | wc -l   # 15
```

이 머신에서 일반 사용자 권한으로 실행하면 총 114줄이 나오며, 그중 99줄은 유용한 검색 결과이고 15줄은 오류입니다. `2>/dev/null`은 오류 15줄을 버리고 결과만 남기며, `> /dev/null`은 정확히 그 반대로 동작합니다. 버려지는 오류 메시지는 다음과 같은 형태입니다.

```text
find: ‘/etc/pki/rsyslog’: Permission denied
find: ‘/etc/credstore’: Permission denied
```

`> /dev/null 2>&1`은 두 스트림을 모두 버리고 종료 코드만 남깁니다. 예약 작업이나 출력 없이 결과만 판별하는 테스트에서 자주 쓰이는 형태입니다.

> 표준 오류를 버리면 화면이 깔끔해져 편하지만, `2>/dev/null`은 예상치 못한 실제 오류까지 함께 숨겨 버립니다. 진단용 명령어를 실행할 때는 `2> /tmp/erreurs.err`처럼 파일에 따로 저장하세요. 화면 결과는 깔끔하게 유지하면서도 실패한 내역을 나중에 다시 확인할 수 있습니다.

### 요약

| 형식 | 동작 |
|---|---|
| `cmd > f` | 표준 출력을 `f`에 기록(`f`의 기존 내용을 먼저 비움) |
| `cmd >> f` | 표준 출력을 `f`의 끝에 이어 씀 |
| `> f` | 명령어를 실행하지 않고 `f`를 비움(없으면 생성) |
| `cmd < f` | `f`를 `cmd`의 표준 입력으로 연결 |
| `cmd 2> f` | 표준 오류만 `f`에 기록 |
| `cmd 2>> f` | 표준 오류를 `f`의 끝에 이어 씀 |
| `cmd > f 2>&1` | 두 스트림을 모두 `f`에 기록(이식성 높음) |
| `cmd &> f` | 두 스트림을 모두 `f`에 기록(`bash` 축약 형식) |
| `cmd &>> f` | 두 스트림을 모두 `f`의 끝에 이어 씀 |
| `cmd 2>&1 > f` | **함정**: 표준 출력만 `f`에 기록됨 |
| `cmd > f 2> f` | **함정**: 파일을 두 번 열어 두 스트림이 서로 덮어씀 |
| `cmd \| other` | `cmd`의 표준 출력을 `other`의 표준 입력으로 전달 |
| `cmd 2>&1 \| other` | 두 스트림을 모두 파이프로 전달(`bash`에서는 `cmd \|& other`) |
| `cmd \| tee f` | 화면에 출력하면서 동시에 `f`에 기록(`f` 덮어쓰기) |
| `cmd \| tee -a f` | 화면에 출력하면서 동시에 `f`에 이어 쓰기 |
| `cmd 2>/dev/null` | 오류를 버리고 정상 결과만 유지 |
| `cmd > /dev/null` | 정상 결과를 버리고 오류만 유지 |
| `cmd > /dev/null 2>&1` | 모든 출력을 버리고 종료 코드만 유지 |

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| 명령어가 실패했는데 대상 파일까지 비어 있음 | `>`는 명령어 시작 전에 파일을 비움. 임시 파일에 먼저 쓴 뒤 `mv`로 교체 필요 |
| 기존 파일 내용이 사라짐 | `>>` 대신 `>`를 사용했거나 `tee`에 `-a` 옵션을 빠뜨림 |
| `2>&1`을 썼는데도 오류가 화면에 출력됨 | `2>&1`을 출력 리다이렉션 앞에 배치함. 반드시 뒤에 배치해야 함 |
| 병합한 파일의 일부 줄이 잘려 있음 | `> f 2> f`처럼 파일을 독립적으로 두 번 열었음. `> f 2>&1` 또는 `&> f` 사용 필요 |
| 파이프 끝의 `grep`이 오류 메시지를 찾지 못함 | 파이프는 표준 출력만 전달함. `\|` 앞에 `2>&1` 추가 필요 |
| 파이프 중간 명령어가 실패했는데 스크립트가 계속 진행됨 | 파이프는 마지막 명령어의 종료 코드를 반환함. `PIPESTATUS`를 확인하거나 `set -o pipefail` 설정 필요 |
| `PIPESTATUS`에 기대한 값이 들어 있지 않음 | 다음 명령어가 실행되면 즉시 덮어써짐. 바로 변수에 복사해 두어야 함 |
| `sudo`를 붙였는데도 `Permission denied` 발생 | 리다이렉션은 호출 셸이 수행함. `sudo tee` 또는 `sudo sh -c` 사용 필요 |
| `cannot overwrite existing file` 발생 | `noclobber` 옵션이 활성화되어 있음. 강제 덮어쓰기는 `>\|`, 해제는 `set +o noclobber` 사용 |
| 파일 이름도 함께 필요했는데 숫자만 기록됨 | `wc -l < f`는 파일 이름을 숨김. `wc -l f`를 사용하면 이름이 유지됨 |
| 파이프에서 아무 출력도 나오지 않음 | 첫 번째 명령어가 표준 출력으로 아무것도 내보내지 않음. 첫 명령어만 단독 실행해 확인 필요 |

모든 구성을 정리하고 처음부터 다시 시작하려면 다음 명령어를 실행하세요.

```bash
rm -rf ~/demo-flux
sudo rm -rf /etc/demo-flux.d
```
