"""Tests pytest+testinfra — lfcs-storage-quotas.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : le disque est monté en XFS, les quotas utilisateur sont
réellement ACTIFS (accounting + enforcement dans le noyau), l'entrée fstab rend
le tout persistant (le piège : un montage manuel perd les quotas au reboot), et
la limite de devops est effectivement appliquée.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "ubuntu-lfcs-1.lab"
MOUNT = "/srv/data"
DEVICE = "/dev/vdb"
QUOTA_USER = "devops"
# xfs_quota rend les limites en blocs de 1 Ko : 40M -> 40960, 50M -> 51200.
BSOFT_KB = 40960
BHARD_KB = 51200


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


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


def test_mounted_from_dedicated_disk(host):
    """/srv/data doit être monté depuis /dev/vdb, en XFS."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} is not mounted. Format {DEVICE} as XFS then mount it.",
        fr=f"{MOUNT} n'est pas monté. Formate {DEVICE} en XFS puis monte-le.",
        ko=f"마운트되어 있지 않습니다({MOUNT}). {DEVICE} 장치를 XFS로 포맷한 뒤 마운트하세요.",
    )
    source, fstype = host.check_output(
        "findmnt -no SOURCE,FSTYPE %s", MOUNT
    ).split()
    assert source == DEVICE, message(
        en=f"{MOUNT} must be mounted from {DEVICE} (seen: {source!r}).",
        fr=f"{MOUNT} doit être monté depuis {DEVICE} (vu : {source!r}).",
        ko=f"{MOUNT} 경로는 {DEVICE} 장치에서 마운트되어야 합니다(현재 소스: {source!r}).",
    )
    assert fstype == "xfs", message(
        en=f"{MOUNT} must be an XFS filesystem (seen: {fstype!r}).",
        fr=f"{MOUNT} doit être un système de fichiers XFS (vu : {fstype!r}).",
        ko=f"{MOUNT} 경로의 파일 시스템은 XFS여야 합니다(현재 유형: {fstype!r}).",
    )


def test_user_quota_enforced(host):
    """Les quotas utilisateur doivent être actifs ET appliqués sur le montage."""
    state = host.check_output('xfs_quota -x -c "state -u" %s', MOUNT)
    assert "Accounting: ON" in state, message(
        en="User quota accounting is OFF: the mount was not done "
        "with the uquota option. Seen:\n" + state,
        fr="La comptabilité des quotas utilisateur est OFF : le montage n'a pas "
        "été fait avec l'option uquota. Vu :\n" + state,
        ko="사용자 쿼터 집계(Accounting)가 OFF 상태입니다. uquota 옵션으로 "
        "마운트되지 않았습니다. 현재 상태:\n" + state,
    )
    assert "Enforcement: ON" in state, message(
        en="User quota enforcement is OFF: the limit would "
        "never be imposed. Seen:\n" + state,
        fr="L'application des quotas utilisateur est OFF : la limite ne serait "
        "jamais imposée. Vu :\n" + state,
        ko="사용자 쿼터 강제(Enforcement)가 OFF 상태입니다. 용량 제한이 "
        "적용되지 않습니다. 현재 상태:\n" + state,
    )


def test_fstab_persistent_with_quota_option(host):
    """L'entrée fstab doit rendre le montage ET les quotas persistants."""
    line = _fstab_line(host)
    assert line is not None, message(
        en=f"No fstab entry for {MOUNT}: the mount would disappear at "
        f"reboot. Add: {DEVICE} {MOUNT} xfs defaults,uquota 0 0",
        fr=f"Aucune entrée fstab pour {MOUNT} : le montage disparaîtrait au "
        f"reboot. Ajoute : {DEVICE} {MOUNT} xfs defaults,uquota 0 0",
        ko=f"{MOUNT}에 대한 fstab 항목이 없어 재부팅 시 마운트가 사라집니다. "
        f"다음을 추가하세요: {DEVICE} {MOUNT} xfs defaults,uquota 0 0",
    )
    fields = line.split()
    assert len(fields) >= 4 and fields[2] == "xfs", message(
        en=f"The fstab entry for {MOUNT} must be of type xfs (seen: {line!r}).",
        fr=f"L'entrée fstab de {MOUNT} doit être de type xfs (vu : {line!r}).",
        ko=f"{MOUNT}의 fstab 항목은 유형이 xfs여야 합니다(현재 내용: {line!r}).",
    )
    opts = fields[3].split(",")
    assert any(o in ("uquota", "usrquota", "quota") for o in opts), message(
        en="The fstab entry must carry the user quota option (uquota), "
        "otherwise the quotas are lost at reboot. That is THE trap. "
        f"Seen: {fields[3]!r}.",
        fr="L'entrée fstab doit porter l'option de quota utilisateur (uquota), "
        "sinon les quotas sont perdus au reboot — c'est LE piège. "
        f"Vu : {fields[3]!r}.",
        ko="fstab 항목에 사용자 쿼터 옵션(uquota)이 포함되어야 하며, "
        "그렇지 않으면 재부팅 시 쿼터가 사라집니다. 바로 이 부분이 핵심 함정입니다. "
        f"현재 옵션: {fields[3]!r}.",
    )


def test_devops_block_limit_applied(host):
    """devops doit porter la limite de blocs demandée (40M souple / 50M dure)."""
    report = host.check_output('xfs_quota -x -c "report -u -N -b" %s', MOUNT)
    line = next(
        (ligne for ligne in report.splitlines() if ligne.split() and ligne.split()[0] == QUOTA_USER),
        None,
    )
    assert line is not None, message(
        en=f"User {QUOTA_USER} does not appear in the quota report. "
        f'Impose the limit: xfs_quota -x -c "limit bsoft=40m bhard=50m '
        f'{QUOTA_USER}" {MOUNT}. Seen:\n{report}' ,
        fr=f"L'utilisateur {QUOTA_USER} n'apparaît pas dans le rapport de quotas. "
        f'Impose la limite : xfs_quota -x -c "limit bsoft=40m bhard=50m '
        f'{QUOTA_USER}" {MOUNT}. Vu :\n{report}',
        ko=f"쿼터 보고서에 사용자 '{QUOTA_USER}' 항목이 없습니다. "
        f'다음 명령으로 제한을 적용하세요: xfs_quota -x -c "limit bsoft=40m bhard=50m '
        f'{QUOTA_USER}" {MOUNT}. 현재 보고서:\n{report}',
    )
    fields = line.split()
    soft, hard = int(fields[2]), int(fields[3])
    assert soft == BSOFT_KB, message(
        en=f"The soft quota of {QUOTA_USER} must be 40M ({BSOFT_KB} blocks of "
        f"1K), seen: {soft}.",
        fr=f"Le quota souple de {QUOTA_USER} doit être 40M ({BSOFT_KB} blocs de "
        f"1K), vu : {soft}.",
        ko=f"사용자 '{QUOTA_USER}'의 소프트 쿼터는 40M(1K 블록 {BSOFT_KB}개)이어야 "
        f"합니다(현재 값: {soft}).",
    )
    assert hard == BHARD_KB, message(
        en=f"The hard quota of {QUOTA_USER} must be 50M ({BHARD_KB} blocks of 1K), "
        f"seen: {hard}.",
        fr=f"Le quota dur de {QUOTA_USER} doit être 50M ({BHARD_KB} blocs de 1K), "
        f"vu : {hard}.",
        ko=f"사용자 '{QUOTA_USER}'의 하드 쿼터는 50M(1K 블록 {BHARD_KB}개)이어야 "
        f"합니다(현재 값: {hard}).",
    )
