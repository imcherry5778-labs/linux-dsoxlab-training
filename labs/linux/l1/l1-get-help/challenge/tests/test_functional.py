"""test_functional.py — l1-get-help (refonte : trouver via l'aide, puis FAIRE)

Avant : l'apprenant écrivait le nom d'une commande trouvée — jamais exécutée.
Après : il utilise `man`/`--help`/`apropos` pour trouver le bon outil, puis
l'UTILISE pour produire un résultat. Le test compare les artefacts produits au
contenu réel de la source : trouver le bon outil ET s'en servir correctement.

Point de départ : `donnees.txt` (5 lignes de log, dont 2 « ERROR »), copié par
`dsoxlab run`. Attendu, produit par l'apprenant dans challenge/work/ :
  - fin.txt      : les 3 DERNIÈRES lignes de donnees.txt   (tail)
  - compte.txt   : le NOMBRE de lignes de donnees.txt       (wc -l)
  - erreurs.txt  : uniquement les lignes contenant ERROR    (grep)
"""
from __future__ import annotations

import pathlib
import re

from conftest import message

WORK = pathlib.Path(".")
SOURCE = WORK / "donnees.txt"


def _source_lines() -> list[str]:
    assert SOURCE.exists(), message(
        en="donnees.txt cannot be found. Run: dsoxlab run l1-get-help",
        fr="donnees.txt introuvable — lance : dsoxlab run l1-get-help",
        ko="donnees.txt 파일을 찾을 수 없습니다. 먼저 다음 명령을 실행하세요: dsoxlab run l1-get-help",
    )
    return [ln for ln in SOURCE.read_text(encoding="utf-8").splitlines() if ln]


# ── Point de départ ───────────────────────────────────────────────────────────

# ── tail : les 3 dernières lignes ─────────────────────────────────────────────

def test_fin_is_last_three_lines() -> None:
    """fin.txt doit contenir exactement les 3 dernières lignes de donnees.txt."""
    fin = WORK / "fin.txt"
    assert fin.exists(), message(
        en="fin.txt is missing. Find the command for the last lines (apropos last / "
        "man tail), then: tail -n 3 donnees.txt > fin.txt",
        fr="fin.txt manquant. Trouve la commande des dernières lignes (apropos last / "
        "man tail), puis : tail -n 3 donnees.txt > fin.txt",
        ko="fin.txt 파일이 없습니다. 마지막 줄을 출력하는 명령어를 찾은 뒤(apropos last / "
        "man tail) 다음을 실행하세요: tail -n 3 donnees.txt > fin.txt",
    )
    got = [ln for ln in fin.read_text(encoding="utf-8").splitlines() if ln]
    expected = _source_lines()[-3:]
    assert got == expected, message(
        en=f"fin.txt does not contain the 3 expected last lines.\n"
        f"Expected: {expected}\nGot: {got}\n"
        "Use: tail -n 3 donnees.txt > fin.txt",
        fr=f"fin.txt ne contient pas les 3 dernières lignes attendues.\n"
        f"Attendu : {expected}\nObtenu : {got}\n"
        "Utilise : tail -n 3 donnees.txt > fin.txt",
        ko="fin.txt에 기대하는 마지막 3줄이 들어 있지 않습니다.\n"
        f"기대값: {expected}\n실제값: {got}\n"
        "사용 명령: tail -n 3 donnees.txt > fin.txt",
    )


# ── wc : le nombre de lignes ──────────────────────────────────────────────────

def test_compte_is_line_count() -> None:
    """compte.txt doit contenir le nombre de lignes de donnees.txt."""
    compte = WORK / "compte.txt"
    assert compte.exists(), message(
        en="compte.txt is missing. Find the command that counts lines "
        "(man wc), then: wc -l donnees.txt > compte.txt",
        fr="compte.txt manquant. Trouve la commande qui compte les lignes "
        "(man wc), puis : wc -l donnees.txt > compte.txt",
        ko="compte.txt 파일이 없습니다. 줄 수를 세는 명령어를 찾은 뒤"
        "(man wc) 다음을 실행하세요: wc -l donnees.txt > compte.txt",
    )
    m = re.search(r"\d+", compte.read_text(encoding="utf-8"))
    assert m, message(
        en="compte.txt contains no number. Use: wc -l donnees.txt > compte.txt",
        fr="compte.txt ne contient aucun nombre. Utilise : wc -l donnees.txt > compte.txt",
        ko="compte.txt에 숫자가 없습니다. 다음 명령을 사용하세요: wc -l donnees.txt > compte.txt",
    )
    assert int(m.group()) == len(_source_lines()), message(
        en=f"compte.txt says {m.group()} but donnees.txt has "
        f"{len(_source_lines())} lines. Use: wc -l donnees.txt > compte.txt",
        fr=f"compte.txt indique {m.group()} mais donnees.txt a "
        f"{len(_source_lines())} lignes. Utilise : wc -l donnees.txt > compte.txt",
        ko=f"compte.txt에 기록된 값({m.group()})이 donnees.txt의 실제 줄 수"
        f"({len(_source_lines())}줄)와 다릅니다. 다음 명령을 사용하세요: wc -l donnees.txt > compte.txt",
    )


# ── grep : uniquement les lignes ERROR ────────────────────────────────────────

def test_erreurs_are_error_lines() -> None:
    """erreurs.txt doit contenir uniquement les lignes ERROR de donnees.txt."""
    err = WORK / "erreurs.txt"
    assert err.exists(), message(
        en="erreurs.txt is missing. Find the command that filters a pattern "
        "(apropos pattern / man grep), then: grep ERROR donnees.txt > erreurs.txt",
        fr="erreurs.txt manquant. Trouve la commande qui filtre un motif "
        "(apropos pattern / man grep), puis : grep ERROR donnees.txt > erreurs.txt",
        ko="erreurs.txt 파일이 없습니다. 패턴을 필터링하는 명령어를 찾은 뒤"
        "(apropos pattern / man grep) 다음을 실행하세요: grep ERROR donnees.txt > erreurs.txt",
    )
    got = [ln for ln in err.read_text(encoding="utf-8").splitlines() if ln]
    expected = [ln for ln in _source_lines() if "ERROR" in ln]
    assert got == expected, message(
        en=f"erreurs.txt does not match the expected ERROR lines.\n"
        f"Expected: {expected}\nGot: {got}\n"
        "Use: grep ERROR donnees.txt > erreurs.txt",
        fr=f"erreurs.txt ne correspond pas aux lignes ERROR attendues.\n"
        f"Attendu : {expected}\nObtenu : {got}\n"
        "Utilise : grep ERROR donnees.txt > erreurs.txt",
        ko="erreurs.txt가 기대하는 ERROR 줄과 일치하지 않습니다.\n"
        f"기대값: {expected}\n실제값: {got}\n"
        "사용 명령: grep ERROR donnees.txt > erreurs.txt",
    )
