"""test_functional.py — l1-linux-filesystem (refonte : localiser le réel)

Avant : l'apprenant décrivait « le rôle de /etc » en prose et rangeait des
fichiers fictifs — jamais vérifié contre un système. Après : il LOCALISE de
vrais éléments sur sa machine en s'appuyant sur la FHS, et chaque chemin donné
doit exister réellement à l'endroit attendu. Comprendre la FHS reste l'objet du
cours ; le lab prouve que l'apprenant sait s'y retrouver sur un vrai système.
"""
from __future__ import annotations

import pathlib
import re

from conftest import message

WORK = pathlib.Path(".")
ANSWER_FILE = WORK / "fhs.txt"
PLACEHOLDER = "<value>"


def _read() -> str:
    assert ANSWER_FILE.exists(), message(
        en="fhs.txt cannot be found. Run: dsoxlab run l1-linux-filesystem",
        fr="fhs.txt introuvable — lance : dsoxlab run l1-linux-filesystem",
        ko="fhs.txt 파일을 찾을 수 없습니다. 다음 명령을 먼저 실행하세요: dsoxlab run l1-linux-filesystem",
    )
    return ANSWER_FILE.read_text(encoding="utf-8")


def _field(text: str, key: str) -> str:
    m = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, re.MULTILINE)
    return m.group(1).strip() if m else ""


# ── Présence & complétude ─────────────────────────────────────────────────────

def test_no_placeholder() -> None:
    assert PLACEHOLDER not in _read(), message(
        en=f"The file still contains '{PLACEHOLDER}'. Fill in the 4 paths "
        "with your machine's real locations.",
        fr=f"Le fichier contient encore '{PLACEHOLDER}'. Renseigne les 4 chemins "
        "avec les vrais emplacements de ta machine.",
        ko=f"파일에 '{PLACEHOLDER}' 플레이스홀더가 남아 있습니다. "
        "4개 경로를 현재 머신의 실제 위치로 채워 주세요.",
    )


# ── Validation : chaque chemin doit exister RÉELLEMENT au bon endroit FHS ──────

def test_ls_path_is_real() -> None:
    """LS_PATH doit être le chemin absolu réel de `ls` (via `which ls`)."""
    value = _field(_read(), "LS_PATH")
    assert value, message(
        en="LS_PATH field empty. Run: which ls",
        fr="Champ LS_PATH vide. Lance : which ls",
        ko="LS_PATH 필드가 비어 있습니다. which ls 명령을 실행해 확인하세요.",
    )
    p = pathlib.Path(value)
    assert p.is_absolute(), message(
        en=f"LS_PATH must be an absolute path (seen: '{value}').",
        fr=f"LS_PATH doit être un chemin absolu (vu : '{value}').",
        ko=f"LS_PATH는 절대 경로여야 합니다(입력값: '{value}').",
    )
    assert p.exists(), message(
        en=f"{value} does not exist. Run `which ls` and paste the exact path.",
        fr=f"{value} n'existe pas. Lance `which ls` et colle le chemin exact.",
        ko=f"경로가 존재하지 않습니다: {value}. `which ls`를 실행해 정확한 경로를 붙여 넣으세요.",
    )
    assert p.name == "ls", message(
        en=f"LS_PATH must point at the ls command (seen: '{p.name}').",
        fr=f"LS_PATH doit pointer la commande ls (vu : '{p.name}').",
        ko=f"LS_PATH는 ls 명령어를 가리켜야 합니다(확인된 이름: '{p.name}').",
    )
    assert "bin" in p.parts, message(
        en="Executable binaries live in a bin directory (FHS). "
        f"Seen: {value}",
        fr="Les binaires exécutables vivent dans un répertoire bin (FHS). "
        f"Vu : {value}",
        ko="실행 바이너리는 bin 디렉터리에 위치합니다(FHS). "
        f"입력값: {value}",
    )


def test_user_db_is_real() -> None:
    """USER_DB doit être le fichier réel des comptes : /etc/passwd."""
    value = _field(_read(), "USER_DB").rstrip("/")
    assert value, message(
        en="USER_DB field empty. The user account file lives in /etc.",
        fr="Champ USER_DB vide. Le fichier des comptes utilisateurs vit dans /etc.",
        ko="USER_DB 필드가 비어 있습니다. 사용자 계정 파일은 /etc 아래에 있습니다.",
    )
    assert value == "/etc/passwd", message(
        en=f"USER_DB is '{value}'. The local account database is /etc/passwd (FHS: "
        "system configuration lives in /etc).",
        fr=f"USER_DB vaut '{value}' — la base des comptes locaux est /etc/passwd (FHS : "
        "la configuration système est dans /etc).",
        ko=f"입력된 USER_DB 값('{value}')이 올바르지 않습니다. 로컬 계정 데이터베이스는 "
        "/etc/passwd입니다(FHS: 시스템 설정은 /etc에 위치).",
    )
    assert pathlib.Path("/etc/passwd").exists(), message(
        en="/etc/passwd missing (a very rare case).",
        fr="/etc/passwd absent (cas très rare).",
        ko="/etc/passwd 파일이 없습니다(매우 드문 경우입니다).",
    )


def test_log_dir_is_real() -> None:
    """LOG_DIR doit être le répertoire réel des journaux système : /var/log."""
    value = _field(_read(), "LOG_DIR").rstrip("/")
    assert value, message(
        en="LOG_DIR field empty. System logs live in /var.",
        fr="Champ LOG_DIR vide. Les journaux système vivent dans /var.",
        ko="LOG_DIR 필드가 비어 있습니다. 시스템 로그는 /var 아래에 있습니다.",
    )
    assert value == "/var/log", message(
        en=f"LOG_DIR is '{value}'. System logs live in /var/log (FHS: "
        "variable data under /var).",
        fr=f"LOG_DIR vaut '{value}' — les journaux système sont dans /var/log (FHS : "
        "données variables sous /var).",
        ko=f"입력된 LOG_DIR 값('{value}')이 올바르지 않습니다. 시스템 로그는 "
        "/var/log에 위치합니다(FHS: 가변 데이터는 /var 아래에 위치).",
    )
    assert pathlib.Path("/var/log").is_dir(), message(
        en="/var/log missing (a very rare case).",
        fr="/var/log absent (cas très rare).",
        ko="/var/log 디렉터리가 없습니다(매우 드문 경우입니다).",
    )


def test_home_parent_is_real() -> None:
    """HOME_PARENT doit être le répertoire réel parent des homes : /home."""
    value = _field(_read(), "HOME_PARENT").rstrip("/")
    assert value, message(
        en="HOME_PARENT field empty. Home directories live under /home.",
        fr="Champ HOME_PARENT vide. Les répertoires personnels vivent sous /home.",
        ko="HOME_PARENT 필드가 비어 있습니다. 홈 디렉터리는 /home 아래에 위치합니다.",
    )
    assert value == "/home", message(
        en=f"HOME_PARENT is '{value}'. Standard users' homes live "
        "under /home (FHS).",
        fr=f"HOME_PARENT vaut '{value}' — les homes des utilisateurs standard sont "
        "sous /home (FHS).",
        ko=f"입력된 HOME_PARENT 값('{value}')이 올바르지 않습니다. "
        "일반 사용자의 홈 디렉터리는 /home 아래에 위치합니다(FHS).",
    )
    assert pathlib.Path("/home").is_dir(), message(
        en="/home missing on this machine.",
        fr="/home absent sur cette machine.",
        ko="이 머신에 /home 디렉터리가 없습니다.",
    )
