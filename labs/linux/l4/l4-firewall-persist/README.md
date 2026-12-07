# 실습 — firewalld 서비스 영구 허용

## 핵심 복습

[**firewalld 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/secure/firewalld/) (영문)

`firewalld`는 **영역**(zone, 기본값 `public`) 단위로 트래픽을 필터링합니다. `firewall-cmd --add-service`는 런타임 설정만 변경하므로 리로드하거나 재부팅하면 사라집니다. `--permanent`는 영역 설정 파일에 기록하며, `--reload`는 영구 설정을 런타임에 반영합니다. 현재 적용된 목록은 `--list-services`(런타임)로, 영구 저장된 목록은 `--permanent --list-services`로 확인합니다.

`ssh`는 절대 제거하지 마세요. 관리 접속 통로가 즉시 차단됩니다.

## 개념 및 실습 강의

아래 예제에서는 AlmaLinux 10 시연 머신에서 **`8443/tcp` 개별 포트**와 이름 기반 서비스 `ftp`를 차례로 열어 보겠습니다. 실제 챌린지에서는 다른 서비스를 요구합니다. 여기서의 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 런타임과 영구 설정의 동작 원리를 익히는 것입니다.

여기에 실린 모든 출력 결과는 실습용 시연 머신에서 직접 수집한 것입니다.

### 규칙이 적용되는 범위: 영역(zone)

`firewalld`는 하나의 단일 규칙 목록이 아니라 **영역별로** 규칙 목록을 따로 관리합니다. 각 네트워크 인터페이스는 하나의 영역에 속하며, `--zone`을 지정하지 않은 명령은 **기본 영역**을 대상으로 실행됩니다.

```bash
sudo firewall-cmd --get-default-zone
sudo firewall-cmd --get-zone-of-interface=eth0
sudo firewall-cmd --get-active-zones
```

```text
public
public
public (default)
  interfaces: eth0
```

여기서는 두 값이 일치합니다. 기본 영역이 `public`이고 SSH 세션을 담당하는 `eth0`도 마침 `public`에 속해 있습니다. 하지만 **언제나 그렇다는 보장은 없으며**, 기본 설정이 우연히 그렇게 맞춰져 있을 뿐입니다. 네트워크 카드가 여러 개인 머신에서는 규칙을 추가하기 전에 두 가지를 모두 확인하세요.

`--list-all`은 활성 영역의 전체 상태를 보여 줍니다.

```bash
sudo firewall-cmd --list-all
```

```text
public (default, active)
  target: default
  [...]
  interfaces: eth0
  sources:
  services: cockpit dhcpv6-client ssh
  ports:
  [...]
  rich rules:
```

허용된 서비스는 세 개뿐이며 개별 포트는 하나도 열려 있지 않습니다. 그 외의 모든 트래픽은 차단되는 것이 출발점입니다. 목록에 있는 `ssh`는 현재 접속 통로이므로 절대 빠져서는 안 됩니다.

### 방화벽 동작을 확인하기 위한 테스트 포트

규칙이 실제로 작동하는지 증명하려면 그 뒤에서 수신 대기하는 프로세스가 있어야 합니다. 연결을 수락했다가 바로 끊는 초소형 TCP 서버 하나면 충분합니다.

```bash
nohup python3 -c 'import socketserver; socketserver.TCPServer(("",8443), socketserver.BaseRequestHandler).serve_forever()' >/dev/null 2>&1 &
ss -tlnp | grep 8443
```

```text
LISTEN 0      5      0.0.0.0:8443      0.0.0.0:*    users:(("python3",pid=28029,fd=3))
```

서비스가 모든 주소에서 수신 대기하고 있습니다. 이제 **다른 머신**에서 전용 클라이언트 없이 바로 연결을 시험해 보겠습니다.

```bash
timeout 5 bash -c 'exec 3<>/dev/tcp/<ip-de-la-vm>/8443'; echo $?
```

```text
bash: connect: No route to host
1
```

`No route to host`는 라우팅 장애가 아닙니다. 방화벽이 패킷을 단순히 무시하는 대신 명시적으로 **거부**(reject)했기 때문에 클라이언트가 이를 이렇게 표시한 것입니다. 서비스는 실행 중이지만 방화벽이 접근을 막고 있습니다.

### 런타임: 리로드하면 사라지는 임시 설정

```bash
sudo firewall-cmd --add-port=8443/tcp
sudo firewall-cmd --list-ports
sudo firewall-cmd --permanent --list-ports
```

```text
success
8443/tcp
```

두 번째 목록은 **비어 있습니다**. 규칙이 런타임에만 존재하기 때문입니다. 이제 다른 머신에서 연결을 시도하면 통과합니다(`echo $?`가 `0`을 반환합니다).

이제 리로드를 실행해 보겠습니다.

