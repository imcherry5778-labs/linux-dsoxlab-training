"""Tests fonctionnels — drill-storage.

5 tests = 5 tâches. On interroge les outils eux-mêmes (lsblk, pvs/vgs/lvs,
findmnt, swapon) plutôt que des fichiers : ce qui compte est l'état RÉEL du
stockage, pas ce qui est écrit quelque part.

Drill BI-DISTRIB : hôte non codé en dur (`lab_target_host()`, dsoxlab >= 0.1.7).
parted, LVM, XFS et mkswap se comportent à l'identique sur RHEL et Debian.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")
MOUNT = "/mnt/data"
GIB = 1024 ** 3


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _fstab_line(host, mount: str) -> str | None:
    for ligne in host.file("/etc/fstab").content_string.splitlines():
        nette = ligne.strip()
        if nette.startswith("#"):
            continue
        champs = nette.split()
        if len(champs) >= 2 and champs[1] == mount:
            return nette
    return None


@pytest.mark.points(20)
def test_task1_gpt_partitions(host):
    """/dev/vdb doit porter une table GPT et deux partitions (2 Gio / 1 Gio)."""
    label = host.check_output(
        "lsblk -dno PTTYPE /dev/vdb 2>/dev/null || true"
    ).strip()
    assert label == "gpt", message(
        en=f"/dev/vdb must carry a GPT partition table (seen: {label!r}).",
        fr=f"/dev/vdb doit porter une table de partitions GPT (vu : {label!r}).",
        ko=f"/dev/vdb에 GPT 파티션 테이블이 있어야 합니다 (확인된 값: {label!r}).",
    )
    for part, attendu_gio in (("/dev/vdb1", 2), ("/dev/vdb2", 1)):
        taille = host.check_output("lsblk -bdno SIZE %s", part)
        gio = int(taille) / GIB
        assert abs(gio - attendu_gio) < 0.15, message(
            en=f"{part} must be about {attendu_gio} GiB (seen: {gio:.2f} GiB).",
            fr=f"{part} doit faire environ {attendu_gio} Gio (vu : {gio:.2f} Gio).",
            ko=f"파티션 {part} 크기가 약 {attendu_gio} GiB여야 합니다 "
            f"(확인된 크기: {gio:.2f} GiB).",
        )


@pytest.mark.points(20)
def test_task2_lvm_stack(host):
    """vgdrill doit reposer sur /dev/vdb1, et porter lvdata en XFS."""
    pvs = host.check_output("pvs --noheadings -o pv_name,vg_name")
    assert "/dev/vdb1" in pvs and "vgdrill" in pvs, message(
        en=f"/dev/vdb1 must be a PV of the vgdrill group. Seen:\n{pvs}",
        fr=f"/dev/vdb1 doit être un PV du groupe vgdrill. Vu :\n{pvs}",
        ko=f"/dev/vdb1은 vgdrill 볼륨 그룹(VG)의 물리 볼륨(PV)이어야 합니다. "
        f"확인된 목록:\n{pvs}",
    )
    lvs = host.check_output("lvs --noheadings -o lv_name,vg_name")
    assert "lvdata" in lvs and "vgdrill" in lvs, message(
        en=f"The lvdata logical volume must exist in vgdrill. Seen:\n{lvs}",
        fr=f"Le volume logique lvdata doit exister dans vgdrill. Vu :\n{lvs}",
        ko=f"vgdrill 안에 lvdata 논리 볼륨(LV)이 존재해야 합니다. 확인된 목록:\n{lvs}",
    )
    fstype = host.check_output(
        "blkid -s TYPE -o value /dev/vgdrill/lvdata 2>/dev/null || true"
    ).strip()
    assert fstype == "xfs", message(
        en=f"lvdata must be formatted as XFS (seen: {fstype!r}).",
        fr=f"lvdata doit être formaté en XFS (vu : {fstype!r}).",
        ko=f"lvdata는 XFS 파일 시스템으로 포맷되어 있어야 합니다 (확인된 값: {fstype!r}).",
    )


@pytest.mark.points(20)
def test_task3_mounted_by_uuid(host):
    """/mnt/data monté depuis lvdata, persistant PAR UUID."""
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} is not mounted.",
        fr=f"{MOUNT} n'est pas monté.",
        ko=f"{MOUNT} 경로가 마운트되어 있지 않습니다.",
    )
    source = host.check_output("findmnt -no SOURCE %s", MOUNT)
    assert "vgdrill" in source and "lvdata" in source, message(
        en=f"{MOUNT} must be mounted from vgdrill/lvdata (seen: {source}).",
        fr=f"{MOUNT} doit être monté depuis vgdrill/lvdata (vu : {source}).",
        ko=f"{MOUNT} 마운트 지점은 vgdrill/lvdata에서 마운트되어야 합니다 "
        f"(확인된 소스: {source}).",
    )
    ligne = _fstab_line(host, MOUNT)
    assert ligne is not None, message(
        en=f"No fstab entry for {MOUNT}: the mount would be lost at reboot.",
        fr=f"Aucune entrée fstab pour {MOUNT} : le montage serait perdu au reboot.",
        ko=f"{MOUNT} 경로에 대한 fstab 항목이 없습니다. 재부팅 시 마운트가 유지되지 않습니다.",
    )
    assert ligne.split()[0].startswith("UUID="), message(
        en="The fstab entry must reference the filesystem by UUID=, not "
        f"by device path. Seen: {ligne!r}",
        fr="L'entrée fstab doit référencer le système de fichiers par UUID=, pas "
        f"par chemin de device. Vu : {ligne!r}",
        ko="fstab 항목은 장치 경로가 아니라 UUID= 형식으로 파일 시스템을 "
        f"참조해야 합니다. 확인된 항목: {ligne!r}",
    )


@pytest.mark.points(20)
def test_task4_swapfile(host):
    """/swapfile de 128 Mio, actif et persistant."""
    swaps = host.check_output("swapon --show=NAME --noheadings || true")
    assert "/swapfile" in swaps, message(
        en=f"/swapfile is not an active swap. Seen: {swaps!r}",
        fr=f"/swapfile n'est pas un swap actif. Vu : {swaps!r}",
        ko=f"/swapfile이 활성 스왑으로 등록되어 있지 않습니다. 확인된 스왑: {swaps!r}",
    )
    taille = int(host.check_output("stat -c %%s %s", "/swapfile"))
    mio = taille // (1024 * 1024)
    assert 125 <= mio <= 131, message(
        en=f"/swapfile must be about 128 MiB (seen: {mio} MiB).",
        fr=f"/swapfile doit faire ~128 Mio (vu : {mio} Mio).",
        ko=f"/swapfile 크기는 약 128 MiB여야 합니다 (확인된 크기: {mio} MiB).",
    )
    ligne = next(
        (entree for entree in host.file("/etc/fstab").content_string.splitlines()
         if "/swapfile" in entree and not entree.strip().startswith("#")),
        None,
    )
    assert ligne is not None and "swap" in ligne.split(), message(
        en="No fstab entry of type swap for /swapfile: the swap would be "
        "lost at reboot.",
        fr="Aucune entrée fstab de type swap pour /swapfile : le swap serait "
        "perdu au reboot.",
        ko="/swapfile에 대한 swap 유형의 fstab 항목이 없습니다. "
        "재부팅 시 스왑이 유지되지 않습니다.",
    )


@pytest.mark.points(20)
def test_task5_extended_online(host):
    """lvdata étendu à 1.5 Gio, et le FS XFS suit — sans démontage."""
    taille_lv = host.check_output(
        "lvs --noheadings --units b --nosuffix -o lv_size /dev/vgdrill/lvdata"
    ).strip()
    gio_lv = int(float(taille_lv)) / GIB
    assert gio_lv >= 1.45, message(
        en=f"lvdata must be extended to 1.5 GiB (seen: {gio_lv:.2f} GiB).",
        fr=f"lvdata doit être étendu à 1,5 Gio (vu : {gio_lv:.2f} Gio).",
        ko=f"lvdata가 1.5 GiB로 확장되어 있어야 합니다 (확인된 크기: {gio_lv:.2f} GiB).",
    )
    # Étendre le LV ne suffit pas : le système de fichiers doit avoir suivi.
    # C'est LE piège — sans xfs_growfs, l'espace n'est pas utilisable.
    taille_fs = host.check_output("findmnt -bno SIZE %s", MOUNT)
    gio_fs = int(taille_fs) / GIB
    assert gio_fs >= 1.4, message(
        en="The logical volume was extended but NOT the filesystem: "
        f"the space is unusable. The FS is only {gio_fs:.2f} GiB "
        f"for an LV of {gio_lv:.2f} GiB. XFS had to be grown to follow.",
        fr="Le volume logique a été étendu mais PAS le système de fichiers : "
        f"l'espace n'est pas utilisable. Le FS ne fait que {gio_fs:.2f} Gio "
        f"pour un LV de {gio_lv:.2f} Gio. Il fallait faire suivre XFS.",
        ko="논리 볼륨(LV)은 확장되었지만 파일 시스템은 확장되지 않아 추가 공간을 "
        f"사용할 수 없습니다. LV 크기는 {gio_lv:.2f} GiB인데 파일 시스템은 "
        f"{gio_fs:.2f} GiB에 머물러 있습니다. XFS도 함께 확장해야 합니다.",
    )
    assert host.mount_point(MOUNT).exists, message(
        en=f"{MOUNT} must still be mounted: the extension is done online.",
        fr=f"{MOUNT} doit toujours être monté : l'extension se fait à chaud.",
        ko=f"{MOUNT} 마운트 지점이 계속 마운트된 상태여야 합니다. "
        "확장은 온라인으로 수행해야 합니다.",
    )
