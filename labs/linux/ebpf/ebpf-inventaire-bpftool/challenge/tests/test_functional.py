"""Tests pytest+testinfra : ebpf-inventaire-bpftool.

Lab BI-CIBLE : AlmaLinux 10 et Ubuntu 24.04. L'hôte vient de `lab_target_host()`,
donc de `dsoxlab check --target rhel|ubuntu`.

On prouve l'ÉTAT, jamais les commandes tapées :
- le service porteur est ARRÊTÉ pour de bon : plus de processus, et plus de
  redémarrage automatique (Restart=always) ;
- il ne revient pas au prochain démarrage : l'unité n'est plus `enabled`
  (désactivée, masquée ou retirée) ;
- le noyau ne porte plus le programme eBPF : on interroge `bpftool`, pas
  `systemctl` (retirer le fichier d'une unité en marche ne tue pas le processus) ;
- la réponse (/var/tmp/reponse-inventaire-bpf.txt) est comparée à la vérité que
  le setup a MESURÉE après le chargement du programme (service tiré au hasard,
  type lu dans `bpftool prog show`), rangée dans /opt/lab-ebpf-inventaire/.verite
  (root, 0600) ;
- le garde-fou vérifie que les programmes légitimes du système, relevés à l'état
  initial dans .programmes-legitimes, sont toujours chargés.
"""
from __future__ import annotations

import json

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")

REPONSE = "/var/tmp/reponse-inventaire-bpf.txt"
VERITE = "/opt/lab-ebpf-inventaire/.verite"
LEGITIMES = "/opt/lab-ebpf-inventaire/.programmes-legitimes"

# États de `systemctl is-enabled` qui garantissent que l'unité ne démarrera pas
# toute seule au prochain boot. `masked-runtime` (masquage dans /run) disparaît
# au redémarrage : il n'est donc pas accepté.
ETATS_SANS_RETOUR = {"disabled", "masked", "not-found"}


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _cles_valeurs(texte: str) -> dict[str, str]:
    """Lignes `cle=valeur` -> dict. Espaces et guillemets autour sont tolérés."""
    resultat: dict[str, str] = {}
    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, _, valeur = ligne.partition("=")
        resultat[cle.strip().lower()] = valeur.strip().strip("\"'")
    return resultat


def _verite(host) -> dict[str, str]:
    fichier = host.file(VERITE)
    assert fichier.exists, message(
        en=f"{VERITE} is missing: run the lab setup again (dsoxlab reset).",
        fr=f"{VERITE} est absent : rejoue le setup du lab (dsoxlab reset).",
        ko=f"기준 파일이 없습니다({VERITE}). 랩 초기 설정을 다시 실행하세요(dsoxlab reset).",
    )
    return _cles_valeurs(fichier.content_string)


def _reponse(host) -> dict[str, str]:
    fichier = host.file(REPONSE)
    assert fichier.exists, message(
        en=f"{REPONSE} does not exist. Write your answer there, one "
        "key=value line for 'service' and one for 'type'.",
        fr=f"{REPONSE} n'existe pas. Écris ta réponse dedans, une ligne "
        "cle=valeur pour « service » et une pour « type ».",
        ko=f"답안 파일이 존재하지 않습니다({REPONSE}). 이 파일에 'service'와 'type'을 "
        "각각 한 줄씩 key=value 형식으로 작성하세요.",
    )
    return _cles_valeurs(fichier.content_string)


def _json(host, commande: str) -> list[dict]:
    resultat = host.run(commande)
    assert resultat.rc == 0, message(
        en=f"'{commande}' failed: {resultat.stderr.strip()}. bpftool must be "
        "installed and run as root.",
        fr=f"« {commande} » a échoué : {resultat.stderr.strip()}. bpftool doit "
        "être installé et lancé en root.",
        ko=f"명령 실행에 실패했습니다('{commande}'): {resultat.stderr.strip()}. "
        "bpftool이 설치되어 있어야 하며 root 권한으로 실행해야 합니다.",
    )
    return json.loads(resultat.stdout or "[]")


def _programmes(host) -> list[dict]:
    return _json(host, "bpftool -j prog show")


def _unite(verite: dict[str, str]) -> str:
    return verite["service"]


