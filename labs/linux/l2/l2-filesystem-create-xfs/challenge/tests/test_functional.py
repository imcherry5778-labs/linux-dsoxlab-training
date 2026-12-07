"""Tests pytest+testinfra — l2-filesystem-create-xfs.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` du formateur (chiffré ansible-vault) avant les tests en mode CI.
En `dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : la partition porte réellement un XFS, avec le bon label, et
elle est montée — lu via blkid/testinfra, pas la commande tapée.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"
MOUNT = "/srv/xfs"
LABEL = "DATA"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def part(host) -> str:
    """Partition cible, lue depuis l'env posé par le setup."""
    out = host.check_output("cat /root/xfs-disk.env")
    for line in out.splitlines():
        if line.startswith("PART="):
            return line.split("=", 1)[1].strip()
    pytest.fail(message(
        en="/root/xfs-disk.env 파일에 PART= 항목이 없습니다 (초기 설정이 실행되었는지 확인하세요).",
        fr="/root/xfs-disk.env sans PART= (setup non joué ?)",
        ko="/root/xfs-disk.env 파일에 PART= 항목이 없습니다 (초기 설정이 실행되었는지 확인하세요).",
    ))


def test_filesystem_is_xfs(host, part):
    """La partition doit porter un filesystem XFS."""
    fstype = host.check_output("blkid -s TYPE -o value %s || true", part)
    assert fstype == "xfs", message(
        en=f"{part} 파티션은 XFS로 포맷되어 있어야 합니다 (확인된 값: {fstype!r}). "
        f"사용 명령어: mkfs.xfs -L {LABEL} {part}",
        fr=f"{part} doit être formaté en XFS (vu : {fstype!r}). "
        f"Utilise : mkfs.xfs -L {LABEL} {part}",
        ko=f"{part} 파티션은 XFS로 포맷되어 있어야 합니다 (확인된 값: {fstype!r}). "
        f"사용 명령어: mkfs.xfs -L {LABEL} {part}",
    )


def test_filesystem_label(host, part):
    """Le filesystem doit porter le label DATA."""
    label = host.check_output("blkid -s LABEL -o value %s || true", part)
    assert label == LABEL, message(
        en=f"파일 시스템 레이블이 {LABEL!r} 값과 일치해야 합니다 (확인된 값: {label!r}). "
        f"mkfs.xfs -L {LABEL} … 또는 xfs_admin -L {LABEL} {part}",
        fr=f"Le filesystem doit avoir le label {LABEL!r} (vu : {label!r}). "
        f"mkfs.xfs -L {LABEL} ... ou xfs_admin -L {LABEL} {part}",
        ko=f"파일 시스템 레이블이 {LABEL!r} 값과 일치해야 합니다 (확인된 값: {label!r}). "
        f"mkfs.xfs -L {LABEL} … 또는 xfs_admin -L {LABEL} {part}",
    )


def test_mounted_at_target(host):
    """Le filesystem doit être monté sur /srv/xfs."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} 경로가 마운트되어 있지 않습니다. 마운트 지점을 생성한 뒤 다음 명령을 실행하세요: mount … {MOUNT}",
        fr=f"{MOUNT} n'est pas monté. Crée le point de montage puis : mount ... {MOUNT}",
        ko=f"{MOUNT} 경로가 마운트되어 있지 않습니다. 마운트 지점을 생성한 뒤 다음 명령을 실행하세요: mount … {MOUNT}",
    )


def test_mount_type_is_xfs(host):
    """Le montage sur /srv/xfs doit être de type xfs."""
    mp = host.mount_point(MOUNT)
    assert mp.exists and mp.filesystem == "xfs", message(
        en=f"{MOUNT} 경로는 XFS로 마운트되어 있어야 합니다 (확인된 값: {mp.filesystem if mp.exists else 'not mounted'}).",
        fr=f"{MOUNT} doit être un montage XFS (vu : {mp.filesystem if mp.exists else 'non monté'}).",
        ko=f"{MOUNT} 경로는 XFS로 마운트되어 있어야 합니다 (확인된 값: {mp.filesystem if mp.exists else 'not mounted'}).",
    )
