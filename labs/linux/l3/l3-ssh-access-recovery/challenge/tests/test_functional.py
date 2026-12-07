"""Tests pytest+testinfra — l3-ssh-access-recovery.

La fixture autouse `_apply_lab_state` (conftest.py racine) joue le
`solution.yaml` chiffré du formateur avant les tests (mode CI). En
`dsoxlab check`, elle est désactivée (LAB_NO_REPLAY=1).

On prouve l'ÉTAT : la config sshd est VALIDE (sshd -t), sshd tourne, et la
directive de sécurité (PermitRootLogin no) est effective — via sshd -T, pas la
commande tapée.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, message

TARGET_HOST = "alma-rhcsa-1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_sshd_config_valid(host):
    """sshd -t doit réussir : la config n'a plus d'erreur (un reload est sûr)."""
    result = host.run("sshd -t")
    assert result.rc == 0, message(
        en="sshd -t still fails: the sshd configuration still has an "
        f"invalid directive (fix MaxAuthTries).\n{result.stderr}",
        fr="sshd -t échoue encore : la config sshd a toujours une directive "
        f"invalide (corrige MaxAuthTries).\n{result.stderr}",
        ko="sshd -t 검증이 여전히 실패합니다. sshd 설정에 잘못된 지시문이 남아 "
        f"있습니다(MaxAuthTries를 수정하세요).\n{result.stderr}",
    )


@pytest.mark.garde_fou
def test_sshd_running(host):
    """Le service sshd doit tourner."""
    assert host.service("sshd").is_running, message(
        en="sshd must be active.",
        fr="sshd doit être actif.",
        ko="sshd 서비스가 실행 중(active)이어야 합니다.",
    )


def test_no_invalid_value_left(host):
    """La valeur fautive ne doit plus figurer dans la config."""
    out = host.check_output(
        "cat /etc/ssh/sshd_config.d/99-lab.conf 2>/dev/null || true"
    )
    assert "beaucoup-trop" not in out, message(
        en="The invalid value \"beaucoup-trop\" is still present.",
        fr="La valeur invalide « beaucoup-trop » est encore présente.",
        ko='잘못된 값 "beaucoup-trop"이 아직 설정에 남아 있습니다.',
    )


def test_maxauthtries_is_a_number(host):
    """MaxAuthTries doit avoir une valeur numérique valide (effective)."""
    out = host.check_output("sshd -T 2>/dev/null | grep -i '^maxauthtries'")
    parts = out.split()
    assert len(parts) == 2 and parts[1].isdigit(), message(
        en=f"MaxAuthTries must be a valid and effective number (seen: {out!r}).",
        fr=f"MaxAuthTries doit être un nombre valide et effectif (vu : {out!r}).",
        ko=f"MaxAuthTries는 유효하게 적용된 숫자여야 합니다(현재: {out!r}).",
    )


def test_permitrootlogin_no_is_effective(host):
    """PermitRootLogin no doit être EFFECTIF, pas seulement écrit quelque part.

    On lit la valeur appliquée avec `sshd -T` : dans sshd_config, c'est la
    PREMIÈRE occurrence rencontrée qui l'emporte, donc une directive présente
    dans le fichier peut très bien ne rien changer. Supprimer le drop-in au
    lieu de le corriger repasse la valeur au défaut (`without-password`, le
    login root par clé est alors autorisé) : c'est ce que ce test refuse.
    """
    result = host.run("sshd -T 2>/dev/null | grep -i '^permitrootlogin'")
    parts = result.stdout.split()
    value = parts[-1].lower() if parts else ""
    assert value == "no", message(
        en="PermitRootLogin must effectively be \"no\" (checked with sshd -T). "
        f"Seen: {result.stdout.strip()!r}. If the output is empty, sshd -T "
        "is still refusing the configuration.",
        fr="PermitRootLogin doit être effectif à « no » (vérifié avec sshd -T). "
        f"Vu : {result.stdout.strip()!r}. Si la sortie est vide, c'est que "
        "sshd -T refuse encore la configuration.",
        ko='PermitRootLogin의 실제 적용값이 "no"여야 합니다(sshd -T 기준). '
        f"현재 값: {result.stdout.strip()!r}. 출력이 비어 있다면 sshd -T가 "
        "여전히 설정을 거부하고 있다는 뜻입니다.",
    )