def _normaliser_service(valeur: str) -> str:
    valeur = valeur.strip()
    return valeur if valeur.endswith(".service") else valeur + ".service"


def test_service_arrete(host):
    """Plus aucun processus du service, et systemd ne le relance pas."""
    unite = _unite(_verite(host))
    etat = _cles_valeurs(
        host.check_output(
            f"systemctl show -p ActiveState -p MainPID {unite}"
        )
    )
    assert etat.get("activestate") not in {"active", "activating", "reloading", "deactivating"}, message(
        en=f"{unite} is still running or being restarted (Restart=always brings a "
        "killed process back). Stop the unit itself, do not kill its process.",
        fr=f"{unite} tourne encore ou est en cours de relance (Restart=always "
        "ramène un processus tué). Arrête l'unité elle-même, pas son processus.",
        ko=f"유닛 '{unite}' 상태가 여전히 실행 중이거나 재시작 중입니다(Restart=always 설정으로 "
        "종료된 프로세스가 다시 실행됩니다). 프로세스가 아니라 유닛 자체를 중지하세요.",
    )
    assert etat.get("mainpid") == "0", message(
        en=f"{unite} still has a main process.",
        fr=f"{unite} a encore un processus principal.",
        ko=f"유닛 '{unite}'에 메인 프로세스가 여전히 남아 있습니다.",
    )
    procs = host.run(f"cat /sys/fs/cgroup/system.slice/{unite}/cgroup.procs 2>/dev/null")
    assert not procs.stdout.strip(), message(
        en=f"A process is still running in the cgroup of {unite}. Removing the "
        "unit file does not stop what is already running.",
        fr=f"Un processus tourne encore dans le cgroup de {unite}. Supprimer le "
        "fichier de l'unité n'arrête pas ce qui tourne déjà.",
        ko=f"{unite}의 cgroup에 프로세스가 여전히 실행 중입니다. 유닛 파일을 삭제해도 "
        "이미 실행 중인 프로세스는 중지되지 않습니다.",
    )


def test_service_ne_revient_pas_au_demarrage(host):
    """L'unité n'est plus `enabled` : désactivée, masquée ou retirée."""
    unite = _unite(_verite(host))
    etat = host.run(f"systemctl is-enabled {unite}").stdout.strip()
    assert etat in ETATS_SANS_RETOUR, message(
        en=f"{unite} is '{etat}': it would start again at the next boot. "
        "Expected: disabled, masked or removed.",
        fr=f"{unite} est « {etat} » : il redémarrerait au prochain démarrage. "
        "Attendu : désactivé, masqué ou retiré.",
        ko=f"유닛 '{unite}'의 활성화 상태가 '{etat}'이므로 다음 부팅 시 다시 시작됩니다. "
        "기대 상태: disabled, masked 또는 제거(not-found).",
    )


def test_programme_decharge_du_noyau(host):
    """Le noyau ne porte plus le programme de ce type chargé par le service."""
    verite = _verite(host)
    restants = [
        p for p in _programmes(host)
        if p.get("type") == verite["type"]
        and (p.get("name") or "").startswith(verite["programme"])
    ]
    assert not restants, message(
        en="The kernel still holds the program of the service "
        f"({verite['type']} '{verite['programme']}', id "
        f"{', '.join(str(p['id']) for p in restants)}). Ask bpftool, not "
        "systemctl: the program disappears when its process stops.",
        fr="Le noyau porte encore le programme du service "
        f"({verite['type']} « {verite['programme']} », id "
        f"{', '.join(str(p['id']) for p in restants)}). Interroge bpftool, pas "
        "systemctl : le programme disparaît quand son processus s'arrête.",
        ko="커널이 해당 서비스의 프로그램을 여전히 보유하고 있습니다"
        f"({verite['type']} '{verite['programme']}', id "
        f"{', '.join(str(p['id']) for p in restants)}). systemctl이 아니라 bpftool로 "
        "확인하세요. 프로세스가 중지되어야 프로그램이 사라집니다.",
    )
    sondes = _json(host, "bpftool -j perf show")
    exec_ = [s for s in sondes if s.get("tracepoint") == "sched_process_exec"]
    assert not exec_, message(
        en="A process still holds the sched_process_exec tracepoint probe.",
        fr="Un processus tient encore la sonde du tracepoint sched_process_exec.",
        ko="어떤 프로세스가 여전히 sched_process_exec 트레이스포인트 프로브를 보유하고 있습니다.",
    )


