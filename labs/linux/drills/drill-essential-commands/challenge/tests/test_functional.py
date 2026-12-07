"""Tests fonctionnels — drill-essential-commands.

5 tests = 5 tâches du drill. Chaque test vérifie l'état observable, jamais le
chemin pris par le candidat : peu importe qu'il ait utilisé find|tar, cut|sort|
uniq ou awk, seul le résultat compte.

Drill BI-DISTRIB : l'hôte n'est PAS codé en dur. `lab_target_host()` retourne
l'hôte de la target choisie (`dsoxlab check --target ubuntu`), exporté par
dsoxlab >= 0.1.7 via DSOXLAB_TARGET_HOST. Hors dsoxlab (pytest à la main, CI),
on retombe sur la target `default` du lab.yaml — d'où l'argument.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.mark.points(25)
def test_task1_archive_only_big_files(host):
    """L'archive doit contenir les fichiers > 1 Mio, et EUX SEULS."""
    assert host.file("/root/big.tar.gz").exists, message(
        en="/root/big.tar.gz is missing.",
        fr="/root/big.tar.gz est absent.",
        ko="/root/big.tar.gz 파일이 없습니다.",
    )
    listing = host.check_output("tar -tzf /root/big.tar.gz")
    bases = {
        e.rsplit("/", 1)[-1]
        for e in listing.split()
        if e and not e.endswith("/")
    }
    assert {"big1.dat", "big2.dat"} <= bases, message(
        en="Some files > 1 MiB are missing: big1.dat (2M) and big2.dat (3M) are "
        f"expected. Found: {sorted(bases)}.",
        fr="Il manque des fichiers > 1 Mio : big1.dat (2M) et big2.dat (3M) sont "
        f"attendus. Trouvés : {sorted(bases)}.",
        ko="1 MiB보다 큰 파일 일부가 누락되었습니다. big1.dat(2M)와 big2.dat(3M)가 "
        f"포함되어야 합니다. 확인된 파일: {sorted(bases)}.",
    )
    intrus = bases & {"small.txt", "tiny.log"}
    assert not intrus, message(
        en=f"The archive contains files SMALLER than 1 MiB: "
        f"{sorted(intrus)}. The criterion is the size, not the extension.",
        fr=f"L'archive contient des fichiers qui font MOINS de 1 Mio : "
        f"{sorted(intrus)}. Le critère est la taille, pas l'extension.",
        ko="아카이브에 1 MiB보다 작은 파일이 포함되어 있습니다: "
        f"{sorted(intrus)}. 기준은 확장자가 아니라 크기입니다.",
    )


@pytest.mark.points(20)
def test_task2_top_user(host):
    """Le rapport doit nommer l'utilisateur le plus présent (alice, 3 lignes)."""
    f = host.file("/root/top-user.txt")
    assert f.exists, message(
        en="/root/top-user.txt is missing.",
        fr="/root/top-user.txt est absent.",
        ko="/root/top-user.txt 파일이 없습니다.",
    )
    contenu = f.content_string.strip()
    assert contenu == "alice", message(
        en="The file must contain the single name of the most frequent user "
        "of access.csv (alice: 3 lines, against 2 for bob and 1 for "
        f"carol). Seen: {contenu!r}.",
        fr="Le fichier doit contenir le seul nom de l'utilisateur le plus "
        "fréquent d'access.csv (alice : 3 lignes, contre 2 pour bob et 1 pour "
        f"carol). Vu : {contenu!r}.",
        ko="access.csv에서 가장 자주 등장하는 사용자의 이름만 기록되어 있어야 합니다 "
        "(alice 3줄, bob 2줄, carol 1줄). "
        f"확인된 값: {contenu!r}.",
    )


@pytest.mark.points(15)
def test_task3_links(host):
    """Un lien physique (même inode) et un lien symbolique."""
    src_inode = host.check_output("stat -c %%i %s", "/srv/drill/access.csv")
    hard = host.file("/root/access.hard")
    assert hard.exists, message(
        en="/root/access.hard is missing.",
        fr="/root/access.hard est absent.",
        ko="/root/access.hard 파일이 없습니다.",
    )
    assert host.check_output("stat -c %%i %s", "/root/access.hard") == src_inode, message(
        en="/root/access.hard is not a HARD link to "
        "/srv/drill/access.csv: the inodes differ. A copy does not count.",
        fr="/root/access.hard n'est pas un lien PHYSIQUE vers "
        "/srv/drill/access.csv : les inodes diffèrent. Une copie ne compte pas.",
        ko="/root/access.hard가 /srv/drill/access.csv의 하드 링크가 아닙니다. "
        "inode가 서로 다르며, 단순 복사본은 인정되지 않습니다.",
    )
    soft = host.file("/root/access.soft")
    assert soft.exists, message(
        en="/root/access.soft is missing.",
        fr="/root/access.soft est absent.",
        ko="/root/access.soft 파일이 없습니다.",
    )
    assert soft.is_symlink, message(
        en="/root/access.soft must be a SYMBOLIC link.",
        fr="/root/access.soft doit être un lien SYMBOLIQUE.",
        ko="/root/access.soft는 심볼릭 링크여야 합니다.",
    )


