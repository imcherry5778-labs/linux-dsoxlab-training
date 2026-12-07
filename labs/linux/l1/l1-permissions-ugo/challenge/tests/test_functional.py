"""test_functional.py — l1-permissions-ugo

Prouve l'ÉTAT : les bits de permission réels lus par stat(), pas la commande
tapée. On compare `st_mode & 0o777` à la valeur attendue pour chaque cible.

Point de départ : `secret.txt`, `deploy.sh`, `notes.txt` (copiés par
`dsoxlab run`, en 0644), à ajuster.
"""
from __future__ import annotations

import pathlib
import stat

from conftest import message

WORK = pathlib.Path(".")


def _mode(path: pathlib.Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_secret_is_private_600() -> None:
    """secret.txt = 0600 : lisible/écrivable par le seul propriétaire."""
    f = WORK / "secret.txt"
    assert f.exists(), message(
        en="secret.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
        fr="secret.txt introuvable — lance : dsoxlab run l1-permissions-ugo",
        ko="secret.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
    )
    assert _mode(f) == 0o600, message(
        en=f"secret.txt 권한은 0600 (rw-------)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 600 secret.txt",
        fr=f"secret.txt doit être en 0600 (rw-------), trouvé {oct(_mode(f))}. "
        "Utilise : chmod 600 secret.txt",
        ko=f"secret.txt 권한은 0600 (rw-------)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 600 secret.txt",
    )


def test_script_is_executable_750() -> None:
    """deploy.sh = 0750 : exécutable par le propriétaire et le groupe, rien pour les autres."""
    f = WORK / "deploy.sh"
    assert f.exists(), message(
        en="deploy.sh 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
        fr="deploy.sh introuvable — lance : dsoxlab run l1-permissions-ugo",
        ko="deploy.sh 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
    )
    assert _mode(f) == 0o750, message(
        en=f"deploy.sh 권한은 0750 (rwxr-x---)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 750 deploy.sh",
        fr=f"deploy.sh doit être en 0750 (rwxr-x---), trouvé {oct(_mode(f))}. "
        "Utilise : chmod 750 deploy.sh",
        ko=f"deploy.sh 권한은 0750 (rwxr-x---)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 750 deploy.sh",
    )


def test_notes_group_readable_640() -> None:
    """notes.txt = 0640 : le groupe lit, les autres non."""
    f = WORK / "notes.txt"
    assert f.exists(), message(
        en="notes.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
        fr="notes.txt introuvable — lance : dsoxlab run l1-permissions-ugo",
        ko="notes.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-permissions-ugo",
    )
    assert _mode(f) == 0o640, message(
        en=f"notes.txt 권한은 0640 (rw-r-----)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 640 notes.txt",
        fr=f"notes.txt doit être en 0640 (rw-r-----), trouvé {oct(_mode(f))}. "
        "Utilise : chmod 640 notes.txt",
        ko=f"notes.txt 권한은 0640 (rw-r-----)이어야 하지만 현재 {oct(_mode(f))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 640 notes.txt",
    )


def test_private_dir_700() -> None:
    """prive/ = répertoire en 0700 : traversable et listable par le seul propriétaire."""
    d = WORK / "prive"
    assert d.exists() and d.is_dir(), message(
        en="prive/ 디렉터리가 없습니다. 다음 명령으로 생성하세요: mkdir prive",
        fr="Le répertoire prive/ manque. Crée-le : mkdir prive",
        ko="prive/ 디렉터리가 없습니다. 다음 명령으로 생성하세요: mkdir prive",
    )
    assert _mode(d) == 0o700, message(
        en=f"prive/ 권한은 0700 (rwx------)이어야 하지만 현재 {oct(_mode(d))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 700 prive",
        fr=f"prive/ doit être en 0700 (rwx------), trouvé {oct(_mode(d))}. "
        "Utilise : chmod 700 prive",
        ko=f"prive/ 권한은 0700 (rwx------)이어야 하지만 현재 {oct(_mode(d))} 상태입니다. "
        "다음 명령을 사용하세요: chmod 700 prive",
    )
