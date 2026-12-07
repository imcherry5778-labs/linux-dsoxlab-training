# 백엔드 앞에 로드 밸런서 배치하기

## 상황

다른 호스트에서 웹 백엔드가 실행되며 페이지를 제공하고 있습니다. 클라이언트의 요청이 백엔드에
직접 도달해서는 안 되며, 이 프런트 호스트의 **HAProxy**를 거쳐 리버스 프록시와 부하 분산을
통해 백엔드로 전달되어야 합니다. 또한 재부팅 후에도 서비스가 유지되어야 합니다.

핵심은 HAProxy가 애플리케이션 계층(L7) 프록시라는 점입니다. `frontend`가 연결을 수신하고,
`backend`가 이를 실제 서버로 전달하며, 부하 분산 정책이 대상 서버를 선택합니다. 최종적으로
이 호스트에서 `http://localhost/`로 보낸 요청이 백엔드의 페이지를 반환해야 합니다.

자세한 절차는 연계 가이드(영문)에서 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/networking/haproxy/

## 과제 내용

### 미션

백엔드 웹 서버 앞에 HAProxy를 배치해 요청을 부하 분산하도록 구성하세요.

### 목표 (기대 상태)

1. `/etc/haproxy/haproxy.cfg`: `*:80`에서 수신하는 `frontend`와 백엔드 호스트의 80번 포트를 가리키는 `server`가 포함된 `backend`를 구성해야 합니다.
2. `haproxy` 서비스가 실행 중이며 활성화(enabled)되어 있어야 합니다.
3. `curl http://localhost/` 실행 시 프록시를 통해 백엔드 페이지인 `backend-ok`가 반환되어야 합니다.

### 제약 조건

- 백엔드 IP는 `/root/lb-backend.env` 파일에 들어 있습니다.
- 서비스를 시작하기 전에 `haproxy -c`로 설정을 먼저 검증하세요.
- 검증 과정에서는 서비스 상태와 프록시를 거친 실제 요청 결과를 확인합니다.

### 검증

```bash
dsoxlab check l4-reverse-proxy-lb
```
