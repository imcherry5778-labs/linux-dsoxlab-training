"""Tests pytest+testinfra — l3-process-signals-priority.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : la priorité RÉELLE du processus du service (ps -o ni), pas
juste la config — le service tourne bien à nice 10.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"
SERVICE = "labworker"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.mark.garde_fou
def test_service_running(host):
    """Le service labworker doit tourner."""
    assert host.service(SERVICE).is_running, message(
        en="labworker must be active (after a restart with the new priority).",
        fr="labworker doit être actif (après restart avec la nouvelle priorité).",
        ko="labworker 서비스가 active 상태여야 합니다(새 우선순위를 적용해 재시작한 뒤).",
    )


def test_process_nice_is_10(host):
    """Le processus du service doit tourner à nice 10 (priorité abaissée)."""
    pid = host.check_output("systemctl show -p MainPID --value %s", SERVICE).strip()
    assert pid.isdigit() and pid != "0", message(
        en=f"MainPID of labworker cannot be found (seen: {pid!r}). Is the service running?",
        fr=f"MainPID de labworker introuvable (vu : {pid!r}) — le service tourne-t-il ?",
        ko=f"labworker의 MainPID를 찾을 수 없습니다(현재: {pid!r}). 서비스가 실행 중인지 확인하세요.",
    )
    ni = host.check_output("ps -o ni= -p %s", pid).strip()
    assert ni == "10", message(
        en=f"The labworker process must run at nice 10 (seen: {ni!r}). "
        "Add Nice=10 to the unit, then daemon-reload and restart.",
        fr=f"Le processus de labworker doit tourner à nice 10 (vu : {ni!r}). "
        "Ajoute Nice=10 à l'unit puis daemon-reload + restart.",
        ko=f"labworker 프로세스가 nice 10으로 실행되어야 합니다(현재: {ni!r}). "
        "유닛에 Nice=10을 추가한 뒤 daemon-reload와 서비스 재시작을 수행하세요.",
    )


def test_nice_in_unit_config(host):
    """La priorité doit être déclarée dans l'unit (persistance reboot)."""
    out = host.check_output(
        "grep -rhs -i 'Nice=' /etc/systemd/system/labworker.service "
        "/etc/systemd/system/labworker.service.d/ 2>/dev/null || true"
    )
    assert "10" in out.replace(" ", ""), message(
        en="Nice=10 must appear in the unit or in a drop-in "
        "(otherwise the priority would be lost on restart). Seen:\n"
        f"{out}",
        fr="Nice=10 doit figurer dans l'unit ou un drop-in "
        "(sinon la priorité serait perdue au redémarrage). Vu :\n"
        f"{out}",
        ko="유닛 파일 또는 드롭인(drop-in)에 Nice=10이 설정되어 있어야 합니다"
        "(그렇지 않으면 재시작 시 우선순위가 초기화됩니다). 확인된 내용:\n"
        f"{out}",
    )
