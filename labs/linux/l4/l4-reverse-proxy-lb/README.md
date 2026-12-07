# 실습 — HAProxy로 웹 백엔드 부하 분산 구성

## 핵심 복습

[**HAProxy 연계 가이드**](https://www.stephane-robert.info/en/docs/linux/networking/haproxy/) (영문)

HAProxy는 L7 프록시입니다. `frontend`에서 포트를 바인딩하고, `backend`에서 실제 `server` 목록을 나열해 `balance` 정책으로 부하를 분산합니다. 서비스를 시작하기 전에는 반드시 `haproxy -c -f <cfg>` 명령으로 설정 파일의 문법을 검증하세요.

## 개념 및 실습 강의

이 강의의 예제는 실제 챌린지와 일부러 다르게 구성했습니다. **다른 도구**(nginx)로, **다른 포트**에서, **다른 백엔드** 앞에 프록시를 배치합니다. 의도적인 구성입니다. 리버스 프록시의 동작 원리는 어느 도구에서나 동일하고 키워드만 다를 뿐이므로, 여기서 시연하는 개념은 위 연계 가이드에 문법이 정리된 챌린지 도구(HAProxy)로 그대로 옮겨 적용할 수 있습니다.

아래의 모든 출력 결과는 클라이언트 머신(`10.10.30.1`)에서 AlmaLinux 10.2 VM(`10.10.30.13`)으로 요청을 보내 얻은 것입니다.

### 리버스 프록시와 로드 밸런서의 차이

두 용어는 자주 혼동됩니다. [리버스 프록시](https://www.stephane-robert.info/en/docs/services/network/reverse-proxy/) (영문) 가이드는 두 개념을 다음과 같이 구분합니다.

| 개념 | 역할 |
|---|---|
| **리버스 프록시(Reverse proxy)** | HTTP(S) 진입점: TLS 종단, 라우팅, 헤더 처리, 보안 |
| **로드 밸런서(Load balancer)** | 여러 서버로 트래픽 분산(L4 또는 L7) |

간단한 기준을 기억하세요. 리버스 프록시는 **하나의** 서비스로 요청을 중계하고, 로드 밸런서는 **여러** 서버로 트래픽을 분산합니다. 실무에서는 대부분 하나의 도구가 두 역할을 모두 수행하며, 단일 중계에서 부하 분산으로 전환하는 데는 설정 두 줄이면 충분합니다.

### 추가 설치 없이 백엔드 두 개 띄우기

서로 다른 응답을 돌려주는 서비스가 최소 두 개 필요합니다. 기본 이미지에 이미 들어 있는 Python의 `http.server` 모듈이면 충분합니다.

```bash
mkdir -p ~/workshop/alpha ~/workshop/beta
echo "response from server alpha" > ~/workshop/alpha/index.html
echo "response from server beta"  > ~/workshop/beta/index.html

cd ~/workshop
setsid nohup python3 -m http.server 9510 --bind 127.0.0.1 --directory alpha > alpha.log 2>&1 &
setsid nohup python3 -m http.server 9511 --bind 127.0.0.1 --directory beta  > beta.log  2>&1 &
```

`--bind 127.0.0.1` 옵션으로 수신 범위를 루프백(loopback) 인터페이스로 제한했습니다. 이렇게 하면 백엔드에는 프록시만 접근할 수 있고 외부 네트워크에서는 직접 접근할 수 없습니다. 실제 서버를 숨기는 것 자체가 이미 리버스 프록시의 중요한 장점입니다.

```bash
curl -s http://127.0.0.1:9510/ ; curl -s http://127.0.0.1:9511/
```

```text
response from server alpha
response from server beta
```

두 백엔드 모두 정상적으로 응답합니다. 이후 발생하는 모든 문제는 이 확인된 기준점을 바탕으로 진단할 수 있습니다.

### 프록시 설치와 단일 백엔드 중계 구성

이 실습의 AlmaLinux 10 이미지에는 웹 서버가 하나도 설치되어 있지 않습니다.

```bash
rpm -q nginx haproxy httpd
dnf -q repoquery --qf "%{name} %{version} %{reponame}" nginx haproxy httpd
```

```text
package nginx is not installed        [... same for haproxy and httpd ...]
nginx 1.26.3 appstream
haproxy 3.0.5 appstream
httpd 2.4.63 appstream
```

세 패키지 모두 배포판 기본 리포지토리인 **AppStream**에 들어 있으므로 서드파티 리포지토리나 EPEL이 필요 없습니다. 이 강의에서는 단일 중계와 부하 분산의 차이가 설정상 특히 또렷하게 드러나는 `nginx`를 설치해 진행합니다.

```bash
sudo dnf install -y nginx && nginx -v    # nginx version: nginx/1.26.3
```

리버스 프록시의 최소 설정은 `/etc/nginx/conf.d/` 아래에 파일 하나만 작성하면 됩니다.

```nginx
# /etc/nginx/conf.d/workshop-proxy.conf
server {
    listen 8008;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:9510;
        proxy_set_header Host $host;
    }
}
```

수신 포트를 아무 번호나 고른 것이 아닙니다. SELinux는 웹 서버가 미리 지정된 포트 목록에서만 수신하도록 허용하며, `8008`은 그 허용 목록에 포함되어 있습니다.

```bash
sudo semanage port -l | grep ^http_port_t
```

```text
http_port_t   tcp   80, 81, 443, 488, 8008, 8009, 8443, 9000
```

어떤 프록시를 쓰든 서비스를 시작하기 **전에** 먼저 설정을 검증하는 습관을 들이세요.

```bash
sudo nginx -t     # configuration file /etc/nginx/nginx.conf test is successful
sudo systemctl start nginx
```

### 순서대로 해결해야 하는 세 가지 장벽

RHEL 계열 배포판에서는 클라이언트와 백엔드 사이에 세 가지 장벽이 놓여 있으며, 반드시 **이 순서대로** 해결해야 합니다. 방화벽이 막고 있는 동안에는 SELinux 차단이 보이지 않고, SELinux가 막고 있는 동안에는 프록시 설정 오류가 보이지 않기 때문입니다.

**장벽 1, 방화벽.** 클라이언트 머신에서 요청을 보내 보겠습니다.

```bash
curl -sS --max-time 5 http://10.10.30.13:8008/
```

```text
curl: (7) Failed to connect to 10.10.30.13 port 8008 after 0 ms: Could not connect to server
```

특징이 뚜렷합니다. **클라이언트 측**에서 즉시(`after 0 ms`: 조용히 드롭된 것이 아니라 포트가 거부됨) 오류가 발생하고, 요청이 프록시에 도달하지 못했으므로 프록시 로그에는 **아무것도** 남지 않습니다. 포트를 **런타임(runtime) 전용**으로 열어 보겠습니다.

```bash
sudo firewall-cmd --add-port=8008/tcp     # success
sudo firewall-cmd --list-ports            # 8008/tcp
sudo firewall-cmd --permanent --list-ports # (비어 있음)
```

`--permanent`를 붙이지 않으면 다음 `firewall-cmd --reload`나 재부팅 시 규칙이 사라집니다. 일시적인 시연에는 이상적이지만 재부팅 후에도 유지되어야 하는 서비스에는 부족합니다. **존(zone)의 `ssh` 서비스는 절대 건드리지 마세요.** 머신에 접속할 수 있는 유일한 통로입니다.

**장벽 2, SELinux.** 포트가 열려 요청이 도달했지만 프록시가 `HTTP/1.1 502 Bad Gateway`를 반환합니다. 오류 로그를 보면 원인이 바로 드러납니다.

```bash
sudo tail -1 /var/log/nginx/error.log
```

```text
[crit] 13631#13631: *1 connect() to 127.0.0.1:9510 failed (13: Permission denied)
while connecting to upstream, client: 10.10.30.1, server: _, request: "GET / HTTP/1.1",
upstream: "http://127.0.0.1:9510/", host: "10.10.30.13:8008"
```

루프백 주소로의 `connect()` 호출에서 `Permission denied`가 나는 것은 일반 유닉스 권한 관점에서는 설명되지 않는 현상이며, 전형적인 SELinux 차단의 흔적입니다. 감사(audit) 로그로 이를 확정할 수 있습니다.

```bash
sudo ausearch --input /var/log/audit/audit.log -m AVC | grep name_connect | tail -1
```

```text
avc: denied { name_connect } for pid=13631 comm="nginx" dest=9510
scontext=system_u:system_r:httpd_t:s0 tcontext=system_u:object_r:unreserved_port_t:s0
```

웹 서버는 `httpd_t` 도메인에서 실행되며, 기본적으로 이 도메인은 임의의 포트로 나가는 아웃바운드 연결을 열 권한이 없습니다. 이 제한을 풀어 주는 불리언(boolean)은 [SELinux](https://www.stephane-robert.info/en/docs/linux/secure/selinux/) (영문) 가이드에 설명되어 있습니다.

```bash
getsebool httpd_can_network_connect     # httpd_can_network_connect --> off
sudo setsebool httpd_can_network_connect on
curl -sS http://10.10.30.13:8008/       # response from server alpha
```

`-P` 옵션 없이 설정하면 변경 사항이 메모리에만 적용되어 재부팅 후 사라집니다. 머신의 정책을 영구적으로 바꾸지 않는 시연 목적에 딱 맞습니다. 여기서 꼭 알아 두어야 할 점이 있습니다. `-P` 없이 바꾼 불리언은 영구 사용자 정의 항목만 보여 주는 `semanage boolean -l -C` 출력에 **나타나지 않습니다**. 현재 실제 동작 상태를 확인하려면 반드시 `getsebool`을 조회해야 합니다.

**장벽 3, 설정 오류.** 이번에는 아무것도 수신하지 않는 포트로 프록시를 일부러 가리켜 보겠습니다. HTTP 응답 코드는 **동일하게** `502`이지만 로그는 완전히 다릅니다.

```text
[error] connect() failed (111: Connection refused) while connecting to upstream,
client: 10.10.30.1, server: _, upstream: "http://127.0.0.1:9599/"
```

반드시 머릿속에 넣어 두어야 할 진단 표는 다음과 같습니다.

| 관찰되는 증상 | 프록시 로그 | 원인 |
|---|---|---|
| `curl: (7) Failed to connect` | 로그 전혀 없음 | 방화벽 차단 |
| `502 Bad Gateway` | `(13: Permission denied)` | SELinux 차단 |
| `502 Bad Gateway` | `(111: Connection refused)` | 백엔드 중단 또는 설정의 포트 오기입 |

두 개의 `errno` 숫자가 모든 것을 말해 줍니다. **13**은 "접근이 금지되었다", **111**은 "응답하는 대상이 없다"라는 뜻입니다.

### 부하 분산으로 전환하고 직접 검증하기

단일 리버스 프록시는 고정된 주소 하나로 요청을 중계합니다. 부하 분산으로 전환하려면 서버 **그룹**을 선언하고 그 그룹으로 중계하도록 바꾸면 됩니다.

```nginx
# /etc/nginx/conf.d/workshop-proxy.conf
upstream workshop_pool {
    server 127.0.0.1:9510;
    server 127.0.0.1:9511;
}

server {
    listen 8008;
    server_name _;

    location / {
        proxy_pass http://workshop_pool;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
    }
}
```

구조적으로 바뀐 것은 딱 하나입니다. `proxy_pass`가 단일 주소 대신 그룹 이름을 가리키도록 바뀌었습니다. 키워드만 다를 뿐 모든 프록시가 제공하는 동일한 전환 방식입니다. 또한 설정 파일만 보고 분산이 된다고 믿어서는 안 되며, 실제 분산 결과를 **직접 관찰**해야 합니다. 요청 열 번이면 충분합니다.

```bash
sudo nginx -t && sudo systemctl reload nginx
for i in $(seq 1 10); do curl -sS http://10.10.30.13:8008/; done
```

```text
response from server alpha
response from server beta
[... 8 lines, strict alternation ...]
```

이 테스트 도중 관찰된 함정이 하나 있습니다. `reload`가 진행되는 **도중에** 같은 반복문을 실행하자 `alpha` 응답이 8번, `beta` 응답이 2번 돌아왔습니다. 리로드가 완료되기 전 잠시 동안 두 세대의 워커(worker) 프로세스가 공존하며 각자 별도의 순환 카운터를 갖기 때문입니다. 측정은 반드시 리로드가 끝난 뒤에 수행하세요.

부하 분산이 가져다주는 두 번째 이점은 추가 비용 없이 얻어지는 장애 대응입니다. `beta`를 중지한 뒤 다시 여섯 번 요청을 보내 보겠습니다.

```bash
pkill -f "http.server 9511"
for i in $(seq 1 6); do curl -sS http://10.10.30.13:8008/; done
```

여섯 번의 응답이 모두 `alpha`에서 돌아오며 **클라이언트에게는 어떤 오류도 반환되지 않습니다**. 대신 프록시가 내부적으로 수행한 조치를 로그에 남깁니다.

```text
[error] connect() failed (111: Connection refused) ... upstream: "http://127.0.0.1:9511/"
[warn]  upstream server temporarily disabled while connecting to upstream ...
```

장애가 발생한 서버는 풀에서 자동으로 잠시 제외되었다가 일정 시간 뒤 다시 시도됩니다. 덕분에 백엔드 한 대의 장애가 최종 사용자에게는 전혀 드러나지 않습니다.

### X-Forwarded-For와 X-Real-IP 헤더

운영 환경에서 가장 자주 빠뜨리지만 겉으로는 티가 나지 않는 설정입니다. 서비스 자체는 멀쩡히 동작하지만 **애플리케이션 로그를 분석할 수 없게 됩니다**. 앞단에 프록시를 두면 백엔드는 클라이언트가 아니라 프록시와 직접 연결을 맺기 때문입니다. 수신한 HTTP 헤더를 그대로 출력하는 백엔드로 확인해 보면 사실이 명백합니다. `proxy_set_header` 설정이 전혀 없는 상태에서 `10.10.30.1`에서 보낸 요청의 결과입니다.

```text
Host: 127.0.0.1:9512
[... Connection, User-Agent, Accept ...]
127.0.0.1 - - [22/Jul/2026 16:33:29] "GET / HTTP/1.0" 200 -
```

백엔드는 모든 방문자가 `127.0.0.1`에서 왔다고 착각하며(마지막 줄의 접근 로그), 클라이언트가 원래 요청한 호스트 이름 정보도 잃어버립니다. 반면 앞선 설정의 세 가지 헤더 지시어를 추가하면 같은 요청이 다음과 같이 도착합니다.

```text
Host: 10.10.30.13
X-Real-IP: 10.10.30.1
X-Forwarded-For: 10.10.30.1
[... Connection, User-Agent, Accept ...]
```

| 헤더 | 전달하는 정보 |
|---|---|
| `Host` | 클라이언트가 요청한 호스트 이름(미지정 시 백엔드는 업스트림 그룹 주소를 보게 됨) |
| `X-Real-IP` | 프록시에 직접 연결한 직전 클라이언트의 IP 주소 |
| `X-Forwarded-For` | 요청이 거쳐 온 주소 체인(각 프록시가 자신의 직전 주소를 뒤에 덧붙임) |

`$proxy_add_x_forwarded_for` 변수는 기존 `X-Forwarded-For` 값을 덮어쓰지 않고 뒤에 **추가**하므로, 여러 프록시를 거치는 다단 구성에서도 전체 경로를 추적할 수 있습니다. 보안상 주의할 점도 따릅니다. 임의의 클라이언트가 위조된 `X-Forwarded-For` 헤더를 미리 실어 보낼 수 있으므로, 신뢰할 수 있는 값은 오직 **직접 관리하는** 엣지 프록시가 덧붙인 항목뿐입니다.

### 머신을 원래 상태로 되돌리기

시연 환경은 프로세스, 패키지, 두 가지 시스템 설정 순서로 빠짐없이 원복합니다.

```bash
pkill -f "http[.]server"
sudo systemctl stop nginx
sudo dnf remove -y nginx
sudo firewall-cmd --remove-port=8008/tcp
sudo setsebool httpd_can_network_connect off
```

무엇보다 짐작으로 넘기지 말고 실제로 원복되었는지 확인하세요.

```bash
sudo firewall-cmd --list-all          # ports: (비어 있음), services: cockpit dhcpv6-client ssh
getsebool httpd_can_network_connect   # httpd_can_network_connect --> off
sudo semanage boolean -l -C           # httpd_* 항목 없음
ss -tlnp                              # 22번 포트만 수신 대기 중
```

방화벽은 런타임 설정만 변경했으므로 `--permanent` 영역은 전혀 변하지 않았습니다. 반면 SELinux 불리언(boolean)은 프록시 패키지를 삭제해도 자동으로 초기화되지 않으므로 명시적으로 `off`로 되돌려야 합니다. 수동으로 변경한 `sysctl` 값과 똑같은 함정으로, 해당 설정을 쓰던 프로그램을 지워도 커널·정책 설정은 그대로 남습니다.
