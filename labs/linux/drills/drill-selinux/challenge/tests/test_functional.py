"""Tests fonctionnels — drill-selinux.

4 tests = 4 tâches. Drill MONO-DISTRIB (RHCSA) : SELinux n'a pas d'équivalent
Debian, LFCS a drill-apparmor.

Les contextes sont vérifiés APRÈS une relabellisation (fixture ci-dessous) :
un `chcon` posé à la main ne survit pas à un `restorecon`, seul un
`semanage fcontext` le fait. Le piège est intégré aux tâches, pas annoncé.
"""
from __future__ import annotations

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module", autouse=True)
def _relabel(host):
    """Relabellise avant les tests : ce qui n'est pas dans la policy meurt ici."""
    host.run("restorecon -R /srv/web")


@pytest.mark.points(25)
def test_task1_enforcing_and_persistent(host):
    """SELinux doit être en enforcing MAINTENANT et après un reboot."""
    mode = host.check_output("getenforce")
    assert mode == "Enforcing", message(
        en=f"SELinux must be Enforcing (seen: {mode!r}).",
        fr=f"SELinux doit être en Enforcing (vu : {mode!r}).",
        ko=f"SELinux는 Enforcing 모드여야 합니다 (확인된 값: {mode!r}).",
    )
    conf = host.file("/etc/selinux/config").content_string
    ligne = next(
        (entree.strip() for entree in conf.splitlines()
         if entree.strip().startswith("SELINUX=")),
        "",
    )
    assert ligne == "SELINUX=enforcing", message(
        en="setenforce 1 does not survive a reboot: /etc/selinux/config must "
        f"declare SELINUX=enforcing. Seen: {ligne!r}",
        fr="setenforce 1 ne survit pas au reboot : /etc/selinux/config doit "
        f"déclarer SELINUX=enforcing. Vu : {ligne!r}",
        ko="setenforce 1 설정은 재부팅 후 유지되지 않습니다. /etc/selinux/config에 "
        f"SELINUX=enforcing이 선언되어 있어야 합니다. 확인된 값: {ligne!r}",
    )


@pytest.mark.points(25)
def test_task2_context_survives_relabel(host):
    """Le contexte de /srv/web doit survivre à une relabellisation."""
    ctx = host.check_output("ls -Zd /srv/web/index.html").split()[0]
    assert "httpd_sys_content_t" in ctx, message(
        en="The context of /srv/web/index.html is not httpd_sys_content_t "
        "AFTER a relabelling: a chcon was set by hand, and it did not "
        "survive. Only a rule in the policy holds. "
        f"Seen: {ctx}",
        fr="Le contexte de /srv/web/index.html n'est pas httpd_sys_content_t "
        "APRÈS une relabellisation : un chcon a été posé à la main, il n'a pas "
        "survécu. Seule une règle dans la policy tient. "
        f"Vu : {ctx}",
        ko="재레이블링 이후 /srv/web/index.html의 컨텍스트가 httpd_sys_content_t가 "
        "아닙니다. 수동으로 적용한 chcon 설정은 유지되지 않으며, 정책에 등록된 "
        f"규칙만 유지됩니다. 확인된 값: {ctx}",
    )


@pytest.mark.points(25)
def test_task3_boolean_persistent(host):
    """Le booléen doit être actif ET persistant."""
    etat = host.check_output("getsebool httpd_can_network_connect")
    assert "--> on" in etat, message(
        en=f"The httpd_can_network_connect boolean must be on. Seen: {etat!r}",
        fr=f"Le booléen httpd_can_network_connect doit être on. Vu : {etat!r}",
        ko="httpd_can_network_connect 불리언이 on 상태여야 합니다. "
        f"확인된 값: {etat!r}",
    )
    # -P écrit la valeur dans la policy : sans lui, elle est perdue au reboot.
    persiste = host.check_output(
        "semanage boolean -l -C 2>/dev/null | grep httpd_can_network_connect || true"
    )
    assert "on" in persiste, message(
        en="The boolean is on but NOT persistent: it must be written into the "
        "policy (the -P option), otherwise it falls back at reboot. "
        f"Seen: {persiste!r}",
        fr="Le booléen est actif mais PAS persistant : il faut l'écrire dans la "
        "policy (option -P), sinon il retombe au reboot. "
        f"Vu : {persiste!r}",
        ko="불리언이 켜져 있지만 영구적이지 않습니다. 정책에 기록(-P 옵션)하지 "
        f"않으면 재부팅 시 원래 상태로 되돌아갑니다. 확인된 값: {persiste!r}",
    )


@pytest.mark.points(25)
def test_task4_port_labelled(host):
    """Le port 8888/tcp doit porter le label http_port_t."""
    ports = host.check_output(
        "semanage port -l 2>/dev/null | grep '^http_port_t' || true"
    )
    assert "8888" in ports, message(
        en="Port 8888/tcp does not carry the http_port_t label: a web service "
        "could not bind to it, SELinux would refuse. "
        f"Seen: {ports!r}",
        fr="Le port 8888/tcp ne porte pas le label http_port_t : un service web "
        "ne pourrait pas s'y attacher, SELinux le refuserait. "
        f"Vu : {ports!r}",
        ko="포트 8888/tcp에 http_port_t 레이블이 지정되어 있지 않습니다. "
        "이 상태에서는 SELinux가 차단하여 웹 서비스가 바인딩할 수 없습니다. "
        f"확인된 값: {ports!r}",
    )