```bash
sudo firewall-cmd --reload
sudo firewall-cmd --list-ports
```

```text
success

```

다음 줄이 비어 있습니다. 열려 있던 포트가 모두 사라졌습니다. `--reload`는 영구 설정을 다시 읽어 들이면서 런타임에만 있던 규칙을 **전부 버립니다**. 다른 머신에서의 연결은 다시 `No route to host`를 반환하지만, 이미 수립되어 있던 SSH 세션은 끊기지 않고 유지됩니다(기존 TCP 연결은 리로드 이후에도 살아남습니다).

기억해야 할 동작 방식은 단순합니다. 런타임은 **임시 초안**입니다. 동시에 안전망 역할도 하므로, 런타임에서 실수를 저질렀다면 `--reload` 한 번으로 깨끗이 되돌릴 수 있습니다.

### 영구 설정: 디스크에 기록되지만 리로드 전까지는 미적용

반대 상황 역시 똑같이 당황스러울 수 있습니다.

```bash
sudo firewall-cmd --permanent --add-port=8443/tcp
sudo firewall-cmd --list-ports              # 런타임
sudo firewall-cmd --permanent --list-ports  # 영구 설정
```

```text
success

8443/tcp
```

규칙은 분명 저장되었지만, 다른 머신에서 접속해 보면 여전히 거부됩니다. `--permanent`는 **실행 중인 방화벽에는 영향을 주지 않고** 설정 파일만 디스크에 기록하기 때문입니다. 연계 가이드에서 "`--reload` 없이 `--permanent`로만 추가한 경우"로 요약하는 상황이 바로 이것입니다.

기록된 파일은 다음과 같습니다.

```bash
sudo ls -l /etc/firewalld/zones/
sudo cat /etc/firewalld/zones/public.xml
```

```text
-rw-r--r--. 1 root root 393 Jul 22 16:22 public.xml
```

```xml
<zone>
  <short>Public</short>
  [...]
  <service name="ssh"/>
  <service name="dhcpv6-client"/>
  <service name="cockpit"/>
  <port port="8443" protocol="tcp"/>
  <forward/>
</zone>
```

놀라운 사실이 하나 있습니다. **이 명령을 실행하기 전까지 `/etc/firewalld/zones/`는 비어 있었습니다.** 배포판이 제공하는 기본 `public` 영역 파일은 `/usr/lib/firewalld/zones/public.xml`에 있으며, `--permanent`로 처음 쓰기 작업을 할 때 로컬 복사본이 만들어집니다. 따라서 이 디렉터리가 비어 있다고 해서 "영구 규칙이 없다"는 뜻이 아니라, "아직 사용자 정의한 내용이 없다"는 뜻입니다.

이제 남은 단계는 적용뿐입니다.

```bash
sudo firewall-cmd --reload
sudo firewall-cmd --list-ports
```

```text
success
8443/tcp
```

이번에는 연결이 통과하며, 재부팅한 뒤에도 계속 유지됩니다.

### `--runtime-to-permanent`와 그 부수 효과

런타임에서 여러 차례 테스트를 거쳐 원하는 상태에 도달했다면, 명령어 하나로 현재 런타임 상태를 한꺼번에 영구 저장할 수 있습니다.

```bash
sudo firewall-cmd --runtime-to-permanent
sudo firewall-cmd --permanent --list-services
sudo firewall-cmd --permanent --list-ports
```

```text
success
cockpit dhcpv6-client ftp ssh
8443/tcp
```

편리하지만 부수 효과를 정확히 알고 써야 합니다. 이 명령은 수정한 영역만 저장하는 것이 아니라 **모든 영역 파일을 다시 씁니다**. 이 명령 한 번을 실행한 뒤 영역 디렉터리를 확인해 보면 파일이 1개에서 11개로 늘어나 있으며, 정책 파일 6개까지 함께 생성됩니다.

```text
block.xml  dmz.xml  drop.xml  external.xml  home.xml  internal.xml
nm-shared.xml  public.xml  public.xml.old  trusted.xml  work.xml
```

규칙 내용 자체가 바뀐 것은 아니지만(`/usr/lib/firewalld/`의 원본과 비교해 서식 외에는 동일합니다), 이 로컬 복사본들이 이제 모든 영역에 걸쳐 배포판 기본 정의를 **덮어쓰고 가리게 됩니다**. 장기 운영하는 서버에서는 파일 하나만 건드리는 명시적인 `--permanent` 후 `--reload` 순서를 권장합니다.

### 이름 기반 서비스와 포트 번호: 서로 분리된 두 목록

`firewalld`에서 "서비스"는 하나 이상의 포트를 가리키는 별칭입니다. 포트를 열기 전에 정의 내용을 먼저 확인할 수 있습니다.

```bash
sudo firewall-cmd --info-service=ftp
```

