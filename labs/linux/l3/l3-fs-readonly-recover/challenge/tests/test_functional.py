"""Tests pytest+testinfra — l3-fs-readonly-recover.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : /srv/data remonté en lecture-écriture, réellement inscriptible,
et un fstab propre (mount -a réussit — plus d'option invalide).
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"
MOUNT = "/srv/data"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_mounted_read_write(host):
    """/srv/data doit être monté en lecture-écriture (plus en ro)."""
    opts = host.check_output("findmnt -no OPTIONS %s", MOUNT).split(",")
    assert "rw" in opts, message(
        en=f"{MOUNT} must be remounted read-write (seen: {opts}). "
        f"mount -o remount,rw {MOUNT}",
        fr=f"{MOUNT} doit être remonté en lecture-écriture (vu : {opts}). "
        f"mount -o remount,rw {MOUNT}",
        ko=f"{MOUNT} 경로를 읽기-쓰기 모드로 다시 마운트해야 합니다(현재: {opts}). "
        f"mount -o remount,rw {MOUNT}",
    )
    assert "ro" not in opts, message(
        en=f"{MOUNT} is still read-only (options: {opts}).",
        fr=f"{MOUNT} est encore en lecture seule (options : {opts}).",
        ko=f"{MOUNT} 경로가 여전히 읽기 전용 상태입니다(옵션: {opts}).",
    )


def test_writable(host):
    """/srv/data doit être réellement inscriptible."""
    rc = host.run("touch /srv/data/.rw_probe && rm -f /srv/data/.rw_probe").rc
    assert rc == 0, message(
        en=f"{MOUNT} must be writable: writing a test file failed.",
        fr=f"{MOUNT} doit être inscriptible : l'écriture d'un fichier de test a échoué.",
        ko=f"{MOUNT} 경로에 쓰기가 가능해야 합니다. 테스트 파일 쓰기에 실패했습니다.",
    )


@pytest.mark.garde_fou
def test_fstab_clean(host):
    """mount -a doit réussir : l'option invalide de fstab a été corrigée."""
    result = host.run("mount -a")
    assert result.rc == 0, message(
        en="mount -a still fails: the fstab entry for /srv/data still has an "
        f"invalid option (fix \"defalts\" into \"defaults\").\n{result.stderr}",
        fr="mount -a échoue encore : l'entrée fstab de /srv/data a toujours une "
        f"option invalide (corrige « defalts » en « defaults »).\n{result.stderr}",
        ko="mount -a 명령이 여전히 실패합니다. /srv/data의 fstab 항목에 잘못된 "
        f'옵션이 남아 있습니다("defalts"를 "defaults"로 수정하세요).\n{result.stderr}',
    )


def test_no_bad_option_in_fstab(host):
    """L'option fautive ne doit plus figurer dans /etc/fstab."""
    fstab = host.file("/etc/fstab").content_string
    assert "defalts" not in fstab, message(
        en="The invalid option \"defalts\" is still in /etc/fstab. Replace it "
        "with \"defaults\".",
        fr="L'option invalide « defalts » est encore dans /etc/fstab — remplace-la "
        "par « defaults ».",
        ko='잘못된 옵션 "defalts"가 /etc/fstab에 여전히 남아 있습니다. '
        '"defaults"로 수정하세요.',
    )
