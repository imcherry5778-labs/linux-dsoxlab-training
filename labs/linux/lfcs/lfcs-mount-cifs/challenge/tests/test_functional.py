"""Tests pytest+testinfra — lfcs-mount-cifs (lab multi-hôte).

Les tests tournent côté CLIENT (ubuntu-lfcs-1). La fixture autouse
`_apply_lab_state` (conftest.py racine) joue le `solution.yaml` chiffré du
formateur avant les tests (mode CI). En `dsoxlab check`, elle est désactivée
(LAB_NO_REPLAY=1).

On prouve l'ÉTAT : le partage du serveur est monté en CIFS, le fichier servi est
lisible (donc le montage s'authentifie vraiment), l'entrée fstab est persistante
avec _netdev, et le mot de passe n'est PAS dans /etc/fstab (lisible par tous)
mais dans un fichier credentials en 0600.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

CLIENT_HOST = "ubuntu-lfcs-1.lab"
MOUNT = "/mnt/labshare"
PASSWORD = "labpass123"


@pytest.fixture(scope="module")
def host():
    return lab_host(CLIENT_HOST)


def _fstab_line(host) -> str | None:
    """Retourne la ligne fstab qui monte MOUNT, sinon None."""
    fstab = host.file("/etc/fstab").content_string
    for line in fstab.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        fields = stripped.split()
        if len(fields) >= 2 and fields[1] == MOUNT:
            return stripped
    return None


def _credentials_path(host) -> str | None:
    """Extrait le chemin du fichier credentials= de la ligne fstab."""
    line = _fstab_line(host)
    if line is None:
        return None
    fields = line.split()
    if len(fields) < 4:
        return None
    for opt in fields[3].split(","):
        if opt.startswith("credentials="):
            return opt.split("=", 1)[1]
    return None


def test_mounted(host):
    """/mnt/labshare doit être monté (le partage SMB du serveur)."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} is not mounted. After the fstab entry: sudo mount -a",
        fr=f"{MOUNT} n'est pas monté. Après l'entrée fstab : sudo mount -a",
        ko=f"마운트되어 있지 않습니다({MOUNT}). fstab 항목을 추가한 뒤 실행하세요: sudo mount -a",
    )


def test_type_is_cifs(host):
    """Le montage doit être de type CIFS."""
    fstype = host.check_output("findmnt -no FSTYPE %s", MOUNT)
    assert fstype == "cifs", message(
        en=f"{MOUNT} must be a CIFS mount (seen: {fstype!r}).",
        fr=f"{MOUNT} doit être un montage CIFS (vu : {fstype!r}).",
        ko=f"{MOUNT} 마운트 유형은 CIFS여야 합니다(현재 상태: {fstype!r}).",
    )


def test_served_file_readable(host):
    """Le fichier servi par le serveur doit être lisible via le montage."""
    f = host.file(f"{MOUNT}/README.txt")
    assert f.exists, message(
        en=f"{MOUNT}/README.txt cannot be found: the CIFS mount does not serve the "
        "server's content (wrong share, or failed authentication).",
        fr=f"{MOUNT}/README.txt introuvable : le montage CIFS ne sert pas le "
        "contenu du serveur (mauvais partage, ou authentification échouée).",
        ko=f"{MOUNT}/README.txt 파일을 찾을 수 없습니다. CIFS 마운트가 서버의 콘텐츠를 "
        "제공하지 못하고 있습니다(잘못된 공유 경로 또는 인증 실패).",
    )


