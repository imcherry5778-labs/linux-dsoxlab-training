# AppArmor, 또 하나의 MAC

## 상황

Debian과 Ubuntu는 SELinux 대신 **AppArmor**를 사용합니다. 프로그램이 정당하게 필요한
범위 안에서만 동작하도록 격리한다는 목표는 같지만, 접근 모델이 다릅니다. SELinux가
모든 객체에 레이블을 붙이는 반면, AppArmor는 프로파일을 **경로**에 연결합니다.

프로파일이 로드되어 있더라도 실제로는 아무것도 보호하지 않을 수 있습니다. 위반 사항을
차단하지 않고 기록만 남기는 모드가 존재하기 때문입니다. 이 드릴은 바로 이러한 '보호되고
있다는 착각'을 바로잡는 훈련입니다.

**시간 제한**: 4개 과제, 15분, 힌트 없음. LFCS 전용이며, RHEL은 SELinux를 사용하므로
`drill-selinux`에서 따로 훈련합니다.

`dsoxlab challenge drill-apparmor` 명령으로 과제 내용을 확인하세요.

## 드릴 — AppArmor

**형식**: 4개 과제, 100점, 15분. **힌트 없음.**

현재 세 개의 프로파일이 잘못된 모드로 설정되어 있습니다.

```bash
dsoxlab check drill-apparmor
```

---

### 과제 1 — AppArmor 정상 동작 확인 (25 pts)

**`apparmor`** 서비스는 **활성화(enabled)** 상태여야 하며, 프로파일이 로드되어 있어야
합니다.

### 과제 2 — ping 감시 모드 전환 (25 pts)

**`ping`** 프로파일은 **`complain` 모드(경고 기록)** 상태여야 합니다. 위반 사항을
차단하지 않고 로그에만 기록합니다.

### 과제 3 — man 강제 모드 적용 (25 pts)

**`man`** 프로파일은 **`enforce` 모드(강제)** 상태여야 합니다.

### 과제 4 — tcpdump 강제 모드 적용 (25 pts)

**`tcpdump`** 프로파일은 **`enforce` 모드(강제)** 상태여야 합니다.

---

## 검증

```bash
dsoxlab check drill-apparmor
```
