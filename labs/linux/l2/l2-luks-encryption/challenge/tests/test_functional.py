"""Tests pytest+testinfra — l2-luks-encryption."""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _disk(host) -> str:
    out = host.run("grep '^DISK=' /root/luks-disk.env | cut -d= -f2")
    return out.stdout.strip()


def test_disk_is_luks2(host):
    """Le disque doit être formaté en LUKS version 2."""
    disk = _disk(host)
    assert disk, message(
        en="/root/luks-disk.env cannot be found (lab not prepared?).",
        fr="/root/luks-disk.env introuvable (lab non préparé ?).",
        ko="/root/luks-disk.env 파일을 찾을 수 없습니다 (실습 환경이 준비되었는지 확인하세요).",
    )
    out = host.run(f"cryptsetup luksDump {disk} 2>/dev/null")
    assert out.rc == 0, message(
        en=f"{disk} is not a LUKS volume (cryptsetup luksFormat missing?).",
        fr=f"{disk} n'est pas un volume LUKS (cryptsetup luksFormat manquant ?).",
        ko=f"{disk} 장치는 LUKS 볼륨이 아닙니다 (cryptsetup luksFormat을 실행했는지 확인하세요).",
    )
    assert "Version:" in out.stdout, message(
        en=f"{disk} presents no readable LUKS header.",
        fr=f"{disk} ne présente pas d'en-tête LUKS lisible.",
        ko=f"{disk} 장치에서 읽을 수 있는 LUKS 헤더를 찾을 수 없습니다.",
    )
    # On lit la VALEUR du champ, pas une fenêtre de caractères : cryptsetup
    # aligne la colonne avec des espaces puis une tabulation, si bien que le
    # chiffre tombait en 9e position et échappait à une tranche [:8]. Le
    # volume était bien en LUKS2, seul le test se trompait.
    version = out.stdout.split("Version:", 1)[1].splitlines()[0].strip()
    assert version == "2", message(
        en=f"The volume must be LUKS2 (--type luks2), version read: {version!r}.",
        fr=f"Le volume doit être en LUKS2 (--type luks2), version lue : {version!r}.",
        ko=f"볼륨은 LUKS2(--type luks2)여야 합니다 (확인된 버전: {version!r}).",
    )


def test_mapping_open(host):
    """Le volume doit être ouvert sous /dev/mapper/coffre."""
    assert host.file("/dev/mapper/coffre").exists, message(
        en="Open the volume: cryptsetup open <disk> coffre.",
        fr="Ouvrez le volume : cryptsetup open <disque> coffre.",
        ko="볼륨을 여세요: cryptsetup open <disk> coffre.",
    )


def test_mounted(host):
    """Le volume déchiffré doit être monté sur /mnt/coffre."""
    out = host.run("findmnt -n /mnt/coffre")
    assert "/dev/mapper/coffre" in out.stdout, message(
        en="Mount /dev/mapper/coffre on /mnt/coffre (mkfs.xfs then mount).",
        fr="Montez /dev/mapper/coffre sur /mnt/coffre (mkfs.xfs puis mount).",
        ko="/dev/mapper/coffre 매핑을 /mnt/coffre에 마운트하세요 (mkfs.xfs 실행 후 mount).",
    )


def test_crypttab_declared(host):
    """L'entrée doit figurer dans /etc/crypttab (persistance)."""
    ct = host.file("/etc/crypttab")
    assert ct.exists, message(
        en="/etc/crypttab does not exist: the volume would not be reopened at "
        "boot.",
        fr="/etc/crypttab n'existe pas : le volume ne serait pas rouvert au "
        "démarrage.",
        ko="/etc/crypttab 파일이 존재하지 않습니다. 이 상태에서는 부팅 시 볼륨이 자동으로 다시 열리지 않습니다.",
    )
    # On lit le NOM DE MAPPING, premier champ d'une ligne active, plutôt que
    # de chercher « coffre » dans tout le fichier : un commentaire laissé par
    # une session précédente suffirait sinon à valider une persistance absente.
    noms = {
        ligne.split()[0]
        for ligne in ct.content_string.splitlines()
        if ligne.strip() and not ligne.strip().startswith("#")
    }
    assert "coffre" in noms, message(
        en="Declare the volume in /etc/crypttab "
        "(coffre UUID=… /root/luks.key luks). Declared mappings: "
        f"{sorted(noms) or 'none'}.",
        fr="Déclarez le volume dans /etc/crypttab "
        "(coffre UUID=... /root/luks.key luks). Mappings déclarés : "
        f"{sorted(noms) or 'aucun'}.",
        ko="/etc/crypttab에 볼륨을 등록하세요 "
        "(coffre UUID=… /root/luks.key luks). 등록된 매핑: "
        f"{sorted(noms) or 'none'}.",
    )
