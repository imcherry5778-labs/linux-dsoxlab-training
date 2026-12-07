"""test_functional.py — l1-discover-linux-map (refonte : exploration réelle)

Avant : l'apprenant écrivait de la prose « avec ses mots », impossible à
valider. Après : il EXPLORE sa machine et capture des faits réels, comparés à
l'état du système (kernel, ID de distribution, fichiers réellement présents
dans /etc et /var/log). Comprendre les concepts reste l'objet du cours et du
quiz ; le lab, lui, prouve que l'apprenant a réellement exploré son système.
"""
from __future__ import annotations

import pathlib
import platform
import re

from conftest import message

WORK = pathlib.Path(".")
ANSWER_FILE = WORK / "notions.md"
PLACEHOLDER = "<value>"


def _read() -> str:
    assert ANSWER_FILE.exists(), message(
        en="notions.md cannot be found. Run: dsoxlab run l1-discover-linux-map",
        fr="notions.md introuvable — lance : dsoxlab run l1-discover-linux-map",
        ko="notions.md 파일을 찾을 수 없습니다. 먼저 다음 명령을 실행하세요: dsoxlab run l1-discover-linux-map",
    )
    return ANSWER_FILE.read_text(encoding="utf-8")


def _field(text: str, key: str) -> str:
    m = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _real_distro_id() -> str:
    """Lit l'ID réel dans /etc/os-release (ex. 'debian', 'ubuntu', 'almalinux')."""
    osr = pathlib.Path("/etc/os-release")
    if not osr.exists():
        return ""
    for line in osr.read_text(encoding="utf-8").splitlines():
        if line.startswith("ID="):
            return line.split("=", 1)[1].strip().strip('"').lower()
    return ""


# ── Présence & complétude ─────────────────────────────────────────────────────

def test_no_placeholder() -> None:
    assert PLACEHOLDER not in _read(), message(
        en=f"The file still contains '{PLACEHOLDER}'. Fill in the 4 fields "
        "with your machine's real facts.",
        fr=f"Le fichier contient encore '{PLACEHOLDER}'. Renseigne les 4 champs "
        "avec les faits réels de ta machine.",
        ko=f"파일에 '{PLACEHOLDER}' 플레이스홀더가 남아 있습니다. "
        "4개 필드를 머신의 실제 정보로 채워 주세요.",
    )


# ── Validation contre l'état RÉEL du système ──────────────────────────────────

def test_kernel_matches_real() -> None:
    """KERNEL doit être la version réelle du noyau (`uname -r`)."""
    value = _field(_read(), "KERNEL")
    real = platform.release()
    assert value, message(
        en="KERNEL field empty. Run: uname -r",
        fr="Champ KERNEL vide. Lance : uname -r",
        ko="KERNEL 필드가 비어 있습니다. 다음 명령을 실행해 확인하세요: uname -r",
    )
    assert value == real, message(
        en=f"KERNEL is '{value}' but your real kernel is '{real}'. "
        "Run `uname -r` and paste the exact output.",
        fr=f"KERNEL vaut '{value}' mais ton noyau réel est '{real}'. "
        "Lance `uname -r` et colle la sortie exacte.",
        ko=f"입력된 KERNEL 값('{value}')이 실제 커널 버전('{real}')과 일치하지 않습니다. "
        "`uname -r`을 실행해 나온 출력값을 정확히 붙여 넣으세요.",
    )


def test_distro_id_matches_real() -> None:
    """DISTRO_ID doit être l'ID réel de /etc/os-release."""
    value = _field(_read(), "DISTRO_ID").lower()
    real = _real_distro_id()
    assert value, message(
        en="DISTRO_ID field empty. Run: grep '^ID=' /etc/os-release "
        "(or: . /etc/os-release ; echo $ID)",
        fr="Champ DISTRO_ID vide. Lance : grep '^ID=' /etc/os-release "
        "(ou : . /etc/os-release ; echo $ID)",
        ko="DISTRO_ID 필드가 비어 있습니다. 다음 명령을 실행해 확인하세요: grep '^ID=' /etc/os-release "
        "(또는: . /etc/os-release ; echo $ID)",
    )
    assert real, message(
        en="/etc/os-release cannot be read on this machine (a rare case).",
        fr="/etc/os-release illisible sur cette machine (cas rare).",
        ko="이 머신에서 /etc/os-release 파일을 읽을 수 없습니다(드문 경우입니다).",
    )
    assert value == real, message(
        en=f"DISTRO_ID is '{value}' but the real ID is '{real}'. "
        "Take the ID= line from /etc/os-release.",
        fr=f"DISTRO_ID vaut '{value}' mais l'ID réel est '{real}'. "
        "Relève la ligne ID= de /etc/os-release.",
        ko=f"입력된 DISTRO_ID 값('{value}')이 실제 식별자('{real}')와 일치하지 않습니다. "
        "/etc/os-release의 ID= 줄에서 값을 확인하세요.",
    )


def test_etc_file_really_exists() -> None:
    """ETC_FILE doit nommer un fichier réellement présent dans /etc."""
    value = _field(_read(), "ETC_FILE")
    assert value, message(
        en="ETC_FILE field empty. Run: ls /etc, then name a file.",
        fr="Champ ETC_FILE vide. Lance : ls /etc — puis cite un fichier.",
        ko="ETC_FILE 필드가 비어 있습니다. `ls /etc`를 실행해 파일 이름 하나를 입력하세요.",
    )
    name = value.split("/")[-1]
    target = pathlib.Path("/etc") / name
    assert target.is_file(), message(
        en=f"/etc/{name} does not exist as a file on your machine. "
        "Run `ls /etc` and name a file that is ACTUALLY there (e.g. fstab, hostname).",
        fr=f"/etc/{name} n'existe pas comme fichier sur ta machine. "
        "Lance `ls /etc` et cite un fichier RÉELLEMENT présent (ex. fstab, hostname).",
        ko=f"이 머신에 /etc/{name} 파일이 존재하지 않습니다. "
        "`ls /etc`를 실행해 실제로 존재하는 파일(예: fstab, hostname)을 입력하세요.",
    )


def test_log_file_really_exists() -> None:
    """LOG_FILE doit nommer un fichier réellement présent dans /var/log."""
    value = _field(_read(), "LOG_FILE")
    assert value, message(
        en="LOG_FILE field empty. Run: ls /var/log, then name a file.",
        fr="Champ LOG_FILE vide. Lance : ls /var/log — puis cite un fichier.",
        ko="LOG_FILE 필드가 비어 있습니다. `ls /var/log`를 실행해 파일 이름 하나를 입력하세요.",
    )
    name = value.split("/")[-1]
    target = pathlib.Path("/var/log") / name
    assert target.exists(), message(
        en=f"/var/log/{name} does not exist on your machine. Run `ls /var/log` and "
        "name a file that is actually there (e.g. syslog, messages, dmesg).",
        fr=f"/var/log/{name} n'existe pas sur ta machine. Lance `ls /var/log` et "
        "cite un fichier réellement présent (ex. syslog, messages, dmesg).",
        ko=f"이 머신에 /var/log/{name} 경로가 존재하지 않습니다. `ls /var/log`를 실행해 "
        "실제로 존재하는 파일(예: syslog, messages, dmesg)을 입력하세요.",
    )
