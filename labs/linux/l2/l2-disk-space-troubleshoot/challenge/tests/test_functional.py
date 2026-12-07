"""Tests pytest+testinfra — l2-disk-space-troubleshoot.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : /srv/data toujours monté, occupation redescendue sous 50 %,
et la donnée légitime (app.log) conservée — l'apprenant a récupéré de l'espace
sans tout détruire.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"
MOUNT = "/srv/data"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.mark.garde_fou
def test_filesystem_still_mounted(host):
    """/srv/data doit rester monté (on ne résout pas en démontant/effaçant tout)."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} must stay mounted. The point is to free space, "
        "not to unmount the filesystem.",
        fr=f"{MOUNT} doit rester monté. Le but est de libérer de l'espace, "
        "pas de démonter le filesystem.",
        ko=f"{MOUNT} 경로는 계속 마운트되어 있어야 합니다. "
        "목표는 파일 시스템을 마운트 해제하는 것이 아니라 여유 공간을 확보하는 것입니다.",
    )


def test_usage_below_50_percent(host):
    """L'occupation de /srv/data doit être redescendue sous 50 %."""
    pct_raw = host.check_output(
        "df --output=pcent %s | tail -1 | tr -dc '0-9'", MOUNT
    )
    pct = int(pct_raw) if pct_raw.isdigit() else 100
    assert pct < 50, message(
        en=f"{MOUNT} is still {pct}% full. Find the big consumer "
        "(du -h --max-depth=1 /srv/data) and delete it to get back under 50%.",
        fr=f"{MOUNT} est encore occupé à {pct}%. Trouve le gros consommateur "
        "(du -h --max-depth=1 /srv/data) et supprime-le pour repasser sous 50 %.",
        ko=f"{MOUNT} 경로의 사용률이 아직 {pct}%입니다. 공간을 많이 차지하는 항목을 찾아"
        "(du -h --max-depth=1 /srv/data) 삭제하여 사용률을 50% 미만으로 낮추세요.",
    )


@pytest.mark.garde_fou
def test_legit_data_kept(host):
    """Le fichier légitime app.log doit être conservé."""
    f = host.file(f"{MOUNT}/app.log")
    assert f.exists, message(
        en=f"{MOUNT}/app.log has disappeared: delete only what is superfluous (the cache), "
        "not legitimate data.",
        fr=f"{MOUNT}/app.log a disparu : ne supprime que le superflu (le cache), "
        "pas les données légitimes.",
        ko=f"{MOUNT}/app.log 파일이 사라졌습니다. 정상 데이터는 유지하고 불필요한 항목(캐시)만 삭제하세요.",
    )
