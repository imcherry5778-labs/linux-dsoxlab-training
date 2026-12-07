"""Tests pytest+testinfra — challenge service-crash-loop.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` officiel du formateur (côté `solution/...`) via
ansible-runner avant les tests — utile pour la CI / validation de
la solution. Quand l'apprenant invoque `dsoxlab check`, la fixture
est désactivée (LAB_NO_REPLAY=1) pour tester son travail manuel
sur la VM.
"""

from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

# Lab MULTI-DISTRIB : le diagnostic d'un service en crash-loop est identique
# sur RHEL et Debian (unité systemd + journal), d'où les deux targets du
# lab.yaml. On demande donc l'hôte de la target CHOISIE (dsoxlab check
# --target ubuntu) au lieu d'en coder un en dur — sinon la target Ubuntu
# serait déclarée mais jamais testée.
TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")
SERVICE_NAME = "demo-crashloop"
CONFIG_FILE = "/etc/demo-crashloop/config.yml"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_config_file_exists(host):
    f = host.file(CONFIG_FILE)
    assert f.exists, message(
        en=f"{CONFIG_FILE} must exist. Did your solution create "
        "/etc/demo-crashloop/config.yml?",
        fr=f"{CONFIG_FILE} doit exister — votre solution a-t-elle créé "
        "/etc/demo-crashloop/config.yml ?",
        ko=f"{CONFIG_FILE} 파일이 존재해야 합니다. "
        "/etc/demo-crashloop/config.yml 파일을 생성했는지 확인하세요.",
    )
    assert f.is_file, message(
        en=f"{CONFIG_FILE} exists but is not a regular file.",
        fr=f"{CONFIG_FILE} existe mais n'est pas un fichier ordinaire.",
        ko=f"{CONFIG_FILE} 경로가 존재하지만 일반 파일이 아닙니다.",
    )


def test_config_file_permissions(host):
    f = host.file(CONFIG_FILE)
    assert f.user == "root", message(
        en=f"{CONFIG_FILE} must belong to root (seen: {f.user}). "
        "On the VM, run: sudo chown root:root /etc/demo-crashloop/config.yml",
        fr=f"{CONFIG_FILE} doit appartenir à root (vu : {f.user}). "
        "Sur la VM, exécute : sudo chown root:root /etc/demo-crashloop/config.yml",
        ko=f"{CONFIG_FILE} 파일의 소유자는 root여야 합니다(현재: {f.user}). "
        "VM에서 다음 명령을 실행하세요: "
        "sudo chown root:root /etc/demo-crashloop/config.yml",
    )
    assert f.group == "root", message(
        en=f"{CONFIG_FILE} must belong to the root group (seen: {f.group}).",
        fr=f"{CONFIG_FILE} doit appartenir au groupe root (vu : {f.group}).",
        ko=f"{CONFIG_FILE} 파일의 소유 그룹은 root여야 합니다(현재: {f.group}).",
    )
    assert f.mode == 0o644, message(
        en=f"{CONFIG_FILE} must have mode 0o644 (seen: {oct(f.mode)}). "
        "On the VM, run: sudo chmod 0644 /etc/demo-crashloop/config.yml",
        fr=f"{CONFIG_FILE} doit avoir le mode 0o644 (vu : {oct(f.mode)}). "
        "Sur la VM, exécute : sudo chmod 0644 /etc/demo-crashloop/config.yml",
        ko=f"{CONFIG_FILE} 파일의 권한 모드는 0o644여야 합니다(현재: {oct(f.mode)}). "
        "VM에서 다음 명령을 실행하세요: "
        "sudo chmod 0644 /etc/demo-crashloop/config.yml",
    )


def test_config_file_has_port(host):
    content = host.file(CONFIG_FILE).content_string
    assert "port:" in content, message(
        en=f"{CONFIG_FILE} must contain a `port: <number>` line. "
        f"Seen: {content[:100]!r}",
        fr=f"{CONFIG_FILE} doit contenir une ligne `port: <numero>`. "
        f"Vu : {content[:100]!r}",
        ko=f"{CONFIG_FILE} 파일에 `port: <number>` 형식의 줄이 포함되어야 합니다. "
        f"현재 내용: {content[:100]!r}",
    )


def test_service_is_active(host):
    svc = host.service(SERVICE_NAME)
    assert svc.is_running, message(
        en=f"{SERVICE_NAME} must be active. Check `systemctl status "
        f"{SERVICE_NAME}` on the VM.",
        fr=f"{SERVICE_NAME} doit être actif. Vérifiez `systemctl status "
        f"{SERVICE_NAME}` sur la VM.",
        ko=f"{SERVICE_NAME} 서비스가 active 상태여야 합니다. "
        f"VM에서 `systemctl status {SERVICE_NAME}` 명령으로 확인하세요.",
    )


@pytest.mark.garde_fou
def test_service_is_enabled(host):
    """Critère persistence_after_reboot RHCSA — `enabled` au boot."""
    svc = host.service(SERVICE_NAME)
    assert svc.is_enabled, message(
        en=f"{SERVICE_NAME} must be enabled (persistence across reboots). "
        f"On the VM, run: sudo systemctl enable {SERVICE_NAME} "
        f"(or `systemctl enable --now`, which combines enable and start).",
        fr=f"{SERVICE_NAME} doit être enabled (persistance reboot). "
        f"Sur la VM, exécute : sudo systemctl enable {SERVICE_NAME} "
        f"(ou bien `systemctl enable --now` qui combine enable + start).",
        ko=f"{SERVICE_NAME} 서비스가 enabled 상태여야 합니다(재부팅 후 유지). "
        f"VM에서 `sudo systemctl enable {SERVICE_NAME}` 명령을 실행하세요"
        "(enable과 start를 함께 수행하는 `systemctl enable --now`도 "
        "사용할 수 있습니다).",
    )


def test_service_not_crash_looping(host):
    """Le service doit tourner de façon STABLE, pas en boucle de redémarrage.

    On lit l'état réel : un service réparé est en SubState 'running' ; un
    service qui crash-loop est en 'auto-restart' ou 'failed'. (On ne grep pas
    le journal, qui garde l'historique des crashs d'avant le correctif.)
    """
    substate = host.check_output(
        "systemctl show -p SubState --value %s", SERVICE_NAME
    ).strip()
    assert substate == "running", message(
        en=f"{SERVICE_NAME} must be stable (SubState 'running'), seen: "
        f"{substate!r}. A service in a crash loop shows 'auto-restart' or "
        "'failed': fix its cause (the missing configuration) and restart it.",
        fr=f"{SERVICE_NAME} doit être stable (SubState 'running'), vu : "
        f"{substate!r}. Un service en crash-loop affiche 'auto-restart' ou "
        "'failed' — corrige sa cause (la config manquante) et redémarre-le.",
        ko=f"{SERVICE_NAME} 서비스가 안정 상태(SubState 'running')여야 합니다"
        f"(현재: {substate!r}). 크래시 루프 상태의 서비스는 'auto-restart' 또는 "
        "'failed'로 표시됩니다. 원인(누락된 설정)을 해결한 뒤 서비스를 재시작하세요.",
    )
