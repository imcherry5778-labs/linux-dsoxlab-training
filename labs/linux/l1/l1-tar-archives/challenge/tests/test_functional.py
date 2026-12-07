"""test_functional.py — l1-tar-archives

Prouve l'ÉTAT (les archives réellement produites et leur contenu), pas les
commandes tapées. On ouvre les archives avec le module `tarfile` de Python et on
vérifie leurs membres et la compression réelle — impossible à tromper en tapant
la bonne commande sans produire le bon fichier.

Point de départ : `rapport.txt`, `config.yaml`, `notes.txt`, copiés par
`dsoxlab run`.
"""
from __future__ import annotations

import pathlib
import tarfile

from conftest import message

WORK = pathlib.Path(".")
SOURCES = ("rapport.txt", "config.yaml", "notes.txt")


def _members(archive: str) -> set[str]:
    with tarfile.open(WORK / archive) as tar:
        return {pathlib.PurePath(m.name).name for m in tar.getmembers() if m.isfile()}


def test_targz_created_and_gzip() -> None:
    """docs.tar.gz existe, est un tar RÉELLEMENT gzip, et contient les 3 fichiers."""
    f = WORK / "docs.tar.gz"
    assert f.exists(), message(
        en="docs.tar.gz is missing. Create the gzip archive: "
        "tar czf docs.tar.gz rapport.txt config.yaml notes.txt",
        fr="docs.tar.gz manquant. Crée l'archive gzip : "
        "tar czf docs.tar.gz rapport.txt config.yaml notes.txt",
        ko="docs.tar.gz 파일이 없습니다. gzip 아카이브를 생성하세요: "
        "tar czf docs.tar.gz rapport.txt config.yaml notes.txt",
    )
    assert tarfile.is_tarfile(f), message(
        en="docs.tar.gz is not a valid tar archive.",
        fr="docs.tar.gz n'est pas une archive tar valide.",
        ko="docs.tar.gz 파일은 유효한 tar 아카이브가 아닙니다.",
    )
    # La compression gzip commence par les octets magiques 1f 8b.
    with open(f, "rb") as fh:
        assert fh.read(2) == b"\x1f\x8b", message(
            en="docs.tar.gz is not gzip-compressed: use the z option (tar czf).",
            fr="docs.tar.gz n'est pas compressé en gzip : utilise l'option z (tar czf).",
            ko="docs.tar.gz 파일이 gzip으로 압축되지 않았습니다. z 옵션을 사용하세요(tar czf).",
        )
    assert _members("docs.tar.gz") == set(SOURCES), message(
        en=f"docs.tar.gz must contain exactly {set(SOURCES)}, "
        f"found {_members('docs.tar.gz')}.",
        fr=f"docs.tar.gz doit contenir exactement {set(SOURCES)}, "
        f"trouvé {_members('docs.tar.gz')}.",
        ko=f"docs.tar.gz에는 정확히 {set(SOURCES)} 항목이 포함되어야 합니다"
        f"(실제 항목: {_members('docs.tar.gz')}).",
    )


def _nom_liste(ligne: str) -> str:
    """Le nom du membre sur une ligne de listing, court (tar tzf) ou détaillé (tar tvzf).

    La forme détaillée finit par le chemin, après droits, propriétaire, taille et
    date : le dernier mot est donc le chemin dans les deux formes. Les trois
    fichiers du lab n'ont pas d'espace dans leur nom.
    """
    return pathlib.PurePath(ligne.split()[-1]).name


def test_liste_matches_archive() -> None:
    """liste.txt = le listing de l'archive (tar tzf ou tar tvzf)."""
    f = WORK / "liste.txt"
    assert f.exists(), message(
        en="liste.txt is missing. List the contents: tar tzf docs.tar.gz > liste.txt",
        fr="liste.txt manquant. Liste le contenu : tar tzf docs.tar.gz > liste.txt",
        ko="liste.txt 파일이 없습니다. 아카이브 목록을 저장하세요: tar tzf docs.tar.gz > liste.txt",
    )
    listed = {
        _nom_liste(ln)
        for ln in f.read_text(encoding="utf-8").splitlines()
        # Une entrée de répertoire (`docs/`) n'est pas un fichier de l'archive.
        if ln.strip() and not ln.rstrip().endswith("/")
    }
    assert listed == set(SOURCES), message(
        en=f"liste.txt must list the archive's members {set(SOURCES)}, "
        f"found {listed}.",
        fr=f"liste.txt doit lister les membres de l'archive {set(SOURCES)}, "
        f"trouvé {listed}.",
        ko=f"liste.txt에는 아카이브 항목 {set(SOURCES)} 목록이 모두 들어 있어야 합니다"
        f"(확인된 항목: {listed}).",
    )


