# 실습 — 컨테이너 이미지 관리: pull, tag, save 및 검사

## 핵심 복습

[**컨테이너 이미지 연계 가이드**](https://www.stephane-robert.info/docs/conteneurs/images-conteneurs/) (프랑스어)

`podman pull <ref>` 명령으로 레지스트리에서 이미지를 내려받고, `podman tag <src> <name>` 명령으로 로컬 이름을 부여합니다. `podman save -o <file> <name>` 명령으로 이식 가능한 아카이브 파일을 생성하며, `skopeo inspect docker-archive:<file>` 명령으로 이미지를 실행하지 않고도 아카이브의 메타데이터를 읽을 수 있습니다. 이미지 존재 여부는 `podman image exists <name>`으로 확인합니다.

## 개념 및 실습 강의

아래 예제에서는 `~/atelier-image` 디렉터리에서 `registry.access.redhat.com/ubi9/ubi-minimal:9.6`을 기반으로 `localhost/inventaire` 이미지를 빌드합니다. 실제 챌린지에서는 다른 이미지에서 출발해 다른 작업을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 이미지의 구조와 원리를 이해하는 것입니다. 모든 출력 결과는 **AlmaLinux 10.2** VM에서 일반 사용자 계정(루트리스(rootless))으로 **Podman 5.8.2**를 실행해 얻은 것입니다.

루트리스(rootless) 모드, UID 매핑 오프셋, 컨테이너 수명 주기는 `l4-podman-basic` 실습에서 이미 다루었으므로, 여기서는 이미지 자체에만 집중하겠습니다.

### Containerfile 작성과 결과물 크기 측정

최소 설치 AlmaLinux에는 Podman이 설치되어 있지 않습니다. `sudo dnf -y install podman` 명령을 실행하면 16개의 패키지(`crun`, `conmon`, `netavark`, `containers-common` 등)가 함께 설치됩니다. 무언가를 작성하기 전에 두 번째로 익혀야 할 습관이 있습니다. 이 환경의 `/etc/containers/registries.conf`는 `short-name-mode = "enforcing"` 상태에서 **Docker Hub보다 Red Hat 레지스트리를 먼저** 조회합니다. 따라서 이미지는 항상 레지스트리와 태그를 포함해 전체 이름으로 작성하세요.

`Containerfile`은 한 줄에 하나의 지시어(instruction)를 순서대로 실행하는 텍스트 파일입니다. `FROM`은 베이스 이미지를 선택하고, `RUN`은 명령어를 실행하며, `COPY`는 빌드 디렉터리의 파일을 이미지 안으로 복사하고, `LABEL`은 메타데이터를 추가하며, `CMD`는 기본 실행 명령어를 지정합니다.

```bash
mkdir ~/atelier-image && cd ~/atelier-image
printf 'ref;libelle\nA-100;vanne 3 pouces\nA-220;joint torique\n' > catalogue.txt
cat > Containerfile <<'EOF'
FROM registry.access.redhat.com/ubi9/ubi-minimal:9.6
LABEL org.opencontainers.image.title="inventaire"
RUN microdnf install -y findutils && microdnf clean all
COPY catalogue.txt /opt/inventaire/catalogue.txt
CMD ["cat", "/opt/inventaire/catalogue.txt"]
EOF
podman build -t localhost/inventaire:0.1 .
```

끝에 붙은 마침표(`.`)는 장식이 아닙니다. 바로 **빌드 컨텍스트(build context)**, 즉 `COPY` 지시어가 파일을 읽을 수 있도록 허용된 디렉터리입니다. 빌드 출력에는 각 단계와 그 직후 생성되는 식별자가 차례로 표시됩니다.

```text
STEP 1/5: FROM registry.access.redhat.com/ubi9/ubi-minimal:9.6
Trying to pull registry.access.redhat.com/ubi9/ubi-minimal:9.6...
[...]
STEP 3/5: RUN microdnf install -y findutils && microdnf clean all
[...]
--> 95fa94c7ade0
STEP 4/5: COPY catalogue.txt /opt/inventaire/catalogue.txt
--> c53008494027
STEP 5/5: CMD ["cat", "/opt/inventaire/catalogue.txt"]
COMMIT localhost/inventaire:0.1
--> bc5f1ccfccc4
```

각 `-->` 줄은 재사용 가능한 중간 이미지(intermediate image)입니다. 완성된 결과의 크기를 확인해 보겠습니다.

```text
REPOSITORY                                   TAG   IMAGE ID      SIZE
localhost/inventaire                         0.1   bc5f1ccfccc4  121 MB
registry.access.redhat.com/ubi9/ubi-minimal  9.6   a2c5a85865a5  106 MB
```

베이스 이미지가 106 MB이고 최종 이미지가 121 MB이므로, 새로 설치한 패키지와 카탈로그 파일이 15 MB를 차지합니다. `podman run --rm localhost/inventaire:0.1`을 실행하면 명령어를 따로 지정하지 않아도 카탈로그 내용이 그대로 출력됩니다. 이것이 바로 `CMD`의 역할입니다.

### 빌드 캐시와 캐시를 지키는 명령어 순서

아무것도 수정하지 않은 채 동일한 빌드를 다시 실행해 보겠습니다.

```text
STEP 3/5: RUN microdnf install -y findutils && microdnf clean all
--> Using cache 95fa94c7ade03223914ff23462af010347a5bcc79013a9fa5c91d61fa9da1be2
STEP 4/5: COPY catalogue.txt /opt/inventaire/catalogue.txt
--> Using cache c53008494027ad796e9f5ff8ed56b1c23617772e5102eb80f0e73ddc27b31613
```

모든 단계에서 `Using cache`가 표시되며, 베이스 이미지 다운로드를 포함해 12.7초 걸렸던 첫 빌드에 비해 불과 **0.32초** 만에 끝납니다. 이번에는 `catalogue.txt`에 한 줄을 추가한 뒤 다시 빌드해 보겠습니다.

```text
STEP 3/5: RUN microdnf install -y findutils && microdnf clean all
--> Using cache 95fa94c7ade0[...]
STEP 4/5: COPY catalogue.txt /opt/inventaire/catalogue.txt
--> 196d41c74ed8
```

`RUN`은 캐시가 유지되고 `COPY`만 다시 실행됩니다. Podman은 복사 대상 파일의 수정 시각이 아니라 실제 내용을 비교합니다. 그리고 **캐시가 무효화된 단계 뒤에 오는 모든 단계는** 지시어 텍스트가 전혀 바뀌지 않았더라도 전부 다시 실행됩니다.

지시어 순서가 중요한 이유가 바로 여기에 있습니다. 내용은 동일하되 `COPY`를 `RUN` **앞에** 배치한 두 번째 `Containerfile`을 만들어 비교해 보겠습니다. 카탈로그에 한 줄을 추가한 뒤 두 버전을 연달아 두 번씩 다시 빌드한 결과입니다.

| 순서 | 1차 측정 | 2차 측정 | 재실행되는 단계 |
|---|---|---|---|
| `RUN` 후 `COPY` | 0.550 s | 0.619 s | `COPY`만 재실행 |
| `COPY` 후 `RUN` | 2.300 s | 2.480 s | `COPY` **및** 패키지 설치 모두 재실행 |

겨우 563 kB짜리 패키지 하나만 설치하는데도 네 배나 느려집니다. 실제 애플리케이션의 종속성 묶음이라면 코드를 고칠 때마다 수 분씩 차이가 벌어집니다. 규칙은 한 문장으로 요약됩니다. **자주 바뀌지 않는 지시어는 위쪽에, 자주 바뀌는 지시어는 아래쪽에 배치하세요.**

### 이미지 분석: `podman history`와 `podman inspect`

`podman history`는 이미지에 적용된 지시어들을 마지막 단계부터 역순으로 펼쳐 각 단계가 추가한 크기와 함께 보여 줍니다.

```bash
podman history --format 'table {{.Size}}\t{{.CreatedBy}}' localhost/inventaire:0.4
```

```text
SIZE        CREATED BY
0B          /bin/sh -c #(nop) CMD ["cat", "/opt/invent...
3.07kB      /bin/sh -c #(nop) COPY file:249809c51d33da...
14.9MB      /bin/sh -c microdnf install -y findutils &...
0B          /bin/sh -c #(nop) LABEL org.opencontainers...
106MB       /bin/sh -c #(nop) LABEL "architecture"="x8...
[...]
```

실제 크기를 차지하는 줄은 베이스 이미지 106 MB, 패키지 설치 14.9 MB, 복사된 파일 3 kB의 세 줄뿐입니다. 합계는 121 MB이며, `podman inspect -f '{{.Size}}'`를 실행하면 `120954487`로 이를 확인할 수 있습니다. `LABEL`과 `CMD`는 모두 `0B`입니다. 파일 시스템을 건드리지 않고 메타데이터만 기록하기 때문입니다. 또한 `#(nop)` 표시는 별도의 셸 명령이 실행되지 않았음을 뜻합니다.

지시어 개수와 레이어(layer) 개수를 혼동하지 마세요. `podman history -q ... | wc -l`은 **23**줄을 세지만, `podman inspect -f '{{len .RootFS.Layers}}'`는 **3**을 반환합니다. 오직 `FROM`, `RUN`, `COPY`, `ADD`만 파일 레이어를 생성합니다.

`history`가 이미지가 만들어진 과정을 보여 준다면, `inspect`는 완성된 최종 상태를 보여 줍니다. 옵션 없이 실행하면 전체 JSON을 출력하고, `-f`를 붙이면 원하는 필드만 추출할 수 있어 스크립트에서 주로 이 형식을 사용합니다.

```bash
podman inspect -f '{{.Config.Cmd}}' localhost/inventaire:0.4
podman inspect -f '{{index .Config.Labels "org.opencontainers.image.title"}}' localhost/inventaire:0.4
podman inspect -f '{{.Architecture}}/{{.Os}}' localhost/inventaire:0.4
```

```text
[cat /opt/inventaire/catalogue.txt]
inventaire
amd64/linux
```

### 한 번 기록된 데이터는 레이어에 그대로 남습니다

이 주제에서 가장 비싼 대가를 치르게 되는 함정입니다. 동일한 `FROM registry.access.redhat.com/ubi9/ubi-minimal:9.6`에서 출발하는 두 개의 Containerfile이 40 MiB 크기의 파일을 만든 뒤 삭제합니다. 하나는 두 개의 `RUN`으로 나누어 실행하고, 다른 하나는 하나의 `RUN` 안에서 처리합니다.

```dockerfile
# the "separee" version
RUN dd if=/dev/urandom of=/opt/archive.bin bs=1M count=40 status=none
RUN rm -f /opt/archive.bin

# the "groupee" version
RUN dd if=/dev/urandom of=/opt/archive.bin bs=1M count=40 status=none \
 && rm -f /opt/archive.bin
```

두 이미지 모두에서 해당 파일은 실제로 보이지 않습니다.

```text
$ podman run --rm localhost/purge:separee ls -l /opt/archive.bin
ls: cannot access '/opt/archive.bin': No such file or directory
```

그런데도 이미지 크기를 비교해 보면 다음과 같습니다.

```text
REPOSITORY:TAG                                   SIZE
localhost/purge:separee                          148 MB
localhost/purge:groupee                          106 MB
```

**아무도 더 이상 읽을 수 없는 파일 하나 때문에 42 MB 차이가 납니다.** `RUN`을 두 개로 나눈 버전의 `history`를 보면 원인이 그대로 드러납니다.

```text
SIZE        CREATED BY
2.05kB      /bin/sh -c rm -f /opt/archive.bin
41.9MB      /bin/sh -c dd if=/dev/urandom of=/opt/arch...
```

`rm`이 만든 레이어는 파일이 *삭제되었다*는 표시만 기록할 뿐, 그 아래 레이어에는 여전히 42 MB가 그대로 남아 있습니다. 레이어는 불변(immutable)이므로 그 위에 새로운 층을 쌓을 수 있을 뿐입니다. 따라서 규칙은 분명합니다. **임시 파일의 생성과 정리는 반드시 같은 `RUN` 안에서 함께 처리하세요.**

빌드 과정에는 큰 파일이 꼭 필요하지만 최종 이미지에는 필요 없는 경우라면 멀티 스테이지 빌드(multi-stage build)로 해결할 수 있습니다. 첫 번째 `FROM`에서 무거운 작업을 처리하고, 두 번째 `FROM`에서 깨끗하게 새로 시작해 필요한 결과물만 복사합니다.

```dockerfile
FROM registry.access.redhat.com/ubi9/ubi-minimal:9.6 AS travail
RUN dd if=/dev/urandom of=/opt/archive.bin bs=1M count=40 status=none
RUN sha256sum /opt/archive.bin > /opt/empreinte.txt

FROM registry.access.redhat.com/ubi9/ubi-minimal:9.6
COPY --from=travail /opt/empreinte.txt /opt/empreinte.txt
```

최종 이미지의 크기는 베이스 이미지와 동일한 **106 MB**이며, 42 MB 파일로부터 계산된 체크섬 파일만 깔끔하게 담겨 있습니다. 연계 가이드에서 이 기법과 이미지를 경량화하는 다른 방법들을 자세히 다룹니다.

### 태그 지정: `podman tag`, `latest` 그리고 `<none>` 이미지

`podman tag`는 이미지를 전혀 복사하지 않습니다. 같은 이미지를 가리키는 새 이름만 하나 더 붙입니다.

```bash
podman tag localhost/inventaire:0.4 localhost/inventaire:latest
podman tag localhost/inventaire:0.4 registry.exemple.lan/atelier/inventaire:stable
```

```text
REPOSITORY                               TAG      IMAGE ID      SIZE
registry.exemple.lan/atelier/inventaire  stable   0fb0af1ab155  121 MB
localhost/inventaire                     latest   0fb0af1ab155  121 MB
localhost/inventaire                     0.4      0fb0af1ab155  121 MB
```

**세 줄이 출력되지만 `IMAGE ID`는 하나뿐이고, 121 MB가 세 번 반복 표시됩니다.** 따라서 `SIZE` 열의 수치는 단순 합산해서는 안 됩니다. 이 시점에 121 MB로 표시되는 이름이 일곱 개 있어 단순 합산하면 847 MB였지만, `podman system df`가 보여 준 전체 이미지 저장소 사용량은 **222.6 MB**에 불과했습니다. 공통 레이어는 디스크에 한 번만 저장되기 때문입니다. 이 이름들 중 하나에 `podman rmi`를 실행해도 이름(태그)만 제거됩니다.

```text
Untagged: registry.exemple.lan/atelier/inventaire:stable
```

이름 앞의 접두사도 중요합니다. `localhost/`는 외부에 게시하지 않는 로컬 전용 이미지를 뜻하고, `registry.exemple.lan/atelier/…`는 `podman push`로 레지스트리에 올릴 때 필요한 이름입니다. 한편 `latest`는 "가장 최신 버전"을 뜻하는 것이 **아니라**, 태그를 생략했을 때 자동으로 붙는 기본 태그일 뿐입니다. `latest`를 건드리지 않고 `0.4`만 다시 빌드해 보면 이를 바로 확인할 수 있습니다.

```text
REPOSITORY            TAG      IMAGE ID      CREATED
localhost/inventaire  0.4      09f03c2f59f3  17 seconds ago
localhost/inventaire  latest   0fb0af1ab155  49 seconds ago
```

`latest`가 `0.4`보다 **오래된** 이미지입니다. 아무도 `latest` 태그를 자동으로 갱신해 주지 않습니다.

그렇다면 다시 빌드하기 전에 `0.4` 태그를 달고 있던 기존 이미지는 어떻게 되었을까요? 사라진 것이 아니라 이름만 잃어버렸습니다.

```text
$ podman images --filter dangling=true --format 'table {{.ID}}\t{{.Size}}'
IMAGE ID      SIZE
d756ef94e0c4  148 MB
bc5f1ccfccc4  121 MB
[...]
```

이것이 `podman images`에 `<none>`으로 표시되는 이른바 *dangling*(매달린) 이미지입니다. 다른 이미지와 마찬가지로 디스크 공간을 차지하며, 이 예제에서는 `podman image prune -f`로 14개를 정리해 전체 저장소 크기를 **222.7 MB에서 178 MB로** 줄였습니다.

### 디스크에 남는 것들

디스크 점유량을 있는 그대로 보여 주는 유일한 명령어는 `podman system df`입니다. 컨테이너 하나가 자신의 파일 시스템에 20 MB를 기록하고 있는 상태를 확인해 보겠습니다.

```text
TYPE           TOTAL       ACTIVE      SIZE        RECLAIMABLE
Images         20          1           178MB       178MB (100%)
Containers     1           1           20.98MB     0B (0%)
```

컨테이너는 이미지와 별도로 계산되는 자체 쓰기 가능 레이어(writable layer)를 가집니다. 그리고 컨테이너가 존재하는 동안에는 기반 이미지가 계속 묶여 있습니다.

```text
Error: image used by 8ee48969ad21[...]: image is in use by a container:
consider listing external containers and force-removing image
```

컨테이너를 삭제하면 `Containers` 행은 `0B`로 돌아가고 20.98 MB짜리 쓰기 레이어도 함께 사라지지만, **178 MB의 이미지는 그대로 남습니다**. 컨테이너를 삭제한다고 해서 원본 이미지까지 지워지는 것은 아니며, 단지 이미지에 걸려 있던 사용 잠금만 풀릴 뿐입니다.

이제 혼동하기 쉬운 두 가지 이미지 정리 명령어가 남습니다.

| 명령어 | 삭제 대상 |
|---|---|
| `podman image prune -f` | **이름 없는**(`<none>`) 이미지만 삭제 |
| `podman image prune -a -f` | 어떤 컨테이너도 사용하지 않는 **모든** 이미지 삭제 |

위 상태에서 `prune -f`를 실행하면 더 이상 `<none>` 이미지가 없으므로 아무것도 삭제되지 않는 반면, `prune -a -f`를 실행하면 20개의 이미지가 모두 삭제되어 `podman images`에는 헤더만 남고 `podman system df`도 전부 `0B`가 됩니다. 실제 디스크 사용량도 그대로 따라가며, 이것이 가장 확실한 검증입니다. 빈 저장소에서 이미지 세 개를 빌드해 별도로 측정했을 때 `du -sh ~/.local/share/containers`는 정리 전 **158 MB**에서 `prune -a -f` 후 **300 kB**로 줄어들었습니다. `podman system prune -a -f`를 쓰면 컨테이너, 이미지, 네트워크를 한 번에 정리할 수 있지만 확인 절차 없이 바로 삭제하므로, 공용 머신에서는 대상을 명시해 삭제하는 편이 안전합니다.

### 문제 해결 (트러블슈팅)

**`short-name resolution enforced but cannot prompt without a TTY`**: Podman이 스스로 해석할 수 없는 짧은 이름을 `FROM`에 적었을 때 발생합니다. 레지스트리와 태그를 포함해 전체 이미지 이름을 작성하세요.

**`possible escaping context directory error`**: `COPY ../file`처럼 상위 경로를 참조하면 절대 동작하지 않습니다. `COPY`는 `podman build`의 마지막 인자로 전달된 빌드 컨텍스트 디렉터리 하위에서만 파일을 읽을 수 있습니다.

**`no Containerfile or Dockerfile specified or found in context directory`**: 잘못된 디렉터리에서 빌드를 실행했거나 파일 이름이 다른 경우입니다. 파일 이름이 다르다면 `podman build -f mon-fichier -t nom:tag .`처럼 `-f` 옵션으로 직접 지정하세요.

**`unable to delete image "..." by ID with more than one tag [...]: please force removal`**: 하나의 이미지에 여러 이름이 붙어 있는 경우입니다. `podman rmi <name>:<tag>`으로 이름을 하나씩 제거하거나 `podman rmi -f`로 강제 삭제하세요.
