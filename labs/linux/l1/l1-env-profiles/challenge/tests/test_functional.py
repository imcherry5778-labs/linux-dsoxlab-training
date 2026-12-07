"""test_functional.py — l1-env-profiles

Prouve l'ÉTAT de l'environnement obtenu en SOURÇANT env.sh dans un sous-shell :
on lit les variables réellement définies, on vérifie que PATH est bien préfixé,
et qu'un processus enfant hérite des variables (donc qu'elles sont exportées).

Point de départ : répertoire de travail vide. L'apprenant écrit `env.sh`.
On ne touche jamais au vrai profil de l'utilisateur.
"""
from __future__ import annotations

import os
import pathlib
import subprocess

from conftest import message

WORK = pathlib.Path(".")
ENV = WORK / "env.sh"
SEP = "\x1f"


def _source_and_read(expr: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", f"source env.sh; {expr}"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def test_env_file_exists() -> None:
    assert ENV.exists(), message(
        en="env.sh is missing. Create it in challenge/work/.",
        fr="env.sh manquant. Crée-le dans challenge/work/.",
        ko="env.sh 파일이 없습니다. challenge/work/ 디렉터리에 파일을 작성하세요.",
    )


def test_variables_after_source() -> None:
    """Après source : PROJET=dsoxlab, EDITOR=vim, GREETING réutilise PROJET."""
    res = _source_and_read(
        f'printf "%s{SEP}%s{SEP}%s" "$PROJET" "$EDITOR" "$GREETING"'
    )
    projet, editor, greeting = res.stdout.split(SEP)
    assert projet == "dsoxlab", message(
        en=f"PROJET must be 'dsoxlab', got {projet!r}.",
        fr=f"PROJET doit valoir 'dsoxlab', obtenu {projet!r}.",
        ko=f"PROJET 값은 'dsoxlab'이어야 합니다(실제 값: {projet!r}).",
    )
    assert editor == "vim", message(
        en=f"EDITOR must be 'vim', got {editor!r}.",
        fr=f"EDITOR doit valoir 'vim', obtenu {editor!r}.",
        ko=f"EDITOR 값은 'vim'이어야 합니다(실제 값: {editor!r}).",
    )
    assert greeting == "Bienvenue sur dsoxlab", message(
        en="GREETING must reuse $PROJET: GREETING=\"Bienvenue sur $PROJET\". "
        f"Got {greeting!r}.",
        fr="GREETING doit réutiliser $PROJET : GREETING=\"Bienvenue sur $PROJET\". "
        f"Obtenu {greeting!r}.",
        ko='GREETING은 $PROJET을 재사용해야 합니다: GREETING="Bienvenue sur $PROJET" '
        f"(실제 값: {greeting!r}).",
    )


def test_path_prepended_with_bin() -> None:
    """PATH commence par <workdir>/bin (préfixe, pas suffixe)."""
    res = _source_and_read('printf "%s" "${PATH%%:*}"')
    first = res.stdout
    expected = os.path.join(os.getcwd(), "bin")
    assert first == expected, message(
        en=f"The 1st entry of PATH must be {expected!r} ($PWD/bin prefix), "
        f"got {first!r}. Use: export PATH=\"$PWD/bin:$PATH\".",
        fr=f"La 1re entrée de PATH doit être {expected!r} (préfixe $PWD/bin), "
        f"obtenu {first!r}. Utilise : export PATH=\"$PWD/bin:$PATH\".",
        ko=f"PATH의 첫 번째 항목은 {expected!r}($PWD/bin 접두사)여야 합니다"
        f'(실제 값: {first!r}). export PATH="$PWD/bin:$PATH" 형식을 사용하세요.',
    )


def test_variables_are_exported() -> None:
    """Un processus enfant hérite de PROJET : la variable est bien exportée."""
    res = _source_and_read('bash -c \'printf "%s" "$PROJET"\'')
    assert res.stdout == "dsoxlab", message(
        en="PROJET must be EXPORTed for a child process to see it "
        "(export PROJET=…, not just PROJET=…). "
        f"The child saw {res.stdout!r}.",
        fr="PROJET doit être EXPORTé pour qu'un processus enfant le voie "
        "(export PROJET=..., pas seulement PROJET=...). "
        f"L'enfant a vu {res.stdout!r}.",
        ko="자식 프로세스가 PROJET을 볼 수 있도록 반드시 export해야 합니다"
        "(단순 대입 PROJET=...가 아니라 export PROJET=... 사용). "
        f"자식 프로세스에서 읽은 값: {res.stdout!r}.",
    )