def test_reponse_service(host):
    """`service=` désigne l'unité systemd qui porte le programme."""
    attendu = _unite(_verite(host))
    donne = _reponse(host).get("service", "")
    assert donne, message(
        en=f"No 'service=' line in {REPONSE}.",
        fr=f"Aucune ligne « service= » dans {REPONSE}.",
        ko=f"{REPONSE} 파일에 'service=' 줄이 없습니다.",
    )
    assert _normaliser_service(donne) == attendu, message(
        en=f"'{donne}' is not the service that carries the program. Go from the "
        "process that holds the program to its systemd unit.",
        fr=f"« {donne} » n'est pas le service qui porte le programme. Pars du "
        "processus qui tient le programme pour remonter à son unité systemd.",
        ko=f"입력한 '{donne}' 항목은 해당 프로그램을 보유한 서비스가 아닙니다. "
        "프로그램을 보유한 프로세스에서 해당 systemd 유닛을 역추적하세요.",
    )


def test_reponse_type(host):
    """`type=` donne le type du PROGRAMME, tel que `bpftool prog` l'affiche."""
    attendu = _verite(host)["type"]
    donne = _reponse(host).get("type", "")
    assert donne, message(
        en=f"No 'type=' line in {REPONSE}.",
        fr=f"Aucune ligne « type= » dans {REPONSE}.",
        ko=f"{REPONSE} 파일에 'type=' 줄이 없습니다.",
    )
    assert donne.lower() == attendu, message(
        en=f"'{donne}' is not the type of the program. Expected: the type of the "
        "PROGRAM as bpftool prog shows it (second field of the first line), not "
        "the type of a link or of a file descriptor.",
        fr=f"« {donne} » n'est pas le type du programme. Attendu : le type du "
        "PROGRAMME tel que bpftool prog l'affiche (deuxième champ de la première "
        "ligne), pas celui d'un lien ou d'un descripteur de fichier.",
        ko=f"입력한 '{donne}' 항목은 프로그램 유형이 아닙니다. 기대 값: 링크나 파일 "
        "디스크립터 유형이 아니라 bpftool prog가 표시하는 프로그램 자체의 유형"
        "(첫 줄의 두 번째 필드).",
    )


@pytest.mark.garde_fou
def test_programmes_legitimes_intacts(host):
    """Les programmes que le système charge (systemd, noyau) sont toujours là."""
    fichier = host.file(LEGITIMES)
    assert fichier.exists, message(
        en=f"{LEGITIMES} is missing: run the lab setup again (dsoxlab reset).",
        fr=f"{LEGITIMES} est absent : rejoue le setup du lab (dsoxlab reset).",
        ko=f"기준 파일이 없습니다({LEGITIMES}). 랩 초기 설정을 다시 실행하세요(dsoxlab reset).",
    )
    attendus = {ligne.strip() for ligne in fichier.content_string.splitlines() if ligne.strip()}
    assert attendus, message(
        en="The reference list of legitimate programs is empty.",
        fr="La liste de référence des programmes légitimes est vide.",
        ko="정상 시스템 프로그램 기준 목록이 비어 있습니다.",
    )
    presents = {f"{p['type']} {p.get('name') or '-'}" for p in _programmes(host)}
    manquants = sorted(attendus - presents)
    assert not manquants, message(
        en="Programs the system itself loads have disappeared: "
        f"{', '.join(manquants)}. Only the program of the unknown service must "
        "go. Start again with dsoxlab reset.",
        fr="Des programmes que le système charge lui-même ont disparu : "
        f"{', '.join(manquants)}. Seul le programme du service inconnu doit "
        "partir. Repars avec dsoxlab reset.",
        ko="시스템 자체가 적재하는 정상 프로그램이 사라졌습니다: "
        f"{', '.join(manquants)}. 정체불명의 서비스 프로그램만 제거해야 합니다. "
        "dsoxlab reset으로 처음부터 다시 시작하세요.",
    )
