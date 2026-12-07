# 실습 — TLS 인증서 검사

## 핵심 복습

[**TLS 진단 연계 가이드**](https://www.stephane-robert.info/en/docs/networks/fundamentals/tls-diagnostics/) (영문)

`openssl x509 -in cert -noout <선택자>` 명령으로 인증서를 오프라인에서 읽을 수 있습니다. `-subject`(대상 주체), `-issuer`(서명한 발급자), `-dates`(유효 기간), `-fingerprint -sha256`(고유 식별 해시 지문), `-pubkey`(내장된 공개 키) 등의 선택자를 사용하며, 서버가 실행 중일 필요는 없습니다.

## 개념 및 실습 강의

아래 예제에서는 `~/pki-atelier` 디렉터리에서 `api.interne.test`라는 내부 API용 인증서를 직접 생성하고 검사합니다. 실제 챌린지에서는 다른 이름이 들어간 별도의 인증서가 주어지며 다른 출력 파일들을 요구합니다. 목표는 명령어 한 줄을 그대로 복사하는 것이 아니라 인증서를 읽고 검증하는 방법을 익히는 것입니다.

모든 실습은 네트워크나 공인 인증 기관 없이 **오프라인**으로 진행합니다. 그래야 결과를 일관되게 재현할 수 있기 때문입니다. 여기에 실린 출력 결과는 **OpenSSL 3.5.5**가 설치된 AlmaLinux 10에서 얻은 것이며, 이전 버전에서는 텍스트 형식이 다를 수 있습니다. 키가 새로 생성되므로 지문, 일련번호, 날짜 값은 여러분의 환경에서 당연히 다르게 나옵니다. 중요한 것은 구체적인 값 자체가 아니라 출력 결과의 **형식**을 알아보는 것입니다.

```bash
mkdir -p ~/pki-atelier && cd ~/pki-atelier
openssl version
# OpenSSL 3.5.5 27 Jan 2026 (Library: OpenSSL 3.5.5 27 Jan 2026)
```

### 혼동하지 말아야 할 세 가지 객체

이 실습의 모든 내용은 다음 세 가지 용어에서 출발합니다.

- **개인 키**(private key)는 서버의 비밀 정보입니다. 이 파일은 절대로 머신 밖으로 나가서는 안 됩니다.
- **CSR**(*Certificate Signing Request*, 인증서 서명 요청)은 발급 **요청서**입니다. 서버의 신원 정보와 **공개 키**를 담고 있으며, 인증 기관에 제출합니다.
- **인증서**(certificate)는 **서명된** CSR입니다. 해당 공개 키가 정말로 이 신원(주체)에 속한다는 사실을 인증 기관이 보증한다는 증명서입니다.

**자체 서명**(self-signed) 인증서는 인증 기관을 거치지 않고 서버가 자신의 인증서에 직접 서명한 것입니다. 기본적으로 어떤 클라이언트도 이를 신뢰하지 않습니다. **내부 인증 기관**(CA)을 두면 이 문제가 해결됩니다. 클라이언트가 내부 CA를 한 번만 신뢰하도록 등록해 두면, 그 CA가 서명한 내부 인증서를 모두 신뢰하게 됩니다.

### 개인 키 생성하기

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out api.key
```

명령어가 소수를 찾는 동안 표준 오류로 점(`.`)이 쏟아져 나옵니다. 이는 정상적인 진행 표시이며 오류 메시지가 아닙니다.

이론 설명에서 자주 놓치는 세부 사항이 하나 있습니다. 생성된 키 파일의 권한은 머신의 `umask`(`0022`)라면 일반 파일에 `0644`가 부여되어야 함에도 **이미** `0600`으로 설정되어 있습니다.

```bash
umask                                 # 0022
touch temoin.txt ; stat -c '%a %n' temoin.txt api.key
```

```text
644 temoin.txt
600 api.key
```

복사하거나 이동한 키 파일의 권한을 바로잡는 습관으로 `chmod 600 api.key`를 실행하는 것은 여전히 좋지만, 여기서는 별도로 수정할 필요가 없습니다. `openssl genpkey`가 직접 권한을 제한해 생성했기 때문입니다. 누구나 읽을 수 있는 개인 키가 유출되면 공격자가 서비스를 사칭할 수 있으므로, 개인 키는 다른 서버로 복사하지 말고 버전 관리 시스템에도 절대 올리지 마세요.

### 서명 요청(CSR)과 `subjectAltName` 생성하기

인증서에서 결정적인 역할을 하는 필드는 **`subjectAltName`** (SAN)입니다. 이 필드에 인증서가 보증할 도메인 이름 목록이 들어갑니다. `-subj`는 대화형 질문 없이 주체 정보를 바로 채워 넣고, `-addext`는 확장 필드를 추가합니다.

```bash
openssl req -new -key api.key -out api.csr \
  -subj "/C=FR/O=Atelier Interne/CN=api.interne.test" \
  -addext "subjectAltName=DNS:api.interne.test,DNS:api-v2.interne.test"

openssl req -in api.csr -noout -subject
openssl req -in api.csr -noout -text | grep -A1 "Subject Alternative Name"
openssl req -in api.csr -noout -verify
```

```text
subject=C=FR, O=Atelier Interne, CN=api.interne.test
                X509v3 Subject Alternative Name:
                    DNS:api.interne.test, DNS:api-v2.interne.test
Certificate request self-signature verify OK
```

`=` 앞뒤에 공백이 없는 `C=FR` 표기에 주목하세요. 많은 문서에서는 `C = FR`처럼 공백을 둔 형태를 보여 주는데, 이는 같은 정보를 다르게 서식화한 것일 뿐이며 `-nameopt` 옵션으로 두 형식을 전환할 수 있습니다.

```bash
openssl req -in api.csr -noout -subject
openssl req -in api.csr -noout -subject -nameopt oneline
```

```text
subject=C=FR, O=Atelier Interne, CN=api.interne.test
subject=C = FR, O = Atelier Interne, CN = api.interne.test
```

실무적인 영향은 분명합니다. 문서만 보고 `grep 'CN = api.interne.test'`라고 작성하면 이 머신에서는 아무것도 찾지 못합니다. 출력의 공백 형식을 짐작하지 말고 실제 출력을 먼저 확인하세요.

### 빠른 방법: 자체 서명 인증서

로컬 테스트용이라면 `-x509` 옵션으로 CSR과 인증 기관 없이 곧바로 인증서를 만들 수 있습니다.

```bash
openssl req -x509 -key api.key -out api-autosigne.crt -days 365 \
  -subj "/C=FR/O=Atelier Interne/CN=api.interne.test" \
  -addext "subjectAltName=DNS:api.interne.test"
```

이제 그 안에 실제로 무엇이 기록되었는지 확인해 보세요. 요청한 내용과 다른 설정이 들어가 있습니다.

```bash
openssl x509 -in api-autosigne.crt -noout -text | sed -n '/X509v3 extensions/,/Signature Algorithm/p'
```

```text
        X509v3 extensions:
            X509v3 Subject Key Identifier:
                58:22:CD:6C:FE:5F:AB:E9:92:17:20:4D:76:6B:D8:12:12:C7:89:29
            X509v3 Authority Key Identifier:
                58:22:CD:6C:FE:5F:AB:E9:92:17:20:4D:76:6B:D8:12:12:C7:89:29
            X509v3 Basic Constraints: critical
                CA:TRUE
            X509v3 Subject Alternative Name:
                DNS:api.interne.test
```

`openssl req -x509`는 기본적으로 인증서에 **`CA:TRUE`** 표시를 넣습니다. 즉, 서비스용 인증서가 기술적으로는 인증 기관(CA)으로 취급됩니다. 일반 리프 인증서(최하위 서비스 인증서)로 만들려면 반대 설정을 명시적으로 강제해야 합니다.

```bash
openssl req -x509 -key api.key -out api-feuille.crt -days 365 \
  -subj "/C=FR/O=Atelier Interne/CN=api.interne.test" \
  -addext "subjectAltName=DNS:api.interne.test" \
  -addext "basicConstraints=critical,CA:FALSE"

openssl x509 -in api-feuille.crt -noout -ext basicConstraints
```

```text
X509v3 Basic Constraints: critical
    CA:FALSE
```

리프 인증서이든 아니든 자체 서명 인증서는 검증 시 거부되며, 이것이 정상적인 동작입니다.

```bash
openssl verify api-feuille.crt
```

```text
C=FR, O=Atelier Interne, CN=api.interne.test
error 18 at 0 depth lookup: self-signed certificate
error api-feuille.crt: verification failed
```

TLS 진단 과정에서 자주 마주치는 `Verify return code`의 오류 코드 **18**을 서버 없이도 로컬에서 이렇게 그대로 재현할 수 있습니다.

### 내부 인증 기관(CA) 구성하기

CA는 **인증 기관으로 표시된** 키와 인증서 한 쌍입니다. 전체 신뢰 체인을 보호해야 하므로 키 길이를 더 길게 생성합니다.

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out ca-atelier.key

openssl req -x509 -key ca-atelier.key -out ca-atelier.crt -days 3650 \
  -subj "/C=FR/O=Atelier Interne/CN=Autorite Atelier" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"

openssl x509 -in ca-atelier.crt -noout -ext basicConstraints,keyUsage
```

```text
X509v3 Basic Constraints: critical
    CA:TRUE
X509v3 Key Usage: critical
    Certificate Sign, CRL Sign
```

`CA:TRUE`는 이 인증서가 다른 인증서에 서명할 수 있음을 허용하고, `keyCertSign`은 해당 키의 용도가 인증서 서명임을 선언합니다.

구문에 주의하세요. 여러 확장 필드를 조회할 때는 **쉼표로 구분한 하나의 목록**으로 지정해야 합니다. 옵션을 여러 번 반복해도 누적되지 않고 아무 경고 없이 마지막 옵션만 남습니다.

```bash
openssl x509 -in ca-atelier.crt -noout -ext basicConstraints -ext keyUsage
```

```text
X509v3 Key Usage: critical
    Certificate Sign, CRL Sign
```

`basicConstraints`가 아무런 경고도 없이 출력에서 사라졌습니다. 이런 세부 동작을 모르면 인증서에 확장 필드가 빠져 있다고 잘못 판단하기 쉽습니다.

### 서명과 `subjectAltName` 유실 함정

이제 내부 CA가 CSR에 서명합니다. 원리를 정확히 익히기 위해 먼저 흔히 저지르는 실수를 그대로 재현해 보겠습니다.

```bash
openssl x509 -req -in api.csr -CA ca-atelier.crt -CAkey ca-atelier.key \
  -CAcreateserial -out api-sans-san.crt -days 365
```

```text
Certificate request self-signature ok
subject=C=FR, O=Atelier Interne, CN=api.interne.test
```

```bash
openssl x509 -in api-sans-san.crt -noout -ext subjectAltName
```

```text
No extensions in certificate
```

CSR에 들어 있던 SAN이 **유실**되었습니다. 이 한 줄짜리 출력에는 두 가지 함정이 숨어 있습니다.

- 메시지가 오해를 불러일으킵니다. 실제로 인증서에 확장 필드가 아예 없는 것은 아닙니다(`-text`로 보면 `Subject Key Identifier`와 `Authority Key Identifier`가 들어가 있습니다). 다만 요청한 `subjectAltName` 확장이 없을 뿐입니다.
- 종료 코드가 **`0`입니다**. 따라서 `if openssl x509 -ext subjectAltName …`처럼 종료 코드만 검사하는 스크립트는 모든 것이 정상이라고 착각합니다. 종료 코드가 아니라 출력 내용을 검사하세요.

올바르게 서명하려면 CSR의 확장 필드를 인증서로 복사해 주는 **`-copy_extensions copy`** 옵션이 필요합니다.

```bash
openssl x509 -req -in api.csr -CA ca-atelier.crt -CAkey ca-atelier.key \
  -CAcreateserial -out api.crt -days 365 -copy_extensions copy

openssl x509 -in api.crt -noout -subject -issuer
openssl x509 -in api.crt -noout -ext subjectAltName
openssl verify -CAfile ca-atelier.crt api.crt
```

```text
subject=C=FR, O=Atelier Interne, CN=api.interne.test
issuer=C=FR, O=Atelier Interne, CN=Autorite Atelier
X509v3 Subject Alternative Name:
    DNS:api.interne.test, DNS:api-v2.interne.test
api.crt: OK
```

`-CAcreateserial`은 발급 일련번호를 기록하는 `ca-atelier.srl` 파일도 함께 생성합니다. 동일한 인증 기관에서 발급한 두 인증서는 절대로 같은 일련번호를 가져서는 안 되기 때문입니다.

`-CAfile` 없이 같은 검증을 실행하면 누구를 신뢰해야 할지 모르기 때문에 실패합니다.

```bash
openssl verify api.crt
```

```text
C=FR, O=Atelier Interne, CN=api.interne.test
error 20 at 0 depth lookup: unable to get local issuer certificate
error api.crt: verification failed
```

이것이 바로 오류 코드 **20**, `unable to get local issuer certificate`(로컬 발급자 인증서를 찾을 수 없음)입니다. 서버가 중간/루트 인증서 체인을 함께 제공하지 않을 때 클라이언트도 똑같은 오류 코드를 마주합니다. 따라서 서버 측에서는 리프 인증서**와** 인증 기관 인증서를 하나의 파일로 이어 붙여 제공합니다.

```bash
cat api.crt ca-atelier.crt > fullchain.pem
grep -c "BEGIN CERTIFICATE" fullchain.pem      # 2
```

### 인증서 읽기: 기본 확인 항목

인증서를 읽는 방법은 언제나 같습니다. PEM 본문 출력을 생략하는 `-noout` 뒤에 원하는 선택자를 붙이면 되며, 서버는 필요하지 않습니다.

```bash
openssl x509 -in api.crt -noout -subject -issuer -dates
openssl x509 -in api.crt -noout -fingerprint -sha256
```

```text
subject=C=FR, O=Atelier Interne, CN=api.interne.test
issuer=C=FR, O=Atelier Interne, CN=Autorite Atelier
notBefore=Jul 22 14:17:01 2026 GMT
notAfter=Jul 22 14:17:01 2027 GMT
sha256 Fingerprint=4C:48:77:38:83:55:DB:12:11:6D:E3:CB:9E:3A:E4:65:89:3F:81:11:17:6C:AC:D0:49:4F:8A:AD:85:AA:20:D6
```

`subject`와 `issuer`가 서로 다르므로 제3자(CA)가 서명한 인증서임을 알 수 있습니다. 둘이 같다면 자체 서명 인증서입니다. **SHA-256 지문**은 인증서 전체에 대한 해시 요약값으로, 단 1바이트만 바뀌어도 완전히 달라집니다. 따라서 두 사본이 동일한지 비교하거나 실제로 배포된 인증서를 기록할 때 신뢰할 수 있는 식별자로 쓰입니다.

마지막으로 인증서에는 개인 키에 대응하는 **공개 키**가 들어 있습니다. 세 곳에서 공개 키를 각각 추출해 비교해 보면 이를 증명할 수 있습니다.

```bash
openssl x509 -in api.crt  -noout -pubkey  | openssl sha256
openssl pkey -in api.key  -pubout         | openssl sha256
openssl req  -in api.csr  -noout -pubkey  | openssl sha256
```

```text
SHA2-256(stdin)= 1adee5c51f71a45a806a021d4501efbc57d9e55fb176e8c36ae46fad2180220a
SHA2-256(stdin)= 1adee5c51f71a45a806a021d4501efbc57d9e55fb176e8c36ae46fad2180220a
SHA2-256(stdin)= 1adee5c51f71a45a806a021d4501efbc57d9e55fb176e8c36ae46fad2180220a
```

세 해시값이 모두 일치합니다. 개인 키, 서명 요청, 인증서가 모두 같은 암호 키 쌍에 속한다는 뜻입니다. 반면 인증 기관의 해시값은 당연히 다릅니다.

```text
SHA2-256(stdin)= f91e51da80efdac93543a5409a8e5ad7f66008f3f82228bc7e257720282e90c2
```

서비스가 개인 키와 인증서가 서로 맞지 않는다는 오류를 내며 시작을 거부할 때 가장 먼저 실행해야 할 검증 방법이 바로 이것입니다.

### 유효 기간: 가장 흔한 함정

인증서는 `notBefore`와 `notAfter` 사이에서만 유효합니다. 가장 전형적인 두 가지 장애 상황을 직접 만들어 보겠습니다. `-not_before`와 `-not_after` 옵션은 `YYYYMMDDHHMMSSZ` 형식의 날짜를 받습니다.

이 두 옵션은 **비교적 최근에 추가된 기능**입니다. 이 머신의 OpenSSL 3.5에는 존재하지만 OpenSSL 3.0(Debian 12, Ubuntu 22.04)에는 없어서 `openssl x509 -help`에도 나오지 않습니다. 그런 환경에서는 `openssl ca` 하위 명령의 `-startdate`와 `-enddate`가 같은 역할을 합니다. 먼저 현재 환경에서 지원하는지 확인하세요.

```bash
openssl x509 -help 2>&1 | grep -E 'not_before|not_after'
```

```bash
openssl x509 -req -in api.csr -CA ca-atelier.crt -CAkey ca-atelier.key \
  -CAcreateserial -out api-expire.crt -copy_extensions copy \
  -not_before 20240101000000Z -not_after 20240401000000Z

openssl x509 -in api-expire.crt -noout -dates
openssl verify -CAfile ca-atelier.crt api-expire.crt
```

```text
notBefore=Jan  1 00:00:00 2024 GMT
notAfter=Apr  1 00:00:00 2024 GMT
C=FR, O=Atelier Interne, CN=api.interne.test
error 10 at 0 depth lookup: certificate has expired
error api-expire.crt: verification failed
```

다른 한 가지 장애는 더 드물지만 훨씬 당혹스럽습니다. 클라이언트 시계가 느리거나 인증서가 미래 시점부터 유효하도록 미리 발급된 경우에 발생합니다.

```bash
openssl x509 -req -in api.csr -CA ca-atelier.crt -CAkey ca-atelier.key \
  -CAcreateserial -out api-futur.crt -copy_extensions copy \
  -not_before 20300101000000Z -not_after 20310101000000Z

openssl verify -CAfile ca-atelier.crt api-futur.crt
```

```text
C=FR, O=Atelier Interne, CN=api.interne.test
error 9 at 0 depth lookup: certificate is not yet valid
error api-futur.crt: verification failed
```

모니터링 용도로는 `-checkend N` 옵션을 사용합니다. 이 옵션은 **종료 코드**로 답을 돌려줍니다. `N`초 뒤에도 인증서가 유효하면 `0`, 만료되면 `1`을 반환합니다.

```bash
openssl x509 -in api.crt -noout -checkend 0 ; echo "code $?"
openssl x509 -in api-expire.crt -noout -checkend 0 ; echo "code $?"
```

```text
Certificate will not expire
code 0
Certificate will expire
code 1
```

유효 기간이 10일짜리인 인증서를 두고 "앞으로 30일 동안 버틸 수 있는가?"를 확인하려면 다음과 같이 실행합니다.

```bash
openssl x509 -req -in api.csr -CA ca-atelier.crt -CAkey ca-atelier.key \
  -CAcreateserial -out api-court.crt -days 10 -copy_extensions copy

openssl x509 -in api-court.crt -noout -dates
openssl x509 -in api-court.crt -noout -checkend 2592000 ; echo "code $?"
```

```text
notBefore=Jul 22 14:18:13 2026 GMT
notAfter=Aug  1 14:18:13 2026 GMT
Certificate will expire
code 1
```

눈치채기 어려워 반드시 알아 두어야 할 `-checkend`의 한계가 하나 있습니다. 아직 유효 시작일이 되지 않은 인증서에 다시 실행해 보겠습니다.

```bash
openssl x509 -in api-futur.crt -noout -checkend 0 ; echo "code $?"
```

```text
Certificate will not expire
code 0
```

인증서가 **아직 유효하지 않은데도** `-checkend`는 `0`을 반환합니다. 이 옵션은 오직 `notAfter`만 확인하기 때문입니다. 따라서 `-checkend`만 검사하는 모니터링은 실제로는 사용할 수 없는 인증서를 그대로 통과시키게 됩니다. 최종 판정은 반드시 `openssl verify`로 해야 합니다.

### `openssl verify`가 거부하는 것과 통과시키는 것

두 가지 사례는 말로만 믿기보다 직접 실행해 볼 가치가 있습니다.

**첫 번째 사례: `subjectAltName`이 없는 인증서**. 어디서나 읽을 수 있는 원칙에 따르면 SAN이 없는 인증서는 `CN`만으로는 인정되지 않고 거부되어야 합니다. SAN이 유실되었지만 `CN`은 올바른 `api-sans-san.crt`를 다시 꺼내 검증해 보겠습니다.

```bash
openssl verify -CAfile ca-atelier.crt -verify_hostname api.interne.test api-sans-san.crt
```

```text
api-sans-san.crt: OK
```

통과되었습니다. 이 머신의 OpenSSL 체인(그리고 이를 사용하는 `curl`)은 DNS 유형의 SAN이 없으면 `CN`으로 대체해(fallback) 검사합니다. 루프백 주소에 인증서를 직접 띄워 실제 클라이언트로 접속해 봐도 똑같이 확인됩니다.

```bash
openssl s_server -accept 8443 -cert api-sans-san.crt -key api.key -www -quiet &
curl -sS -o /dev/null -w 'http=%{http_code}\n' --cacert ca-atelier.crt \
  --resolve api.interne.test:8443:127.0.0.1 https://api.interne.test:8443/
```

```text
http=200
```

이 결과가 뜻하는 바는 중요합니다. 연계 가이드에서는 최신 클라이언트가 `CN`을 무시하므로 SAN 없는 인증서는 거부된다고 설명합니다. 자체 검증기를 내장한 웹 브라우저에서는 맞는 말이지만, AlmaLinux 10의 명령줄 도구에서는 아직 이를 허용하므로 **해당하지 않습니다**. 따라서 SAN 누락을 탐지하는 데 `openssl verify`나 `curl`에만 의존하지 말고 반드시 `-ext subjectAltName`으로 직접 확인하세요. 그리고 브라우저에서 서비스를 호출하는 순간 장애가 나지 않도록 항상 SAN을 설정하세요.

실제 거부는 요청한 호스트 이름이 **어디에도 포함되어 있지 않을 때** 발생합니다.

```bash
openssl verify -CAfile ca-atelier.crt -verify_hostname autre.interne.test api.crt
```

```text
C=FR, O=Atelier Interne, CN=api.interne.test
error 62 at 0 depth lookup: hostname mismatch
error api.crt: verification failed
```

클라이언트 쪽에서도 `api.crt`를 제공하면서 다른 이름으로 호출하면 다음과 같이 거부됩니다.

```bash
openssl s_server -accept 8443 -cert api.crt -key api.key -www -quiet &
curl -sS -o /dev/null --cacert ca-atelier.crt \
  --resolve autre.interne.test:8443:127.0.0.1 https://autre.interne.test:8443/
```

```text
curl: (60) SSL: no alternative certificate subject name matches target hostname 'autre.interne.test'
```

무엇보다 `openssl verify`는 별도로 요청하지 않으면 **호스트 이름을 검사하지 않는다**는 점을 꼭 기억하세요. `-verify_hostname` 없이는 인증서 체인만 검증하고 끝납니다. 따라서 `OK`가 떴다고 해서 "이 인증서가 해당 도메인에 적합하다"는 뜻은 아닙니다.

**두 번째 사례: 권한이 없는 가짜 인증 기관**. `CA:FALSE`로 표시된 인증서를 만들어 서명에 사용해 보겠습니다.

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out fausse-ca.key
openssl req -x509 -key fausse-ca.key -out fausse-ca.crt -days 365 \
  -subj "/C=FR/O=Atelier Interne/CN=Fausse Autorite" \
  -addext "basicConstraints=critical,CA:FALSE"

openssl x509 -req -in api.csr -CA fausse-ca.crt -CAkey fausse-ca.key \
  -CAcreateserial -out api-fausse.crt -days 365 -copy_extensions copy
```

```text
Certificate request self-signature ok
subject=C=FR, O=Atelier Interne, CN=api.interne.test
```

서명 자체는 **성공합니다**. `openssl x509 -req`는 발급자에게 서명 권한이 있는지 묻지 않고 그대로 서명해 버립니다. 거부는 클라이언트 측에서 검증할 때 비로소 발생합니다.

```bash
openssl verify -CAfile fausse-ca.crt api-fausse.crt
```

```text
C=FR, O=Atelier Interne, CN=Fausse Autorite
error 79 at 1 depth lookup: invalid CA certificate
error api-fausse.crt: verification failed
```

이 메시지에서 두 가지 단서를 읽어야 합니다. `at 1 depth`는 체인의 **두 번째** 단계(깊이 `0`인 리프 인증서가 아니라 발급자)를 가리키며, 출력된 주체도 가짜 인증 기관의 이름입니다. 즉 서비스 인증서가 아니라 발급자 인증서에 문제가 있다는 뜻입니다. 이처럼 잘못 구성된 인증 기관이 발급한 인증서는 생성 과정에 오류가 전혀 없었더라도 **사용할 수 없습니다**.

### 클라이언트가 내부 인증 기관을 신뢰하도록 설정하기

클라이언트가 경고 없이 내부 CA의 인증서를 수락하게 하려면 개인 키가 아니라 **`ca-atelier.crt`** 파일만 시스템 신뢰 저장소에 설치합니다.

```bash
# RHEL, AlmaLinux
sudo cp ca-atelier.crt /etc/pki/ca-trust/source/anchors/atelier-interne.crt
sudo update-ca-trust
trust list | grep "Autorite Atelier"

# Debian, Ubuntu (.crt 확장자가 필수이며, 없으면 파일이 무시됨)
sudo cp ca-atelier.crt /usr/local/share/ca-certificates/atelier-interne.crt
sudo update-ca-certificates
```

이 두 명령어는 관리 도구를 포함해 머신 전체가 공유하는 신뢰 저장소를 변경합니다. 여러 사람이 함께 쓰는 작업 머신이라면 테스트할 때 부작용도 없고 관리자 권한도 필요 없는 `--cacert`(`curl`용)와 `-CAfile`(`openssl`용) 옵션을 사용하는 편이 안전합니다.

### 문제 해결 (트러블슈팅)

| 증상 | 추정 원인 |
|---|---|
| `error 18 ... self-signed certificate` | 배후에 신뢰할 CA가 없는 자체 서명 인증서 |
| `error 20 ... unable to get local issuer certificate` | 발급자를 찾을 수 없음: 인증서 체인이 불완전하거나 `-CAfile` 지정 누락 |
| `error 10 ... certificate has expired` | `notAfter` 만료 시점 경과 또는 클라이언트 시계가 너무 빠름 |
| `error 9 ... certificate is not yet valid` | `notBefore`가 미래 시점이거나 클라이언트 시계가 너무 느림 |
| `error 62 ... hostname mismatch` | 요청한 호스트 이름이 SAN에도 `CN`에도 없음 |
| `error 79 ... invalid CA certificate` | 발급자 인증서에 `CA:TRUE`가 설정되어 있지 않음 |
| `curl: (60) SSL: no alternative certificate subject name matches...` | 클라이언트 관점에서 발생한 오류 62와 동일한 원인 |
| `-ext subjectAltName` 실행 시 `No extensions in certificate` 출력 | 요청한 확장이 누락됨(주로 서명 시 `-copy_extensions copy` 누락) |
| 요청한 확장 필드가 출력에 나타나지 않음 | `-ext`를 여러 번 쓰면 마지막 항목만 유지됨. `-ext a,b` 형식으로 작성 필요 |
| 서비스가 개인 키와 인증서가 맞지 않는다고 보고함 | `openssl x509 -pubkey`와 `openssl pkey -pubout` 결과를 `sha256` 해시로 비교 필요 |
| `openssl verify`는 `OK`인데 브라우저가 거부함 | SAN 누락: `openssl`은 `CN`으로 대체 검사하지만 브라우저는 거부함 |
| 자체 서명 인증서가 CA처럼 동작함 | `openssl req -x509`는 기본적으로 `CA:TRUE`를 설정함. `CA:FALSE` 명시 필요 |

### 시연 환경 원복

모든 파일이 하나의 디렉터리 안에 있으므로 다른 곳을 건드릴 필요 없이 정리할 수 있습니다.

```bash
pkill -x openssl            # openssl s_server가 아직 실행 중인 경우
rm -rf ~/pki-atelier
```

시스템 신뢰 저장소에 내부 CA를 등록했다면 머신이 방치된 키를 계속 신뢰하지 않도록 함께 제거하세요.

```bash
sudo rm -f /etc/pki/ca-trust/source/anchors/atelier-interne.crt && sudo update-ca-trust
```