def test_fstab_persistent_netdev(host):
    """L'entrée fstab doit être persistante avec _netdev (montage réseau)."""
    line = _fstab_line(host)
    assert line is not None, message(
        en=f"No fstab entry for {MOUNT}: the mount would disappear at "
        "reboot. Add: //<server>/labshare /mnt/labshare cifs "
        "_netdev,credentials=<file> 0 0",
        fr=f"Aucune entrée fstab pour {MOUNT} : le montage disparaîtrait au "
        "reboot. Ajoute : //<serveur>/labshare /mnt/labshare cifs "
        "_netdev,credentials=<fichier> 0 0",
        ko=f"{MOUNT}에 대한 fstab 항목이 없어 재부팅 시 마운트가 사라집니다. "
        "다음을 추가하세요: //<server>/labshare /mnt/labshare cifs "
        "_netdev,credentials=<file> 0 0",
    )
    fields = line.split()
    assert len(fields) >= 4 and fields[2] == "cifs", message(
        en=f"The fstab entry for {MOUNT} must be of type cifs (seen: {line!r}).",
        fr=f"L'entrée fstab de {MOUNT} doit être de type cifs (vu : {line!r}).",
        ko=f"{MOUNT}의 fstab 항목은 유형이 cifs여야 합니다(현재 내용: {line!r}).",
    )
    assert "_netdev" in fields[3].split(","), message(
        en="The _netdev option is required for a network mount (it waits for the network "
        f"at boot). Seen: {fields[3]!r}.",
        fr="L'option _netdev est requise pour un montage réseau (attend le réseau "
        f"au boot). Vu : {fields[3]!r}.",
        ko="네트워크 마운트에는 부팅 시 네트워크를 기다리는 _netdev 옵션이 필수입니다"
        f"(현재 옵션: {fields[3]!r}).",
    )


def test_password_not_in_fstab(host):
    """/etc/fstab est lisible par tous : le mot de passe ne doit pas y être."""
    # On exige d'abord l'entrée : sinon « pas de mot de passe » serait vrai
    # trivialement sur un fstab vierge, et le test ne prouverait rien.
    assert _fstab_line(host) is not None, message(
        en=f"No fstab entry for {MOUNT}: nothing to check as long as the "
        "mount is not declared.",
        fr=f"Aucune entrée fstab pour {MOUNT} : rien à vérifier tant que le "
        "montage n'est pas déclaré.",
        ko=f"{MOUNT}에 대한 fstab 항목이 없습니다. 마운트가 선언되어 있지 않으면 "
        "검사를 진행할 수 없습니다.",
    )
    fstab = host.file("/etc/fstab").content_string
    assert PASSWORD not in fstab, message(
        en="The SMB password is written in clear text in /etc/fstab, which is "
        "readable by every user. Use the "
        "credentials=<file> option and put the password in that file.",
        fr="Le mot de passe SMB est écrit en clair dans /etc/fstab, qui est "
        "lisible par tous les utilisateurs. Utilise l'option "
        "credentials=<fichier> et mets le mot de passe dans ce fichier.",
        ko="모든 사용자가 읽을 수 있는 /etc/fstab에 SMB 비밀번호가 평문으로 기록되어 있습니다. "
        "credentials=<file> 옵션을 사용하고 비밀번호는 별도 파일에 저장하세요.",
    )


def test_credentials_file_is_protected(host):
    """Le fichier credentials doit exister et n'être lisible que par root."""
    path = _credentials_path(host)
    assert path is not None, message(
        en="The fstab entry must use the credentials=<file> option to "
        "keep the password out of /etc/fstab.",
        fr="L'entrée fstab doit utiliser l'option credentials=<fichier> pour "
        "garder le mot de passe hors de /etc/fstab.",
        ko="/etc/fstab에 비밀번호를 남기지 않으려면 fstab 항목에서 "
        "credentials=<file> 옵션을 사용해야 합니다.",
    )
    creds = host.file(path)
    assert creds.exists, message(
        en=f"The credentials file {path} referenced in /etc/fstab does not exist.",
        fr=f"Le fichier credentials {path} référencé dans /etc/fstab n'existe pas.",
        ko=f"/etc/fstab에서 참조한 credentials 파일이 존재하지 않습니다: {path}",
    )
    assert creds.mode == 0o600, message(
        en=f"The credentials file {path} contains a password: it must be "
        f"mode 0600 (seen: {oct(creds.mode)}).",
        fr=f"Le fichier credentials {path} contient un mot de passe : il doit être "
        f"en 0600 (vu : {oct(creds.mode)}).",
        ko=f"credentials 파일({path})에는 비밀번호가 들어 있으므로 "
        f"권한 모드가 0600이어야 합니다(현재 모드: {oct(creds.mode)}).",
    )
