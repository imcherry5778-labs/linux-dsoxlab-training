"""test_functional.py : l1-first-terminal, validation de l'état réel

Principe : un lab prouve un état, il ne fait pas confiance au texte saisi.
Ce lab tourne en runtime shell, donc sur la machine de l'apprenant. Chaque
champ de premiers-pas.txt est comparé à la VALEUR RÉELLE du système
(`getpass.getuser()`, `socket.gethostname()`, `Path.home()`, l'horloge). Un
apprenant qui invente une valeur au lieu de lancer la commande échoue.
"""
from __future__ import annotations

import datetime
import getpass
import pathlib
import re
import socket

from conftest import message

WORK = pathlib.Path(".")
ANSWER_FILE = WORK / "premiers-pas.txt"
PLACEHOLDER = "<value>"
#: Une ligne de l'en-tête fourni. Elle ne survit QUE si le fichier a été
#: édité : une redirection « > » le recrée de zéro et l'emporte.
SENTINELLE_EN_TETE = "N'efface pas ces lignes d'en-tête"


def _read() -> str:
    assert ANSWER_FILE.exists(), message(
        en="premiers-pas.txt cannot be found. Run this first: "
        "dsoxlab run l1-first-terminal",
        fr="premiers-pas.txt introuvable. Lance d'abord : "
        "dsoxlab run l1-first-terminal",
        ko="premiers-pas.txt 파일을 찾을 수 없습니다. 먼저 다음 명령을 실행하세요: "
        "dsoxlab run l1-first-terminal",
    )
    return ANSWER_FILE.read_text(encoding="utf-8")


def _field(text: str, key: str) -> str:
    """Retourne la valeur de la ligne `KEY: valeur`, ou '' si absente."""
    m = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, re.MULTILINE)
    return m.group(1).strip() if m else ""


# ── Présence & complétude ─────────────────────────────────────────────────────

def test_no_placeholder() -> None:
    """Tous les placeholders <value> doivent être remplacés."""
    assert PLACEHOLDER not in _read(), message(
        en=f"The file still contains '{PLACEHOLDER}'. Fill in the 4 fields "
        "with the commands' real output.",
        fr=f"Le fichier contient encore '{PLACEHOLDER}'. Renseigne les 4 champs "
        "avec la sortie réelle des commandes.",
        ko=f"파일에 '{PLACEHOLDER}' 플레이스홀더가 남아 있습니다. "
        "4개 필드를 명령어의 실제 출력값으로 채워 주세요.",
    )


def test_le_fichier_a_ete_edite_et_non_recree() -> None:
    """L'en-tête fourni doit avoir survécu : on ÉDITE, on ne recrée pas.

    C'est la contrainte que l'énoncé annonce. Sans ce test, elle était fausse :
    recréer le fichier avec « > » donnait 100/100, et une contrainte annoncée
    que rien ne tient apprend à ignorer les contraintes.
    """
    contenu = _read()
    # Les DEUX moitiés de ce que le nom annonce. Le test ne gardait que la
    # seconde, « non recréé », qui est vraie avant tout travail puisque le
    # fichier de départ porte sa sentinelle : il rendait donc 1 point sur 6 à
    # un apprenant qui n'avait rien fait, et le validateur du catalogue le
    # refuse à juste titre (« un test vert sur l'état de départ n'est pas un
    # test, c'est une hypothèse du setup »). Exiger aussi que le fichier ait
    # été ÉDITÉ le rend faux au départ, vrai à l'arrivée, et toujours faux si
    # le fichier a été recréé.
    assert PLACEHOLDER not in contenu, message(
        en="The file has not been edited yet: the four fields still hold "
        f"'{PLACEHOLDER}'.",
        fr="Le fichier n'a pas encore été édité : les quatre champs portent "
        f"toujours '{PLACEHOLDER}'.",
        ko="파일이 아직 편집되지 않았습니다. 네 개 필드에 여전히 "
        f"'{PLACEHOLDER}' 값이 남아 있습니다.",
    )
    assert SENTINELLE_EN_TETE in contenu, message(
        en="The provided header is gone from premiers-pas.txt. It only "
        "disappears when the file is RECREATED, typically with a `>` "
        "redirection, which wipes everything in it. Open the file in an editor "
        "(nano, vim) and change the four values in place: `dsoxlab reset "
        "l1-first-terminal` gives you the starting file back.",
        fr="L'en-tête fourni a disparu de premiers-pas.txt. Il ne disparaît que "
        "si le fichier a été RECRÉÉ, typiquement avec une redirection « > », "
        "qui en efface tout le contenu. Ouvre le fichier dans un éditeur "
        "(nano, vim) et change les quatre valeurs sur place : `dsoxlab reset "
        "l1-first-terminal` te rend le fichier de départ.",
        ko="premiers-pas.txt에서 기본 제공 헤더가 사라졌습니다. 보통 `>` "
        "리다이렉션처럼 파일을 새로 덮어써서 생성한 경우 기존 내용이 모두 "
        "지워지며 이 문제가 발생합니다. 편집기(nano, vim)로 파일을 열어 "
        "네 가지 값을 직접 수정하세요. `dsoxlab reset l1-first-terminal` "
        "명령으로 초기 파일을 복구할 수 있습니다.",
    )


