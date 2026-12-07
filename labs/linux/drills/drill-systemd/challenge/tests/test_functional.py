"""Tests fonctionnels — drill-systemd.

5 tests = 5 tâches. On vérifie l'état observable via systemd lui-même
(`systemctl show`), pas le contenu des fichiers : ce qui compte est la config
EFFECTIVE, pas ce qui est écrit dans l'unité.

Drill BI-DISTRIB : hôte non codé en dur (`lab_target_host()`, dsoxlab >= 0.1.7).
Deux pièges sondés sur les deux distribs et neutralisés :
  - le service cron s'appelle crond (alma) ou cron (ubuntu) : on ne teste que
    la crontab, jamais le nom du service ;
  - la cible par défaut diffère au départ : le setup la normalise à graphical.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _show(host, unit: str, prop: str) -> str:
    """Valeur EFFECTIVE d'une propriété systemd (pas le fichier d'unité)."""
    out = host.check_output("systemctl show %s --property=%s", unit, prop)
    return out.split("=", 1)[1] if "=" in out else ""


@pytest.mark.points(20)
def test_task1_service_with_restart_policy(host):
    """labapi : activée, démarrée, et redémarrant en cas d'échec."""
    svc = host.service("labapi")
    assert svc.is_enabled, message(
        en="labapi.service is not enabled: it would not come back at reboot.",
        fr="labapi.service n'est pas enabled : elle ne reviendrait pas au reboot.",
        ko="labapi.service가 활성화(enabled)되어 있지 않습니다. 재부팅 시 다시 시작되지 않습니다.",
    )
    assert svc.is_running, message(
        en="labapi.service is not started.",
        fr="labapi.service n'est pas démarrée.",
        ko="labapi.service가 실행 중이 아닙니다.",
    )
    restart = _show(host, "labapi.service", "Restart")
    assert restart == "on-failure", message(
        en="labapi.service must restart on failure (Restart=on-failure). "
        f"Seen: {restart!r}.",
        fr="labapi.service doit redémarrer en cas d'échec (Restart=on-failure). "
        f"Vu : {restart!r}.",
        ko="labapi.service는 실패 시 재시작되도록 설정되어야 합니다(Restart=on-failure). "
        f"확인된 값: {restart!r}.",
    )


@pytest.mark.points(20)
def test_task2_weekly_timer(host):
    """labclean.timer : activé, actif, déclenché le lundi à 04:00."""
    timer = host.service("labclean.timer")
    assert timer.is_enabled, message(
        en="labclean.timer is not enabled.",
        fr="labclean.timer n'est pas enabled.",
        ko="labclean.timer가 활성화(enabled)되어 있지 않습니다.",
    )
    assert timer.is_running, message(
        en="labclean.timer is not active.",
        fr="labclean.timer n'est pas actif.",
        ko="labclean.timer가 활성 상태가 아닙니다.",
    )
    cal = _show(host, "labclean.timer", "TimersCalendar")
    # TimersCalendar vaut « { OnCalendar=... ; next_elapse=Mon 2026-... } » :
    # chercher « Mon » dans la chaîne entière donnerait un faux positif un jour
    # sur sept, un timer QUOTIDIEN à 04:00 ayant sa prochaine échéance un lundi.
    # On n'analyse donc que les expressions OnCalendar.
    oncal = " ; ".join(
        bloc.split(";", 1)[0].strip() for bloc in cal.split("OnCalendar=")[1:]
    )
    assert "04:00" in oncal, message(
        en=f"The timer must fire at 04:00. Seen: {oncal!r} (raw: {cal!r})",
        fr=f"Le timer doit se déclencher à 04:00. Vu : {oncal!r} (brut : {cal!r})",
        ko=f"타이머는 04:00에 실행되어야 합니다. 확인된 값: {oncal!r} (원본: {cal!r})",
    )
    assert "Mon" in oncal, message(
        en=f"The timer must fire on Monday (Mon). Seen: {oncal!r} "
        f"(raw: {cal!r})",
        fr=f"Le timer doit se déclencher le lundi (Mon). Vu : {oncal!r} "
        f"(brut : {cal!r})",
        ko=f"타이머는 월요일(Mon)에 실행되어야 합니다. 확인된 값: {oncal!r} "
        f"(원본: {cal!r})",
    )
    unit = host.file("/etc/systemd/system/labclean.service")
    assert unit.exists, message(
        en="The labclean.service unit is missing.",
        fr="L'unité labclean.service est absente.",
        ko="labclean.service 유닛이 없습니다.",
    )
    assert "labclean.sh" in unit.content_string, message(
        en="labclean.service must run /usr/local/bin/labclean.sh.",
        fr="labclean.service doit exécuter /usr/local/bin/labclean.sh.",
        ko="labclean.service는 /usr/local/bin/labclean.sh를 실행해야 합니다.",
    )