@pytest.mark.points(20)
def test_task4_report_ownership_and_mode(host):
    """Le rapport doit appartenir à drilluser:drillers en 0640."""
    f = host.file("/srv/drill/report.txt")
    assert f.exists, message(
        en="/srv/drill/report.txt has disappeared.",
        fr="/srv/drill/report.txt a disparu.",
        ko="/srv/drill/report.txt 파일이 사라졌습니다.",
    )
    assert f.user == "drilluser", message(
        en=f"The owner must be drilluser (seen: {f.user}).",
        fr=f"Le propriétaire doit être drilluser (vu : {f.user}).",
        ko=f"소유자는 drilluser여야 합니다 (확인된 값: {f.user}).",
    )
    assert f.group == "drillers", message(
        en=f"The group must be drillers (seen: {f.group}).",
        fr=f"Le groupe doit être drillers (vu : {f.group}).",
        ko=f"그룹은 drillers여야 합니다 (확인된 값: {f.group}).",
    )
    assert f.mode == 0o640, message(
        en="The mode must be 0640: read/write for the owner, "
        "read for the group, NOTHING for others, since it is a "
        f"confidential report. Seen: {oct(f.mode)}.",
        fr="Le mode doit être 0640 : lecture/écriture pour le propriétaire, "
        "lecture pour le groupe, RIEN pour les autres — c'est un rapport "
        f"confidentiel. Vu : {oct(f.mode)}.",
        ko="권한 모드는 0640이어야 합니다. 기밀 보고서이므로 소유자는 읽기/쓰기, "
        "그룹은 읽기, 기타 사용자는 권한 없음으로 설정해야 합니다. "
        f"확인된 값: {oct(f.mode)}.",
    )


@pytest.mark.points(20)
def test_task5_streams_are_split(host):
    """stdout et stderr doivent être séparés dans deux fichiers distincts."""
    out = host.file("/root/out.log")
    err = host.file("/root/err.log")
    assert out.exists, message(
        en="/root/out.log is missing.",
        fr="/root/out.log est absent.",
        ko="/root/out.log 파일이 없습니다.",
    )
    assert err.exists, message(
        en="/root/err.log is missing.",
        fr="/root/err.log est absent.",
        ko="/root/err.log 파일이 없습니다.",
    )

    out_c, err_c = out.content_string, err.content_string
    assert "ligne standard 1" in out_c and "ligne standard 2" in out_c, message(
        en=f"/root/out.log must contain standard output. Seen: {out_c!r}",
        fr=f"/root/out.log doit contenir la sortie standard. Vu : {out_c!r}",
        ko=f"/root/out.log에 표준 출력이 포함되어야 합니다. 확인된 값: {out_c!r}",
    )
    assert "erreur" not in out_c, message(
        en="/root/out.log contains error lines: the two streams were "
        f"merged (2>&1?) instead of being separated. Seen: {out_c!r}",
        fr="/root/out.log contient des lignes d'erreur : les deux flux ont été "
        f"mélangés (2>&1 ?) au lieu d'être séparés. Vu : {out_c!r}",
        ko="/root/out.log에 오류 줄이 섞여 있습니다. 두 스트림이 분리되지 않고 "
        f"합쳐졌습니다(2>&1?). 확인된 값: {out_c!r}",
    )
    assert "erreur A" in err_c and "erreur B" in err_c, message(
        en=f"/root/err.log must contain the error output. Seen: {err_c!r}",
        fr=f"/root/err.log doit contenir la sortie d'erreur. Vu : {err_c!r}",
        ko=f"/root/err.log에 표준 오류가 포함되어야 합니다. 확인된 값: {err_c!r}",
    )
    assert "ligne standard" not in err_c, message(
        en=f"/root/err.log contains standard output. Seen: {err_c!r}",
        fr=f"/root/err.log contient la sortie standard. Vu : {err_c!r}",
        ko=f"/root/err.log에 표준 출력이 섞여 있습니다. 확인된 값: {err_c!r}",
    )