# ── Validation contre l'état RÉEL du système ──────────────────────────────────

def test_user_matches_real() -> None:
    """USER doit être ton utilisateur réel (sortie de `whoami`)."""
    value = _field(_read(), "USER")
    real = getpass.getuser()
    assert value, message(
        en="USER field empty. Run: whoami, then report the output.",
        fr="Champ USER vide. Lance `whoami`, puis reporte la sortie.",
        ko="USER 필드가 비어 있습니다. `whoami` 명령을 실행한 뒤 출력값을 입력하세요.",
    )
    assert value == real, message(
        en=f"USER is '{value}' but your real user is '{real}'. "
        "Do not guess: run `whoami` and paste the real output.",
        fr=f"USER vaut '{value}' mais ton utilisateur réel est '{real}'. "
        "Ne devine pas : lance `whoami` et colle la vraie sortie.",
        ko=f"입력된 USER 값('{value}')이 실제 사용자('{real}')와 일치하지 "
        "않습니다. 추측하지 말고 `whoami`를 실행해 나온 실제 출력값을 입력하세요.",
    )


def test_machine_matches_real() -> None:
    """MACHINE doit être le nom réel de la machine (sortie de `hostname`)."""
    value = _field(_read(), "MACHINE")
    real = socket.gethostname()
    real_short = real.split(".")[0]
    assert value, message(
        en="MACHINE field empty. Run: hostname, then report the output.",
        fr="Champ MACHINE vide. Lance `hostname`, puis reporte la sortie.",
        ko="MACHINE 필드가 비어 있습니다. `hostname` 명령을 실행한 뒤 출력값을 입력하세요.",
    )
    assert value in (real, real_short), message(
        en=f"MACHINE is '{value}' but the real name is '{real}'. "
        "Run `hostname` and paste the real output.",
        fr=f"MACHINE vaut '{value}' mais le nom réel est '{real}'. "
        "Lance `hostname` et colle la vraie sortie.",
        ko=f"입력된 MACHINE 값('{value}')이 실제 머신 이름('{real}')과 "
        "일치하지 않습니다. `hostname`을 실행해 나온 실제 출력값을 입력하세요.",
    )


def test_home_matches_real() -> None:
    """HOME doit être ton répertoire personnel réel (`echo $HOME`)."""
    value = _field(_read(), "HOME")
    real = str(pathlib.Path.home())
    assert value, message(
        en="HOME field empty. Run: echo $HOME, then report the output.",
        fr="Champ HOME vide. Lance `echo $HOME`, puis reporte la sortie.",
        ko="HOME 필드가 비어 있습니다. `echo $HOME` 명령을 실행한 뒤 출력값을 입력하세요.",
    )
    assert value.rstrip("/") == real.rstrip("/"), message(
        en=f"HOME is '{value}' but your real home is '{real}'. "
        "Run `echo $HOME` and paste the real output.",
        fr=f"HOME vaut '{value}' mais ton home réel est '{real}'. "
        "Lance `echo $HOME` et colle la vraie sortie.",
        ko=f"입력된 HOME 값('{value}')이 실제 홈 디렉터리('{real}')와 "
        "일치하지 않습니다. `echo $HOME`을 실행해 나온 실제 출력값을 입력하세요.",
    )


def test_date_is_real() -> None:
    """DATE doit être une vraie sortie de `date` (contient l'année courante)."""
    value = _field(_read(), "DATE")
    # `date.today()` lit l'horloge locale sans fuseau explicite ; on veut
    # l'année telle que la machine du lab la voit, donc son heure locale
    # assumée, pas une conversion implicite.
    year = str(datetime.datetime.now().astimezone().year)
    assert value, message(
        en="DATE field empty. Run: date, then report the output.",
        fr="Champ DATE vide. Lance `date`, puis reporte la sortie.",
        ko="DATE 필드가 비어 있습니다. `date` 명령을 실행한 뒤 출력값을 입력하세요.",
    )
    assert year in value, message(
        en=f"DATE ('{value}') does not contain the current year ({year}). "
        "Run `date` now and paste the fresh output; do not copy "
        "an example date.",
        fr=f"DATE ('{value}') ne contient pas l'année courante ({year}). "
        "Lance `date` maintenant et colle la sortie fraîche, ne recopie pas "
        "une date d'exemple.",
        ko=f"입력된 DATE 값('{value}')에 현재 연도({year})가 포함되어 있지 "
        "않습니다. 지금 `date` 명령을 실행해 나온 최신 출력값을 붙여 넣으세요. "
        "예시 날짜를 그대로 복사하면 안 됩니다.",
    )


# ── Structure ─────────────────────────────────────────────────────────────────
