# TLS 인증서 읽기

## 상황

누군가 `serveur.crt` 파일을 건네주며 모든 관리자가 명령줄에서 답할 수 있어야 하는 기본 질문을 던졌습니다. 누구를 위한 인증서인지, 언제 만료되는지, 지문(fingerprint)은 무엇인지, 그리고 어떤 공개 키를 담고 있는지 확인해야 합니다.

핵심은 서버가 실행 중이지 않아도 `openssl`로 파일에서 직접 오프라인으로 이 모든 정보를 읽을 수 있다는 점입니다. 각 질문마다 해당하는 선택자(selector) 옵션이 있으며, 이를 찾아 적용해야 합니다. 테스트는 인증서에 대해 openssl을 다시 실행해 결과를 대조하므로, 수동으로 입력하거나 비어 있는 파일은 실패합니다.

연계 가이드(영문)에서 자세한 방법을 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/networks/fundamentals/tls-diagnostics/

## 과제 내용

### 미션

`challenge/work/` 디렉터리의 `serveur.crt` 파일에서 `openssl x509` 명령으로 네 가지 진단 결과물을 생성하세요.

### 목표 (생성할 파일)

1. `sujet.txt` — 인증서의 **주체(subject)**.
2. `dates.txt` — 인증서의 **유효 기간**.
3. `empreinte.txt` — **SHA-256 지문**.
4. `cle-publique.pem` — 추출한 **공개 키**.

### 제약 조건

- `openssl x509 -in serveur.crt -noout <선택자>` 명령만 사용하세요.
- 검증 과정에서는 인증서에 대해 **openssl을 다시 실행해** 결과를 비교하므로, 비어 있거나 수동으로 작성한 파일은 실패합니다.

### 검증

```bash
dsoxlab check l1-ssl-certificates
```