def test_selective_extract() -> None:
    """extrait/rapport.txt = SEUL rapport.txt extrait, contenu intact (tar xzf ... -C)."""
    extracted = WORK / "extrait" / "rapport.txt"
    assert extracted.exists(), message(
        en="extrait/rapport.txt is missing. Extract a single member into a directory: "
        "mkdir -p extrait && tar xzf docs.tar.gz -C extrait rapport.txt",
        fr="extrait/rapport.txt manquant. Extrais un seul membre dans un dossier : "
        "mkdir -p extrait && tar xzf docs.tar.gz -C extrait rapport.txt",
        ko="extrait/rapport.txt 파일이 없습니다. 대상 디렉터리에 파일 하나만 추출하세요: "
        "mkdir -p extrait && tar xzf docs.tar.gz -C extrait rapport.txt",
    )
    assert (
        extracted.read_text(encoding="utf-8")
        == (WORK / "rapport.txt").read_text(encoding="utf-8")
    ), message(
        en="extrait/rapport.txt must be identical to the original rapport.txt.",
        fr="extrait/rapport.txt doit être identique au rapport.txt d'origine.",
        ko="extrait/rapport.txt 파일의 내용이 원본 rapport.txt와 일치해야 합니다.",
    )
    # Extraction SÉLECTIVE : les autres membres ne doivent pas être là.
    for other in ("config.yaml", "notes.txt"):
        assert not (WORK / "extrait" / other).exists(), message(
            en=f"extraction was not selective: {other} was not supposed to be extracted. "
            "Name the member: tar xzf docs.tar.gz -C extrait rapport.txt",
            fr=f"extraction non sélective : {other} ne devait pas être extrait. "
            "Précise le membre : tar xzf docs.tar.gz -C extrait rapport.txt",
            ko=f"선택 추출이 아닙니다. 추출 대상이 아닌 파일({other})이 함께 풀렸습니다. "
            "추출할 항목을 지정하세요: tar xzf docs.tar.gz -C extrait rapport.txt",
        )


def test_bzip2_created() -> None:
    """docs.tar.bz2 existe, est un tar RÉELLEMENT bzip2, et contient les 3 fichiers."""
    f = WORK / "docs.tar.bz2"
    assert f.exists(), message(
        en="docs.tar.bz2 is missing. Create the bzip2 archive: "
        "tar cjf docs.tar.bz2 rapport.txt config.yaml notes.txt",
        fr="docs.tar.bz2 manquant. Crée l'archive bzip2 : "
        "tar cjf docs.tar.bz2 rapport.txt config.yaml notes.txt",
        ko="docs.tar.bz2 파일이 없습니다. bzip2 아카이브를 생성하세요: "
        "tar cjf docs.tar.bz2 rapport.txt config.yaml notes.txt",
    )
    assert tarfile.is_tarfile(f), message(
        en="docs.tar.bz2 is not a valid tar archive.",
        fr="docs.tar.bz2 n'est pas une archive tar valide.",
        ko="docs.tar.bz2 파일은 유효한 tar 아카이브가 아닙니다.",
    )
    # bzip2 commence par les octets magiques « BZh ».
    with open(f, "rb") as fh:
        assert fh.read(3) == b"BZh", message(
            en="docs.tar.bz2 is not bzip2-compressed: use the j option (tar cjf).",
            fr="docs.tar.bz2 n'est pas compressé en bzip2 : utilise l'option j (tar cjf).",
            ko="docs.tar.bz2 파일이 bzip2로 압축되지 않았습니다. j 옵션을 사용하세요(tar cjf).",
        )
    assert _members("docs.tar.bz2") == set(SOURCES), message(
        en=f"docs.tar.bz2 must contain exactly {set(SOURCES)}, "
        f"found {_members('docs.tar.bz2')}.",
        fr=f"docs.tar.bz2 doit contenir exactement {set(SOURCES)}, "
        f"trouvé {_members('docs.tar.bz2')}.",
        ko=f"docs.tar.bz2에는 정확히 {set(SOURCES)} 항목이 포함되어야 합니다"
        f"(실제 항목: {_members('docs.tar.bz2')}).",
    )