```text
ftp
  ports: 21/tcp
  protocols:
  source-ports:
  modules:
  destination:
  includes:
  helpers: ftp
```

따라서 `--add-service=ftp`는 `21/tcp`를 열 뿐 아니라 연결 추적용 `helper`까지 함께 활성화합니다. 반면 `--add-port=21/tcp`는 오직 포트 번호만 열 뿐 그 외에는 아무것도 하지 않습니다. 두 방식은 처리하는 범위가 다르며, 무엇보다 서로 다른 목록에서 조회됩니다.

```bash
sudo firewall-cmd --add-service=ftp
sudo firewall-cmd --list-services
sudo firewall-cmd --list-ports
```

```text
success
cockpit dhcpv6-client ftp ssh
8443/tcp
```

두 목록은 완전히 분리되어 있습니다. `--list-services`는 `--add-port`로 추가한 포트를 **절대** 표시하지 않으며, 그 반대도 마찬가지입니다. 엉뚱한 목록에서 확인하면 허용된 서비스가 없는 것처럼 보일 수 있습니다. 헷갈릴 때는 두 목록을 한꺼번에 보여 주는 `--list-all`을 사용하세요.

선택 기준은 명확합니다. 정의된 서비스가 있다면 가독성과 유지보수성이 뛰어난 이름 기반 서비스를 사용하고, 비표준 포트를 쓰는 서비스에만 개별 포트 번호를 사용하세요.

### 올바른 규칙을 잘못된 영역에 넣은 경우

가장 흔하면서도 아무 경고가 없어 놓치기 쉬운 실수입니다. `firewall-cmd`가 `success`를 반환했는데도 트래픽이 전혀 통과하지 않습니다.

```bash
sudo firewall-cmd --remove-port=8443/tcp             # 기본 영역
sudo firewall-cmd --zone=work --add-port=8443/tcp    # "work" 영역
sudo firewall-cmd --zone=work --list-ports
sudo firewall-cmd --list-ports
sudo firewall-cmd --get-active-zones
```

```text
success
success
8443/tcp

public (default)
  interfaces: eth0
```

`work` 영역에 포트가 분명히 열렸고 명령도 성공했지만, 다른 머신에서 접속해 보면 여전히 거부됩니다. **`work` 영역에 속한 인터페이스가 하나도 없으므로** 그 규칙을 통과하는 패킷 자체가 없기 때문입니다. 트래픽은 `eth0`으로 들어오므로 `public` 영역에 속합니다.

따라서 먼저 `--get-active-zones`로 활성 영역을 확인한 뒤 `--zone=<that one>`을 지정하는 습관을 들이세요. 활성 영역이 이미 기본 영역이라면 `--zone`은 생략해도 됩니다.

### 설정 원복과 절대 해서는 안 되는 작업

영구 규칙을 제거할 때도 추가할 때와 똑같은 두 단계 명령을 사용합니다.

```bash
sudo firewall-cmd --permanent --remove-port=8443/tcp
sudo firewall-cmd --permanent --remove-service=ftp
sudo firewall-cmd --reload
sudo firewall-cmd --list-all
```

```text
public (default, active)
  [...]
  services: cockpit dhcpv6-client ssh
  ports:
  [...]
```

초기 상태로 깔끔하게 복구되었습니다. 반면 다음 세 가지 작업은 실행 즉시 현재 세션을 끊어 버리며, 두 번째 관리자 계정도 같은 포트를 사용하므로 구제해 주지 못합니다.

- 활성 영역에서 `--remove-service=ssh` 실행
- `ssh`를 허용하지 않는 `drop` 또는 `block`으로 `--set-default-zone=drop` 변경(`--list-all`에서 `services:`가 비어 있음)
- 들어오는 트래픽과 나가는 트래픽을 **모두** 차단하는 `--panic-on` 실행

연계 가이드에서는 이 명령들을 침해 사고 대응 도구로 소개하며, 반드시 비상 콘솔 접속 수단이 확보된 상태에서만 사용해야 합니다.

일상적인 트러블슈팅에서는 두 가지 명령만으로도 충분합니다. 활성 영역이 실제로 무엇을 허용하는지 보여 주는 `firewall-cmd --list-all`과, 차단된 패킷을 `journalctl -u firewalld`에 기록하게 해 주는 `sudo firewall-cmd --set-log-denied=unicast`입니다. 확인을 마친 뒤에는 로그 기록 설정을 다시 `off`로 되돌려 두세요.

그 밖의 증상(규칙은 보이지만 적용되지 않음, 재부팅 후 규칙 사라짐, 포트는 열렸지만 서비스에 접속 불가 등)은 연계 가이드의 트러블슈팅 표에서 자세히 다루므로, 실습을 시작하기 전에 미리 읽어 두면 큰 도움이 됩니다.
