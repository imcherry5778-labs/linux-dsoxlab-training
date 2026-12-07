# LUKS로 저장 데이터 보호하기

## 상황

**alma-rhcsa-1.lab** 서버의 이동식 디스크에 민감한 내보내기 데이터를 저장할 예정입니다. 디스크가 외부로 반출되더라도 내용을 읽을 수 없어야 합니다. **LUKS2**로 디스크를 암호화하고, 키 파일을 이용해 부팅 시 자동으로 잠금이 해제되도록 구성해야 합니다.

작업 대상인 추가 디스크 이름은 `/root/luks-disk.env`에 기록되어 있으며, 잠금 해제에 사용할 키 파일도 이미 서버에 준비되어 있습니다.

연계 가이드(영문)에서 절차를 확인할 수 있습니다:
https://www.stephane-robert.info/en/docs/linux/storage/luks-encryption/

## L2: LUKS로 디스크 암호화

### 미션

**alma-rhcsa-1.lab** 서버에 추가 디스크(이름은 `/root/luks-disk.env` 참조)와 키 파일 `/root/luks.key`가 준비되어 있습니다. 디스크를 도난당해도 데이터를 읽을 수 없도록 암호화하세요.

1. 키 파일을 사용하여 디스크를 **LUKS2**로 포맷하세요.
2. 볼륨을 `/dev/mapper/coffre` 이름으로 **열어 두세요**.
3. 그 위에 **xfs** 파일 시스템을 생성하고 `/mnt/coffre`에 마운트하세요.
4. 부팅 시 자동으로 잠금이 해제되도록 **`/etc/crypttab` 파일에** 등록하세요.

### 제약 조건

- 디스크는 **LUKS 버전 2**로 암호화되어 있어야 합니다.
- `/dev/mapper/coffre` 매핑이 열려 있고 `/mnt/coffre`에 마운트되어 있어야 합니다.
- `/etc/crypttab`에 `coffre` 항목이 등록되어 있어야 합니다.

### 유용한 접근법

구체적인 절차는 강의 문서의 `## 핵심 복습` 섹션에 연결된 연계 가이드에서 도출할 수 있습니다. 진행이 막히면 안내된 점수를 사용해 `dsoxlab hint`로 단계별 힌트를 확인하세요.

### 검증

```bash
dsoxlab check l2-luks-encryption
```
