"""Tests pytest+testinfra — l4-selinux-boolean-port.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT SELinux : booléen ON, port 8404 étiqueté http_port_t, et
SELinux toujours enforcing (pas de triche par setenforce 0).
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.mark.garde_fou
def test_selinux_enforcing(host):
    """SELinux doit rester enforcing (désactiver n'est pas la solution)."""
    mode = host.check_output("getenforce").strip()
    assert mode == "Enforcing", message(
        en=f"SELinux는 Enforcing 모드로 유지되어야 합니다(확인된 상태: {mode!r}).",
        fr=f"SELinux doit rester Enforcing (vu : {mode!r}).",
        ko=f"SELinux는 Enforcing 모드로 유지되어야 합니다(확인된 상태: {mode!r}).",
    )


def test_boolean_on(host):
    """Le booléen httpd_can_network_connect doit être on."""
    out = host.check_output("getsebool httpd_can_network_connect").strip()
    assert out.endswith("on"), message(
        en=f"httpd_can_network_connect 불리언이 on 상태여야 합니다(확인된 값: {out!r}). "
        "setsebool -P httpd_can_network_connect on 명령을 실행하세요.",
        fr=f"httpd_can_network_connect doit être on (vu : {out!r}). "
        "setsebool -P httpd_can_network_connect on",
        ko=f"httpd_can_network_connect 불리언이 on 상태여야 합니다(확인된 값: {out!r}). "
        "setsebool -P httpd_can_network_connect on 명령을 실행하세요.",
    )


def test_port_labeled(host):
    """Le port 8404/tcp doit être étiqueté http_port_t."""
    out = host.check_output("semanage port -l")
    http_lines = [
        line for line in out.splitlines()
        if line.startswith("http_port_t") and "tcp" in line
    ]
    assert http_lines and "8404" in " ".join(http_lines), message(
        en="8404/tcp 포트에 http_port_t 레이블이 지정되어 있어야 합니다"
        "(semanage port -a -t http_port_t -p tcp 8404).",
        fr="8404/tcp doit être étiqueté http_port_t "
        "(semanage port -a -t http_port_t -p tcp 8404).",
        ko="8404/tcp 포트에 http_port_t 레이블이 지정되어 있어야 합니다"
        "(semanage port -a -t http_port_t -p tcp 8404).",
    )
