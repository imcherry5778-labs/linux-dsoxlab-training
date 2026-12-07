"""Tests pytest+testinfra — l2-nfs-mount-persist (lab multi-hôte).

Les tests tournent côté CLIENT (alma-rhcsa-1). La fixture autouse
`_apply_lab_state` (conftest.py racine) joue le `solution.yaml` chiffré du
formateur avant les tests (mode CI). En `dsoxlab check`, elle est désactivée
(LAB_NO_REPLAY=1).

On prouve l'ÉTAT : l'export du serveur est monté sur /mnt/nfs, le fichier servi
est lisible (donc le montage fonctionne vraiment), et l'entrée fstab est
persistante avec _netdev.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

CLIENT_HOST = "alma-rhcsa-1.lab"
MOUNT = "/mnt/nfs"


@pytest.fixture(scope="module")
def host():
    return lab_host(CLIENT_HOST)


def _fstab_line(host) -> str | None:
    fstab = host.file("/etc/fstab").content_string
    for line in fstab.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        fields = stripped.split()
        if len(fields) >= 2 and fields[1] == MOUNT:
            return stripped
    return None


def test_mounted(host):
    """/mnt/nfs doit être monté (l'export NFS du serveur)."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} is not mounted. After the fstab entry: sudo mount -a",
        fr=f"{MOUNT} n'est pas monté. Après l'entrée fstab : sudo mount -a",
        ko=f"{MOUNT} 경로가 마운트되어 있지 않습니다. fstab 항목 작성 후 다음 명령을 실행하세요: sudo mount -a",
    )


def test_type_is_nfs(host):
    """Le montage doit être de type NFS."""
    fstype = host.check_output("findmnt -no FSTYPE %s", MOUNT)
    assert fstype.startswith("nfs"), message(
        en=f"{MOUNT} must be an NFS mount (seen: {fstype!r}).",
        fr=f"{MOUNT} doit être un montage NFS (vu : {fstype!r}).",
        ko=f"{MOUNT} 경로는 NFS 마운트여야 합니다 (확인된 값: {fstype!r}).",
    )


def test_served_file_readable(host):
    """Le fichier servi par le serveur doit être lisible via le montage."""
    f = host.file(f"{MOUNT}/hello.txt")
    assert f.exists, message(
        en=f"{MOUNT}/hello.txt cannot be found: the NFS mount does not serve the "
        "server's content (wrong export, or failed mount).",
        fr=f"{MOUNT}/hello.txt introuvable : le montage NFS ne sert pas le contenu "
        "du serveur (mauvais export, ou montage échoué).",
        ko=f"{MOUNT}/hello.txt 파일을 찾을 수 없습니다. NFS 마운트가 서버의 공유 내용을 제공하지 못하고 있습니다 "
        "(잘못된 내보내기 경로이거나 마운트 실패).",
    )


def test_fstab_persistent_netdev(host):
    """L'entrée fstab doit être persistante avec _netdev (montage réseau)."""
    line = _fstab_line(host)
    assert line is not None, message(
        en=f"No fstab entry for {MOUNT}. Add: "
        "<server>:/srv/export /mnt/nfs nfs _netdev,defaults 0 0",
        fr=f"Aucune entrée fstab pour {MOUNT}. Ajoute : "
        "<serveur>:/srv/export /mnt/nfs nfs _netdev,defaults 0 0",
        ko=f"{MOUNT} 경로에 대한 fstab 항목이 없습니다. 다음 항목을 추가하세요: "
        "<server>:/srv/export /mnt/nfs nfs _netdev,defaults 0 0",
    )
    fields = line.split()
    assert len(fields) >= 4 and fields[2].startswith("nfs"), message(
        en=f"The fstab entry for {MOUNT} must be of type nfs (seen: {line!r}).",
        fr=f"L'entrée fstab de {MOUNT} doit être de type nfs (vu : {line!r}).",
        ko=f"{MOUNT} 경로의 fstab 항목은 nfs 유형이어야 합니다 (확인된 내용: {line!r}).",
    )
    assert "_netdev" in fields[3].split(","), message(
        en="The _netdev option is required for a network mount (it waits for the network "
        f"at boot). Seen: {fields[3]!r}.",
        fr="L'option _netdev est requise pour un montage réseau (attend le réseau "
        f"au boot). Vu : {fields[3]!r}.",
        ko="네트워크 마운트에는 부팅 시 네트워크를 기다리는 _netdev 옵션이 필수입니다. "
        f"확인된 옵션: {fields[3]!r}",
    )
