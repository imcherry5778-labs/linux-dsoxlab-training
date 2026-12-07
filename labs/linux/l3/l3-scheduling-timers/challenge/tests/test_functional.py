"""Tests pytest+testinfra — l3-scheduling-timers.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : les unités sur disque (avec OnCalendar), et le timer activé
(persistance reboot) ET actif.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_units_on_disk(host):
    """Le service et le timer doivent exister sous /etc/systemd/system."""
    for unit in ("labbackup.service", "labbackup.timer"):
        f = host.file(f"/etc/systemd/system/{unit}")
        assert f.exists, message(
            en=f"/etc/systemd/system/{unit} must exist.",
            fr=f"/etc/systemd/system/{unit} doit exister.",
            ko=f"/etc/systemd/system/{unit} 파일이 존재해야 합니다.",
        )


def test_timer_has_oncalendar(host):
    """Le timer doit déclarer un planning OnCalendar."""
    timer = host.file("/etc/systemd/system/labbackup.timer").content_string
    assert "OnCalendar" in timer, message(
        en="labbackup.timer must have an OnCalendar= in its [Timer] section.",
        fr="labbackup.timer doit avoir un OnCalendar= dans sa section [Timer].",
        ko="labbackup.timer의 [Timer] 섹션에 OnCalendar= 설정이 있어야 합니다.",
    )


def test_timer_enabled_and_active(host):
    """labbackup.timer doit être enabled (persistance) ET actif."""
    timer = host.service("labbackup.timer")
    assert timer.is_enabled, message(
        en="labbackup.timer must be enabled (otherwise lost at reboot): "
        "systemctl enable labbackup.timer",
        fr="labbackup.timer doit être enabled (sinon perdu au reboot) : "
        "systemctl enable labbackup.timer",
        ko="labbackup.timer가 활성화(enabled) 상태여야 합니다(재부팅 후 유지): "
        "systemctl enable labbackup.timer",
    )
    assert timer.is_running, message(
        en="labbackup.timer must be active: systemctl start labbackup.timer",
        fr="labbackup.timer doit être actif : systemctl start labbackup.timer",
        ko="labbackup.timer가 실행 중(active) 상태여야 합니다: "
        "systemctl start labbackup.timer",
    )
