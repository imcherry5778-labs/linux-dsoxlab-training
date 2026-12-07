# 실습 — Podman 백그라운드 컨테이너 실행

## 핵심 복습

[**Podman 연계 가이드**](https://www.stephane-robert.info/docs/conteneurs/moteurs-conteneurs/podman/) (프랑스어)

`podman run -d --name <name> <image> <cmd>` 명령으로 백그라운드(분리 모드) 컨테이너를 실행합니다. `podman ps`는 현재 실행 중인 컨테이너 목록을 보여 주며, `podman inspect -f '{{.State.Running}}'` 명령으로 실행 여부를 확인할 수 있습니다. 컨테이너를 삭제할 때는 `podman rm -f`를 사용합니다.

## 개념 및 실습 강의

아래 예제에서는 `docker.io/library/alpine:3.21` 이미지와 `horloge`, `ephemere`, `port-haut`라는 이름의 컨테이너를 사용합니다. 실제 챌린지에서는 다른 이름과 다른 이미지를 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 원리와 절차를 익히는 것입니다. 아래의 모든 출력 결과는 **AlmaLinux 10.2** VM에서 **Podman 5.8.2**를 일반 사용자(**UID 1001**)로 실행해 얻은 것입니다.

### Podman 확인과 이미지 출처 파악하기

최소 설치(minimal) AlmaLinux에는 Podman이 기본적으로 설치되어 있지 않습니다. `podman` 패키지를 설치하면 `crun`(OCI 런타임), `conmon`(컨테이너 감독 프로세스), `netavark`와 `aardvark-dns`(네트워크), `passt`(사용자 공간 네트워크 스택)가 함께 설치되며, 시스템 서비스는 단 하나도 활성화되지 않습니다.

```bash
command -v podman || sudo dnf -y install podman
podman --version          # podman version 5.8.2
```

눈여겨봐야 할 점은 **짧은 이미지 이름이 반드시 Docker Hub 이미지를 뜻하지는 않는다**는 사실입니다. 이미지 이름 해석 규칙은 `/etc/containers/registries.conf`에서 결정됩니다.

```bash
grep -vE '^\s*#|^\s*$' /etc/containers/registries.conf
```

```text
unqualified-search-registries = ["registry.access.redhat.com", "registry.redhat.io", "docker.io"]
short-name-mode = "enforcing"
```

따라서 RHEL 계열에서는 Docker Hub보다 Red Hat 레지스트리를 **먼저** 조회합니다. 여기에 더해 자주 쓰이는 일부 짧은 이름은 `containers-common` 패키지가 제공하는 `registries.conf.d/000-shortnames.conf`에 명시적 별칭(alias)으로 등록되어 있습니다. `podman pull alpine`을 실행했을 때 응답한 것도 검색 목록이 아니라 바로 이 별칭입니다.

```text
Resolved "alpine" as an alias (/etc/containers/registries.conf.d/000-shortnames.conf)
Trying to pull docker.io/library/alpine:latest...
```

따라서 다음 원칙을 지키세요. **이미지 이름은 태그까지 전체 경로로 명시하세요**(`docker.io/library/alpine:3.21`). 이렇게 해야 어떤 이미지를 받는지 정확히 알 수 있고, 암묵적인 `:latest` 태그가 예고 없이 바뀌는 문제를 예방할 수 있습니다.

### 루트리스(rootless): 데몬도 없고 특권도 없습니다

이것이 Podman과 Docker의 가장 큰 차이점이며, 말로만 외우기보다 직접 확인해 보는 것이 좋습니다. 머신에 세 가지 질문을 던져 보겠습니다.

```bash
podman info --format 'Rootless: {{.Host.Security.Rootless}}'
podman info --format 'GraphRoot: {{.Store.GraphRoot}}'
pgrep -a podman ; echo "code retour pgrep = $?"
```

```text
Rootless: true
GraphRoot: /home/ansible/.local/share/containers/storage
code retour pgrep = 1
```

`pgrep`은 아무것도 찾지 못합니다(종료 코드 1). 즉 **상시 실행 중인 `podman` 프로세스가 전혀 없습니다**. Podman CLI는 데몬과 통신하는 클라이언트가 아니라 컨테이너를 직접 실행합니다. 스토리지 역시 사용자 간에 공유되지 않습니다. 이미지는 `/var/lib/containers`가 아니라 항상 본인의 `$HOME` 아래에 저장됩니다.

> Docker API가 필요한 도구를 위해 선택적 서비스인 `podman.socket`이 제공되기는 합니다. 하지만 기본적으로 비활성화되어 있어 시스템 전역과 `--user` 모드 모두에서 `systemctl is-active podman.socket`을 실행하면 `inactive`가 반환됩니다.

이제 읽을 만한 출력을 계속 만들어 내는 백그라운드(분리 모드) 컨테이너를 실행해 보겠습니다.

```bash
podman run -d --name horloge docker.io/library/alpine:3.21 \
  sh -c 'while true; do date; sleep 5; done'
podman ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
```

```text
NAMES       IMAGE                          STATUS
horloge     docker.io/library/alpine:3.21  Up 9 seconds
```

같은 컨테이너를 두 시점에서 바라보겠습니다. **컨테이너 내부**에서 `podman top horloge user pid comm`을 실행한 결과입니다.

```text
USER        PID         COMMAND
root        1           sh
root        5           sleep
```

**호스트 측**에서 `ps -eo user,pid,args | grep -E 'while true|sleep 5'`를 실행한 결과입니다.

```text
ansible     6016 sh -c while true; do date; sleep 5; done
ansible     6031 sleep 5
```

컨테이너 내부에서는 PID 1의 `root`로 보이지만 호스트에서는 일반 사용자 `ansible`로 실행됩니다. 서로 다른 두 네임스페이스에서 바라본 동일한 프로세스이며, 호스트에 대한 특권은 전혀 갖지 않습니다. 그 옆에서는 마찬가지로 `ansible` 소유의 `conmon` 프로세스가 실행되며 표준 입출력 스트림과 종료 코드를 관리합니다.

### UID 매핑 오프셋: subuid, subgid와 볼륨

외부에서는 root가 아닌데 어떻게 컨테이너 내부에서는 `root`가 될 수 있을까요? 비밀은 *사용자 네임스페이스*(user namespace)에 있으며, 이때 사용할 UID/GID 범위는 계정 생성 시 함께 선언됩니다.

```bash
grep "^$USER:" /etc/subuid /etc/subgid
podman unshare cat /proc/self/uid_map
```

```text
/etc/subuid:ansible:589824:65536
/etc/subgid:ansible:589824:65536
         0       1001          1
         1     589824      65536
```

`uid_map`의 각 줄은 왼쪽부터 *컨테이너 내부 시작 UID*, *호스트 측 대응 UID*, *매핑할 UID 개수* 순서로 읽습니다. 두 줄이므로 두 가지 규칙이 적용됩니다.

| 컨테이너 내부 | 호스트 측 | 설명 |
|---|---|---|
| `0` (root) | `1001` (본인 계정) | 본인 계정의 UID 단일 값 |
| `1` ~ `65536` | `589824` ~ `655359` | `/etc/subuid`에 예약된 범위 |

도표보다 실제 파일로 확인하는 편이 훨씬 명확합니다. 볼륨을 하나 만들고 **컨테이너 내부의** root로 파일을 작성한 뒤 호스트에서 결과를 확인해 보겠습니다(`:Z`는 SELinux 옵션으로, 볼륨 내용에 대해 SELinux 재레이블링(relabel)을 수행하도록 지시합니다).

```bash
podman volume create notes
podman run --rm -v notes:/data:Z docker.io/library/alpine:3.21 \
  sh -c 'echo bonjour > /data/note.txt; ls -ln /data'
ls -ln "$(podman volume inspect notes --format '{{.Mountpoint}}')"
```

```text
-rw-r--r--    1 0        0                8 Jul 22 15:49 note.txt   # inside
-rw-r--r--. 1 1001 1001 8 Jul 22 15:49 note.txt                     # outside
```

**내부에서는 UID 0, 외부에서는 UID 1001로 표시되므로 파일은 본인 소유가 됩니다.** 반대로 컨테이너 내부에서 같은 파일에 `chown 1000:1000`을 실행하면 호스트에서는 `590823`(`589824 + 1000 - 1`) 소유가 되며, 이는 호스트의 어떤 계정과도 일치하지 않습니다. 공유 디렉터리에서 흔히 발생하는 `permission denied` 오류가 바로 여기에서 비롯되며, `--userns=keep-id` 옵션으로 해결할 수 있습니다.

### 루트리스 환경에서 마주치는 두 가지 의외의 동작

**1024 미만 포트는 바인딩이 거부됩니다.** 커널이 이 대역을 root 전용으로 예약해 두었기 때문에 일반 사용자는 열 수 없습니다.

```bash
podman run -d --name essai-port -p 80:8080 \
  docker.io/library/alpine:3.21 sleep 300
```

```text
Error: pasta failed with exit code 1:
Failed to bind port 80 (Permission denied) for option '-t 80-80:8080-8080'
```

오류 메시지가 Podman이 아니라 **pasta**를 언급하는 점에 주목하세요. `pasta`는 루트리스(rootless) 네트워크를 담당하며 실제로 호스트에 소켓을 여는 프로세스입니다. 1024보다 큰 포트는 문제없이 열리며, `ss`로 누가 수신 대기 중인지 확인할 수 있습니다.

```bash
podman run -d --name port-haut -p 8080:8080 \
  docker.io/library/alpine:3.21 sleep 30
podman port port-haut ; ss -tlnp | grep 8080
```

```text
8080/tcp -> 0.0.0.0:8080
LISTEN 0  128  *:8080  [...]  users:(("pasta.avx2",pid=5753,fd=6))
```

이 경계값은 `net.ipv4.ip_unprivileged_port_start` sysctl 매개변수로 결정되며 여기서는 `1024`로 설정되어 있습니다. 이 값을 낮출 수도 있지만, 기본적으로는 1024 이상의 높은 포트로 게시하는 습관을 들이는 것이 좋습니다.

**루트리스 컨테이너는 로그아웃하면 살아남지 못합니다.** `horloge`를 실행해 둔 채 해당 사용자의 모든 세션을 종료해 보면 이를 직접 확인할 수 있습니다. 다른 계정에서 지켜보면 사용자 상태가 `closing`으로 바뀌었다가 약 1분 뒤 `loginctl list-users` 목록에서 사라집니다. 다시 로그인해 `podman ps -a --format 'table {{.Names}}\t{{.Status}}'`를 실행하면 다음과 같습니다.

```text
NAMES       STATUS
horloge     Exited (137)
```

`137`은 `128 + 9`, 즉 `SIGKILL`입니다. 마지막 세션이 닫히면서 systemd가 `/run/user/1001`을 마운트 해제했고, 그 과정에서 컨테이너도 함께 종료된 것입니다. 해결 방법은 명령어 한 줄입니다.

```bash
loginctl enable-linger        # 또는: sudo loginctl enable-linger <user>
loginctl list-users
```

*linger*를 활성화한 뒤 다시 테스트하면, 열린 세션이 하나도 없는 상태로 2분이 지나도 사용자가 `closing`을 거쳐 사라지지 않고 `lingering` 상태를 유지하며 컨테이너 프로세스도 계속 살아 있습니다.

```text
 UID USER    LINGER STATE
1001 ansible yes    lingering
```

`enable-linger`가 없으면 루트리스 서비스는 `exit`와 함께 종료됩니다.

### 컨테이너 수명 주기 처음부터 끝까지

`podman ps`는 **실행 중인** 컨테이너만 보여 줍니다. 반면 `podman ps -a`는 종료된 컨테이너까지 함께 표시하며, 예상치 못한 문제는 대개 여기에 숨어 있습니다.

```bash
podman exec horloge cat /etc/alpine-release      # 실행 중인 컨테이너 내부에서 명령 실행
podman logs --tail 3 horloge                     # PID 1의 표준 출력 확인
podman run --rm docker.io/library/alpine:3.21 echo "conteneur jetable"
podman run -d --name ephemere docker.io/library/alpine:3.21 date
podman ps -a --format 'table {{.Names}}\t{{.Status}}'
```

```text
3.21.7
Wed Jul 22 15:54:30 UTC 2026
Wed Jul 22 15:54:35 UTC 2026
Wed Jul 22 15:54:40 UTC 2026
conteneur jetable
NAMES       STATUS
horloge     Up 2 minutes
ephemere    Exited (0) 2 seconds ago
```

두 개의 컨테이너를 새로 실행했지만 하나만 남았습니다. `--rm`을 붙인 일회용 컨테이너는 명령이 끝나자마자 사라졌고, `ephemere`는 실행한 명령(`date`)이 끝났기 때문에 `Exited (0)` 상태로 남았습니다. **컨테이너는 정확히 자신의 메인 프로세스가 살아 있는 동안만 유지됩니다.** 백그라운드 서비스에 계속 실행되는 명령이 필요한 이유가 바로 여기에 있습니다.

`Exited` 상태의 컨테이너도 여전히 이름을 점유합니다. 이 상태에서 `podman run -d --name horloge ...`를 다시 실행하면 다음과 같은 오류(실제 메시지를 축약)가 발생합니다.

```text
Error: creating container storage: the container name "horloge" is already
in use by d1bd081db09315[...]. [...] use --replace to instruct Podman to do so.
```

마지막으로 컨테이너를 중지하고 삭제해 보겠습니다.

```bash
podman stop horloge
podman rm ephemere
```

```text
time="[...]" level=warning msg="StopSignal SIGTERM failed to stop container
horloge in 10 seconds, resorting to SIGKILL"
horloge
ephemere
```

이후 `podman ps -a`를 확인하면 `horloge  Exited (137)`로 표시됩니다. `sh`가 내부 반복문에 `SIGTERM`을 전달하지 못해 Podman이 10초를 기다린 뒤 강제 종료했기 때문입니다. 정상적인 서비스라면 `0`으로 깔끔하게 종료됩니다.

### 이미지, 디스크 공간, 그리고 다 지웠다고 생각했는데 남아 있는 것들

이미지는 컨테이너와 별도로 조회하고 삭제합니다. 또한 컨테이너가 사용 중인 이미지는 **컨테이너가 중지된 상태라도** 삭제할 수 없습니다.

```bash
podman images
podman rmi docker.io/library/alpine:3.21
```

```text
REPOSITORY                 TAG         IMAGE ID      CREATED        SIZE
docker.io/library/alpine   3.21        2607caa98058  3 months ago   8.13 MB
[...]
Error: image used by d1bd081db093[...]: image is in use by a container:
consider listing external containers and force-removing image
```

모든 컨테이너를 삭제한 뒤에도 미처 생각하지 못한 리소스가 남아 있습니다.

```bash
podman rm -af && podman system df
```

```text
TYPE           TOTAL       ACTIVE      SIZE        RECLAIMABLE
Images         3           0           21.51MB     21.51MB (100%)
Containers     0           0           0B          0B (0%)
Local Volumes  1           0           8B          8B (100%)
```

`podman ps -a`는 비어 있지만 실제로는 21 MB의 이미지와 볼륨 1개가 `~/.local/share/containers`에 그대로 남아 있습니다(`du -sh`로 확인해도 동일하게 21 MB가 나타납니다). 주목해서 봐야 할 열은 **RECLAIMABLE**입니다. 따라서 깔끔하게 정리하려면 다음 세 가지 명령을 순서대로 실행합니다.

```bash
podman rm -af            # 컨테이너 전체(실행 중인 것 포함)
podman rmi -af           # 이미지 전체  → Untagged: ... / Deleted: ...
podman volume prune -f   # 사용하지 않는 볼륨 → notes
```

그리고 빠짐없이 지워졌는지 확인하는 세 가지 명령을 실행합니다.

```bash
podman ps -a --format 'table {{.Names}}\t{{.Status}}'
podman images ; podman system df
```

```text
NAMES       STATUS
REPOSITORY  TAG         IMAGE ID    CREATED     SIZE
TYPE           TOTAL       ACTIVE      SIZE        RECLAIMABLE
Images         0           0           0B          0B (0%)
Containers     0           0           0B          0B (0%)
Local Volumes  0           0           0B          0B (0%)
```

데이터 행 없이 헤더만 세 줄 출력되므로 남은 리소스가 전혀 없습니다. `podman system prune -a --volumes -f`를 쓰면 이 모든 작업을 한 번에 처리할 수 있지만 확인 없이 일괄 삭제하므로, 공용 머신에서는 대상을 명시해 삭제하는 편이 안전합니다.

> Podman 6에서는 `podman volume prune`이 기본적으로 **익명(anonymous)** 볼륨만 삭제하므로, 여기서 보여 준 동작을 그대로 얻으려면 `--all` 옵션을 추가해야 합니다. 이 실습 VM은 5.8 버전을 사용하므로 아직 해당되지 않습니다.

네트워크, 파드(pod), Quadlet, 이미지 빌드는 이 실습의 범위를 벗어나며, [연계 가이드](https://www.stephane-robert.info/docs/conteneurs/moteurs-conteneurs/podman/) (프랑스어)에서 장별로 자세히 다루고 있습니다.
