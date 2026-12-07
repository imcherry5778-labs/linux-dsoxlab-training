"""Tests pytest+testinfra — lfcs-package-apt.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT (Debian) : le paquet installé, figé (hold), et l'appartenance
d'un fichier à son paquet.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "ubuntu-lfcs-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_tree_installed(host):
    """Le paquet tree doit être installé."""
    assert host.package("tree").is_installed, message(
        en="tree 패키지가 설치되어 있어야 합니다: sudo apt-get install -y tree",
        fr="tree doit être installé : sudo apt-get install -y tree",
        ko="tree 패키지가 설치되어 있어야 합니다: sudo apt-get install -y tree",
    )


def test_tree_on_hold(host):
    """tree doit être figé (hold)."""
    holds = host.check_output("apt-mark showhold").split()
    assert "tree" in holds, message(
        en="tree 패키지가 보류(hold) 상태여야 합니다: sudo apt-mark hold tree (apt-mark showhold로 확인)",
        fr="tree doit être figé : sudo apt-mark hold tree (vérifie apt-mark showhold)",
        ko="tree 패키지가 보류(hold) 상태여야 합니다: sudo apt-mark hold tree (apt-mark showhold로 확인)",
    )


def test_dpkg_owns_file(host):
    """dpkg doit rattacher /usr/bin/tree au paquet tree."""
    out = host.check_output("dpkg -S /usr/bin/tree")
    assert "tree" in out, message(
        en="dpkg -S /usr/bin/tree 실행 결과로 tree 패키지가 반환되어야 합니다.",
        fr="dpkg -S /usr/bin/tree doit renvoyer le paquet tree.",
        ko="dpkg -S /usr/bin/tree 실행 결과로 tree 패키지가 반환되어야 합니다.",
    )