@pytest.mark.points(20)
def test_task3_cron_job(host):
    """opsuser doit avoir une tâche cron toutes les 15 minutes."""
    cron = host.check_output("crontab -u opsuser -l 2>/dev/null || true")
    assert "labclean.sh" in cron, message(
        en=f"No cron job of opsuser calls labclean.sh. Seen: {cron!r}",
        fr=f"Aucune tâche cron d'opsuser n'appelle labclean.sh. Vu : {cron!r}",
        ko=f"opsuser의 cron 작업 중 labclean.sh를 호출하는 항목이 없습니다. 확인된 값: {cron!r}",
    )
    ligne = next(
        (ligne for ligne in cron.splitlines()
         if "labclean.sh" in ligne and not ligne.strip().startswith("#")),
        "",
    )
    assert ligne.split()[0] == "*/15", message(
        en="The job must run every 15 minutes (*/15 in the minute field). "
        f"Seen: {ligne!r}",
        fr="La tâche doit tourner toutes les 15 minutes (*/15 en champ minute). "
        f"Vu : {ligne!r}",
        ko="작업은 15분마다 실행되어야 합니다(분 필드에 */15 지정). "
        f"확인된 항목: {ligne!r}",
    )


@pytest.mark.points(20)
def test_task4_default_boot_target(host):
    """La cible de démarrage par défaut doit être multi-user (pas graphical)."""
    cible = host.check_output("systemctl get-default")
    assert cible == "multi-user.target", message(
        en="A server must not boot into graphical.target: the default "
        f"target must be multi-user.target. Seen: {cible!r}.",
        fr="Un serveur ne doit pas démarrer en graphical.target : la cible par "
        f"défaut doit être multi-user.target. Vu : {cible!r}.",
        ko="서버는 graphical.target으로 부팅되어서는 안 됩니다. 기본 부팅 타깃은 "
        f"multi-user.target이어야 합니다. 확인된 값: {cible!r}.",
    )


@pytest.mark.points(20)
def test_task5_service_masked(host):
    """labdanger doit être MASQUÉ : disable ne suffit pas."""
    etat = host.run("systemctl is-enabled labdanger.service").stdout.strip()
    assert etat == "masked", message(
        en="labdanger.service must be MASKED. A plain disable would leave it "
        "startable by hand or through a dependency; masking links it to "
        f"/dev/null. Seen: {etat!r}.",
        fr="labdanger.service doit être MASQUÉ. Un simple disable le laisserait "
        "démarrable à la main ou par dépendance ; le masquage le lie à "
        f"/dev/null. Vu : {etat!r}.",
        ko="labdanger.service는 마스킹(masked)되어 있어야 합니다. 단순 disable만으로는 "
        "수동이나 종속성으로 다시 시작될 수 있으며, 마스킹하면 /dev/null에 연결됩니다. "
        f"확인된 상태: {etat!r}.",
    )
    # Preuve : même un démarrage explicite doit échouer.
    res = host.run("systemctl start labdanger.service")
    assert res.rc != 0, message(
        en="labdanger.service started although it was supposed to be masked.",
        fr="labdanger.service a démarré alors qu'il devait être masqué.",
        ko="마스킹되어 있어야 할 labdanger.service가 시작되었습니다.",
    )
