"""Tests fonctionnels — drill-packages.

5 tests = 5 tâches. Drill BI-DISTRIB À OUTIL VARIABLE : l'objectif est commun
aux deux certifications, seul l'outil diffère. Les assertions se conditionnent
donc sur la distribution réelle de l'hôte, jamais sur l'outil employé par le
candidat — qu'il ait tapé `dnf`, `yum`, `apt` ou `apt-get` n'entre pas en ligne
de compte : seul l'état du système est jugé.

Hôte non codé en dur (`lab_target_host()`, dsoxlab >= 0.1.7).
"""
from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _is_debian(host) -> bool:
    """La famille de la distribution, pour choisir la bonne vérification."""
    return host.system_info.distribution.lower() in ("ubuntu", "debian")


@pytest.mark.points(20)
def test_task1_package_installed(host):
    """tree doit être installé — quel que soit l'outil employé."""
    assert host.package("tree").is_installed, message(
        en="The tree package is not installed.",
        fr="Le paquet tree n'est pas installé.",
        ko="tree 패키지가 설치되어 있지 않습니다.",
    )


@pytest.mark.points(20)
def test_task2_package_frozen(host):
    """tree doit être gelé : aucune mise à jour ne doit pouvoir le bouger."""
    if _is_debian(host):
        gel = host.check_output("apt-mark showhold")
        assert "tree" in gel.split(), message(
            en="tree is not held: apt-mark showhold does not list it. "
            f"Seen: {gel!r}",
            fr="tree n'est pas gelé : apt-mark showhold ne le liste pas. "
            f"Vu : {gel!r}",
            ko="tree 패키지가 고정(hold)되어 있지 않습니다. apt-mark showhold 목록에 "
            f"나타나지 않습니다. 확인된 값: {gel!r}",
        )
    else:
        gel = host.check_output("dnf versionlock list 2>/dev/null || true")
        assert "tree" in gel, message(
            en="tree is not locked: dnf versionlock list does not list it. "
            f"Seen: {gel!r}",
            fr="tree n'est pas gelé : dnf versionlock list ne le liste pas. "
            f"Vu : {gel!r}",
            ko="tree 패키지가 잠금(versionlock)되어 있지 않습니다. "
            f"dnf versionlock list 목록에 나타나지 않습니다. 확인된 값: {gel!r}",
        )


@pytest.mark.points(20)
def test_task3_which_package_owns_ssh(host):
    """/root/owner.txt doit nommer le paquet qui fournit /usr/bin/ssh."""
    f = host.file("/root/owner.txt")
    assert f.exists, message(
        en="/root/owner.txt is missing.",
        fr="/root/owner.txt est absent.",
        ko="/root/owner.txt 파일이 없습니다.",
    )
    contenu = f.content_string.strip()
    # openssh-clients (RHEL) et openssh-client (Debian) : la sous-chaîne
    # commune suffit et évite de brancher pour rien.
    assert "openssh-client" in contenu, message(
        en="The file must name the package providing /usr/bin/ssh "
        "(openssh-clients on RHEL, openssh-client on Debian). "
        f"Seen: {contenu!r}",
        fr="Le fichier doit nommer le paquet qui fournit /usr/bin/ssh "
        "(openssh-clients sur RHEL, openssh-client sur Debian). "
        f"Vu : {contenu!r}",
        ko="/usr/bin/ssh를 제공하는 패키지 이름이 기록되어 있어야 합니다 "
        "(RHEL은 openssh-clients, Debian은 openssh-client). "
        f"확인된 값: {contenu!r}",
    )


@pytest.mark.points(20)
def test_task4_files_of_package(host):
    """/root/tree-files.txt doit lister les fichiers installés par tree."""
    f = host.file("/root/tree-files.txt")
    assert f.exists, message(
        en="/root/tree-files.txt is missing.",
        fr="/root/tree-files.txt est absent.",
        ko="/root/tree-files.txt 파일이 없습니다.",
    )
    contenu = f.content_string
    assert "/usr/bin/tree" in contenu, message(
        en="The list must contain the files actually installed by tree, "
        f"including /usr/bin/tree. Seen:\n{contenu[:300]}",
        fr="La liste doit contenir les fichiers réellement installés par tree, "
        f"dont /usr/bin/tree. Vu :\n{contenu[:300]}",
        ko="목록에 /usr/bin/tree를 포함해 tree 패키지가 실제로 설치한 파일들이 "
        f"들어 있어야 합니다. 확인된 내용:\n{contenu[:300]}",
    )


@pytest.mark.points(20)
def test_task5_package_removed(host):
    """nano doit avoir été supprimé."""
    assert not host.package("nano").is_installed, message(
        en="The nano package is still installed.",
        fr="Le paquet nano est toujours installé.",
        ko="nano 패키지가 아직 설치되어 있습니다.",
    )
