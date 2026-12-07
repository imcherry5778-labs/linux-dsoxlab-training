"""Tests pytest+testinfra — l2-sudo-delegation.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : le drop-in existe, sa syntaxe est valide (visudo -c), et la
politique sudo effective d'ops autorise systemctl sans mot de passe — lu via
`sudo -l -U ops`, pas la commande tapée.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"
DROPIN = "/etc/sudoers.d/operators"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_dropin_exists(host):
    """Le drop-in sudoers pour operators doit exister."""
    assert host.file(DROPIN).exists, message(
        en=f"{DROPIN} is missing. Create the delegation in /etc/sudoers.d/.",
        fr=f"{DROPIN} manquant. Crée la délégation dans /etc/sudoers.d/.",
        ko=f"파일이 없습니다: {DROPIN}. /etc/sudoers.d/ 아래에 권한 위임 파일을 생성하세요.",
    )


@pytest.mark.garde_fou
def test_sudoers_syntax_valid(host):
    """L'ensemble sudoers (drop-in inclus) doit être syntaxiquement valide."""
    rc = host.run("visudo -c").rc
    assert rc == 0, message(
        en="visudo -c fails. Two possible causes: invalid syntax (a "
        "broken drop-in can block ALL sudo), or wrong permissions on the "
        "drop-in. visudo -f leaves the file at 0640 and visudo -c requires 0440: "
        "check ls -l /etc/sudoers.d/ before looking for a typo.",
        fr="visudo -c échoue. Deux causes possibles : une syntaxe invalide (un "
        "drop-in cassé peut bloquer TOUT sudo), ou de mauvais droits sur le "
        "drop-in. visudo -f laisse le fichier en 0640 et visudo -c exige 0440 : "
        "vérifie ls -l /etc/sudoers.d/ avant de chercher une faute de frappe.",
        ko="visudo -c 검증에 실패했습니다. 원인은 두 가지 중 하나입니다. 구문 오류(잘못된 "
        "드롭인(drop-in) 파일 하나가 모든 sudo를 차단할 수 있음)이거나 드롭인 파일의 권한이 잘못된 경우입니다. "
        "visudo -f는 파일을 0640 권한으로 남기지만 visudo -c는 0440을 요구하므로, "
        "오타를 찾기 전에 ls -l /etc/sudoers.d/로 권한부터 확인하세요.",
    )


def test_ops_can_run_systemctl_nopasswd(host):
    """La politique effective d'ops doit autoriser systemctl sans mot de passe."""
    out = host.check_output("sudo -l -U ops")
    assert "/usr/bin/systemctl" in out, message(
        en="ops must be able to run /usr/bin/systemctl through sudo "
        f"(sudo -l -U ops does not show it).\n{out}",
        fr="ops doit pouvoir lancer /usr/bin/systemctl via sudo "
        f"(sudo -l -U ops ne le montre pas).\n{out}",
        ko="ops 사용자가 sudo로 /usr/bin/systemctl을 실행할 수 있어야 합니다 "
        f"(sudo -l -U ops 출력에서 확인되지 않음).\n{out}",
    )
    assert "NOPASSWD" in out, message(
        en="systemctl must be allowed WITHOUT a password (NOPASSWD) for ops.",
        fr="systemctl doit être autorisé SANS mot de passe (NOPASSWD) pour ops.",
        ko="ops 사용자가 비밀번호 없이(NOPASSWD) systemctl을 실행할 수 있도록 허용해야 합니다.",
    )


@pytest.mark.garde_fou
def test_delegation_is_limited(host):
    """Moindre privilège : ops ne doit PAS avoir un sudo total (ALL)."""
    out = host.check_output("sudo -l -U ops")
    # Une ligne « (ALL) ALL » ou « (ALL : ALL) ALL » donnerait tout : à proscrire.
    for line in out.splitlines():
        stripped = line.strip()
        if stripped.endswith(") ALL") and "systemctl" not in stripped:
            pytest.fail(
                message(
                en="ops has too broad a sudo (everything is allowed). Narrow the "
                f"delegation down to /usr/bin/systemctl.\nLine: {stripped!r}",
                fr="ops a un sudo trop large (tout est permis). Restreins la "
                f"délégation à /usr/bin/systemctl.\nLigne : {stripped!r}",
                ko="ops 사용자의 sudo 권한이 지나치게 넓습니다(모든 명령 허용). "
                f"권한 위임 범위를 /usr/bin/systemctl로 제한하세요.\n해당 행: {stripped!r}",
            )
            )
