"""Tests pytest+testinfra — lfcs-netplan-static.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : la config netplan sur disque (persistance), l'adresse active
sur lab0 et la route statique — sans toucher l'interface de gestion.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "ubuntu-lfcs-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_netplan_config_declares_static(host):
    """Le fichier netplan doit déclarer l'IP statique (persistance)."""
    cfg = host.file("/etc/netplan/99-lab.yaml")
    assert cfg.exists, message(
        en="/etc/netplan/99-lab.yaml must exist.",
        fr="/etc/netplan/99-lab.yaml doit exister.",
        ko="/etc/netplan/99-lab.yaml 파일이 존재해야 합니다.",
    )
    assert "192.0.2.50/24" in cfg.content_string, message(
        en="The netplan file must declare the address 192.0.2.50/24.",
        fr="Le fichier netplan doit déclarer l'adresse 192.0.2.50/24.",
        ko="netplan 파일에 192.0.2.50/24 주소가 선언되어 있어야 합니다.",
    )


def test_static_ip_live(host):
    """lab0 doit porter l'adresse statique en live."""
    out = host.check_output("ip -4 addr show lab0")
    assert "192.0.2.50" in out, message(
        en="lab0 must carry 192.0.2.50 live (netplan apply).",
        fr="lab0 doit porter 192.0.2.50 en live (netplan apply).",
        ko="lab0 인터페이스에 192.0.2.50 주소가 실제로 적용되어 있어야 합니다(netplan apply).",
    )


def test_static_route_present(host):
    """La route statique doit être active."""
    routes = host.check_output("ip route show")
    assert "198.51.100.0/24" in routes, message(
        en="The route to 198.51.100.0/24 must be present (routes: in netplan).",
        fr="La route vers 198.51.100.0/24 doit être présente (routes: dans netplan).",
        ko="198.51.100.0/24 대역으로 가는 경로가 존재해야 합니다(netplan의 routes: 항목).",
    )
