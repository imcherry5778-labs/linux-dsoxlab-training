# 이미지 가져오기, 태그 지정, 아카이브 배포

## 상황

컨테이너는 이미지에서 출발합니다. 실무에서 이미지를 다루는 일상적인 작업은 레지스트리에서
이미지를 내려받고(pull), 의미 있는 태그를 지정한 뒤, 이동하거나 보관할 수 있는 파일로
저장하고 그 아카이브 내부에 무엇이 들어 있는지 검사해 확인하는 것입니다.

핵심은 이미지가 먼저 레지스트리에 존재하고, 이어서 로컬에 하나 이상의 이름으로 저장되며,
필요에 따라 휴대 가능한 아카이브 형태로도 변환된다는 점입니다. 이러한 형태 사이를 자유롭게
오가고, 컨테이너를 실행하지 않고도 이미지의 내용을 읽어 내는 능력이 이미지 관리의 핵심입니다.

자세한 절차는 연계 가이드(프랑스어)에서 확인할 수 있습니다:
https://www.stephane-robert.info/docs/conteneurs/images-conteneurs/

## 과제 내용

### 미션

컨테이너 이미지를 내려받고(pull), 태그를 지정한 뒤(tag), 아카이브로 저장(save)하고 검사(inspect)하세요.

### 목표 (기대 상태)

1. `localhost/rapport:v1` 이미지가 존재해야 합니다(레지스트리에서 pull 후 태그 지정).
2. `/root/rapport.tar` 파일이 저장된 이미지 아카이브(`podman save`)여야 합니다.
3. `skopeo inspect docker-archive:/root/rapport.tar` 명령이 성공해야 합니다.

### 제약 조건

- 베이스 이미지: `registry.access.redhat.com/ubi9/ubi-micro`
- 검증 과정에서는 Podman 이미지 저장소와 아카이브를 skopeo로 직접 확인합니다.

### 검증

```bash
dsoxlab check l4-podman-images
```
