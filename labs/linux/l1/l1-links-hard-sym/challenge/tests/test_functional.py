"""test_functional.py — l1-links-hard-sym

Prouve l'ÉTAT du système de fichiers : inode partagé (lien physique), compteur
de liens, et cible réelle du lien symbolique (readlink). Impossible à tromper :
un simple `cp` échoue le test d'inode, un fichier régulier échoue islink().

Point de départ : `original.txt`, copié par `dsoxlab run`.
"""
from __future__ import annotations

import os
import pathlib

from conftest import message

WORK = pathlib.Path(".")
SOURCE = WORK / "original.txt"


def test_hard_link_shares_inode() -> None:
    """copie-dure.txt = lien physique : MÊME inode que original.txt (pas une copie)."""
    hard = WORK / "copie-dure.txt"
    assert hard.exists(), message(
        en="copie-dure.txt is missing. Create a hard link: ln original.txt copie-dure.txt",
        fr="copie-dure.txt manquant. Crée un lien physique : ln original.txt copie-dure.txt",
        ko="copie-dure.txt 파일이 없습니다. 하드 링크를 생성하세요: ln original.txt copie-dure.txt",
    )
    assert not hard.is_symlink(), message(
        en="copie-dure.txt must be a HARD link (ln without -s), not a symbolic one.",
        fr="copie-dure.txt doit être un lien PHYSIQUE (ln sans -s), pas symbolique.",
        ko="copie-dure.txt 파일은 심볼릭 링크가 아니라 하드 링크(-s 없이 ln 사용)여야 합니다.",
    )
    assert hard.stat().st_ino == SOURCE.stat().st_ino, message(
        en="copie-dure.txt must share the inode of original.txt. "
        "A `cp` creates a new inode; use `ln` (without -s).",
        fr="copie-dure.txt doit partager l'inode de original.txt. "
        "Un `cp` crée un nouvel inode — utilise `ln` (sans -s).",
        ko="copie-dure.txt 파일은 original.txt와 같은 inode를 공유해야 합니다. "
        "`cp`는 새 inode를 생성하므로 `-s` 없이 `ln`을 사용하세요.",
    )


def test_original_link_count_is_two() -> None:
    """Le lien physique fait passer le compteur de liens de original.txt à 2."""
    n = SOURCE.stat().st_nlink
    assert n == 2, message(
        en=f"original.txt should have 2 hard links (itself + copie-dure.txt), "
        f"found {n}. Check that copie-dure.txt really is a hard link (ln, not cp).",
        fr=f"original.txt devrait avoir 2 liens physiques (lui-même + copie-dure.txt), "
        f"trouvé {n}. Vérifie que copie-dure.txt est bien un lien physique (ln, pas cp).",
        ko="original.txt의 하드 링크 수는 2(자기 자신 + copie-dure.txt)여야 하지만 "
        f"현재 {n}개입니다. copie-dure.txt가 cp 복사가 아니라 ln 하드 링크인지 확인하세요.",
    )


def test_symlink_to_file() -> None:
    """raccourci.txt = lien symbolique vers original.txt (pointe par chemin)."""
    link = WORK / "raccourci.txt"
    assert link.is_symlink(), message(
        en="raccourci.txt must be a symbolic link: ln -s original.txt raccourci.txt",
        fr="raccourci.txt doit être un lien symbolique : ln -s original.txt raccourci.txt",
        ko="raccourci.txt 파일은 심볼릭 링크여야 합니다: ln -s original.txt raccourci.txt",
    )
    target = os.readlink(link)
    assert pathlib.PurePath(target).name == "original.txt", message(
        en=f"raccourci.txt must point at original.txt, it points at {target!r}.",
        fr=f"raccourci.txt doit pointer vers original.txt, pointe vers {target!r}.",
        ko=f"raccourci.txt는 original.txt를 가리켜야 합니다(현재 대상: {target!r}).",
    )
    assert link.read_text(encoding="utf-8") == SOURCE.read_text(encoding="utf-8"), message(
        en="raccourci.txt must give access to the content of original.txt (a valid link).",
        fr="raccourci.txt doit donner accès au contenu de original.txt (lien valide).",
        ko="raccourci.txt를 통해 original.txt의 내용에 접근할 수 있어야 합니다(유효한 링크).",
    )


def test_symlink_to_directory() -> None:
    """lien-data = lien symbolique vers un répertoire data/."""
    data = WORK / "data"
    assert data.is_dir() and not data.is_symlink(), message(
        en="The data/ directory is missing. Create it: mkdir data",
        fr="Le répertoire data/ manque. Crée-le : mkdir data",
        ko="data/ 디렉터리가 없습니다. 먼저 생성하세요: mkdir data",
    )
    link = WORK / "lien-data"
    assert link.is_symlink(), message(
        en="lien-data must be a symbolic link to data/: ln -s data lien-data",
        fr="lien-data doit être un lien symbolique vers data/ : ln -s data lien-data",
        ko="lien-data는 data/ 디렉터리를 가리키는 심볼릭 링크여야 합니다: ln -s data lien-data",
    )
    assert link.resolve() == data.resolve(), message(
        en="lien-data must resolve to the data/ directory.",
        fr="lien-data doit résoudre vers le répertoire data/.",
        ko="lien-data가 data/ 디렉터리로 정상 해석되어야 합니다.",
    )
