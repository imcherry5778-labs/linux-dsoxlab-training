"""Tests pytest+testinfra : ebpf-tracer-bcc.

Lab BI-CIBLE : AlmaLinux 10 (bcc-tools) et Ubuntu 24.04 (bpfcc-tools). L'hôte
vient de `lab_target_host()`, donc de `dsoxlab check --target rhel|ubuntu`.

On prouve l'ÉTAT, jamais les commandes tapées :
- les outils de traçage sont installés ET savent charger un programme eBPF dans
  le noyau (un `--help` ne prouverait rien) ;
- la réponse de l'apprenant (/var/tmp/reponse-ebpf.txt) est comparée à la vérité
  que le setup a tirée au hasard et rangée dans /opt/lab-ebpf/.verite (root,
  0600) : le nom du programme change à chaque `dsoxlab run`, aucune réponse
  ne peut donc être copiée d'une session à l'autre ;
- le garde-fou vérifie que le service mystère n'a été ni redémarré ni modifié :
  on l'observe, on ne le tue pas.
"""
from __future__ import annotations

import posixpath

import pytest

from conftest import lab_host, lab_target_host, message

TARGET_HOST = lab_target_host("alma-rhcsa-1.lab")

REPONSE = "/var/tmp/reponse-ebpf.txt"
VERITE = "/opt/lab-ebpf/.verite"
ETAT = "/opt/lab-ebpf/.etat"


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
        "key=value line for 'binaire' and one for 'fichier'.",
        fr=f"{REPONSE} n'existe pas. Écris ta réponse dedans, une ligne "
        "cle=valeur pour « binaire » et une pour « fichier ».",
        ko=f"답안 파일이 존재하지 않습니다({REPONSE}). 이 파일에 'binaire'와 'fichier'를 "
        "각각 한 줄씩 key=value 형식으로 작성하세요.",
    )
    return _cles_valeurs(fichier.content_string)


def _outil_bcc_charge_un_programme(host) -> bool:
    """opensnoop tourne une seconde : il compile et charge son programme eBPF."""
    for commande in (
        "/usr/share/bcc/tools/opensnoop",  # AlmaLinux / RHEL
        "opensnoop-bpfcc",  # Ubuntu / Debian
    ):
        if host.run(f"command -v {commande}").rc != 0:
            continue
        if host.run(f"timeout 30 {commande} -d 1").rc == 0:
            return True
    return False


def _bpftrace_charge_un_programme(host) -> bool:
    if host.run("command -v bpftrace").rc != 0:
        return False
    return host.run("timeout 30 bpftrace -e 'BEGIN { exit(); }'").rc == 0


def test_outils_de_tracage_operationnels(host):
    """Une famille d'outils (BCC ou bpftrace) est installée et charge un programme."""
    assert _outil_bcc_charge_un_programme(host) or _bpftrace_charge_un_programme(host), message(
        en="No working tracing tool. Install the BCC tools (bcc-tools on "
        "AlmaLinux, bpfcc-tools on Ubuntu) or bpftrace, then check that one of "
        "them really runs: loading an eBPF program needs root.",
        fr="Aucun outil de traçage opérationnel. Installe les outils BCC "
        "(bcc-tools sur AlmaLinux, bpfcc-tools sur Ubuntu) ou bpftrace, puis "
        "vérifie que l'un d'eux tourne vraiment : charger un programme eBPF "
        "demande root.",
        ko="정상 동작하는 추적 도구가 없습니다. BCC 도구(AlmaLinux의 bcc-tools, "
        "Ubuntu의 bpfcc-tools) 또는 bpftrace를 설치한 뒤 실제로 실행되는지 "
        "확인하세요. eBPF 프로그램을 적재하려면 root 권한이 필요합니다.",
    )


def test_programme_mystere_identifie(host):
    """`binaire=` désigne le programme qui écrit (nom, ou chemin qui finit par le nom)."""
    attendu = _verite(host)["binaire"]
    donne = _reponse(host).get("binaire", "")
    assert donne, message(
        en=f"No 'binaire=' line in {REPONSE}.",
        fr=f"Aucune ligne « binaire= » dans {REPONSE}.",
        ko=f"{REPONSE} 파일에 'binaire=' 줄이 없습니다.",
    )
    assert posixpath.basename(donne) == attendu, message(
        en=f"'{donne}' is not the program that writes the hidden file. "
        "Look at the COMM column of the open() trace, then check the name "
        "against the process itself.",
        fr=f"« {donne} » n'est pas le programme qui écrit dans le fichier caché. "
        "Regarde la colonne COMM de la trace des open(), puis confronte le nom "
        "au processus lui-même.",
        ko=f"입력한 '{donne}' 항목은 숨겨진 파일에 기록하는 프로그램이 아닙니다. "
        "open() 추적 출력의 COMM 열을 확인한 뒤 실제 프로세스 이름과 대조해 보세요.",
    )


def test_fichier_cache_identifie(host):
    """`fichier=` donne le chemin complet du fichier que le programme ouvre."""
    attendu = _verite(host)["fichier"]
    donne = _reponse(host).get("fichier", "")
    assert donne, message(
        en=f"No 'fichier=' line in {REPONSE}.",
        fr=f"Aucune ligne « fichier= » dans {REPONSE}.",
        ko=f"{REPONSE} 파일에 'fichier=' 줄이 없습니다.",
    )
    assert donne == attendu, message(
        en=f"'{donne}' is not the hidden file the program writes to. The "
        "complete path is expected, exactly as the PATH column shows it.",
        fr=f"« {donne} » n'est pas le fichier caché où le programme écrit. "
        "Le chemin complet est attendu, tel que la colonne PATH l'affiche.",
        ko=f"입력한 '{donne}' 항목은 프로그램이 기록하는 숨겨진 파일이 아닙니다. "
        "PATH 열에 표시되는 그대로 전체 경로를 작성해야 합니다.",
    )


@pytest.mark.garde_fou
def test_service_mystere_intact(host):
    """On observe le service, on ne le tue ni ne le modifie."""
    verite = _verite(host)
    etat = _cles_valeurs(host.file(ETAT).content_string)
    service = host.service("lab-mystere")
    assert service.is_running, message(
        en="The lab-mystere service is no longer running: tracing observes, it "
        "does not kill. Run the lab again (dsoxlab reset).",
        fr="Le service lab-mystere ne tourne plus : le traçage observe, il ne "
        "tue pas. Rejoue le lab (dsoxlab reset).",
        ko="lab-mystere 서비스가 더 이상 실행 중이지 않습니다. 추적은 프로세스를 "
        "종료하지 않고 관찰하는 작업입니다. 랩을 초기화해 다시 진행하세요(dsoxlab reset).",
    )
    demarrage = host.check_output(
        "systemctl show lab-mystere -p ActiveEnterTimestampMonotonic --value"
    ).strip()
    assert demarrage == etat["demarrage"], message(
        en="The lab-mystere service was restarted. Observe it without "
        "restarting it (dsoxlab reset to start over).",
        fr="Le service lab-mystere a été redémarré. Observe-le sans le "
        "redémarrer (dsoxlab reset pour repartir).",
        ko="lab-mystere 서비스가 재시작되었습니다. 서비스를 재시작하지 않고 관찰해야 "
        "합니다(처음부터 다시 시작하려면 dsoxlab reset).",
    )
    programme = f"/usr/local/sbin/{verite['binaire']}"
    empreinte = host.check_output(f"sha256sum {programme}").split()[0]
    assert empreinte == etat["empreinte"], message(
        en="The mystery program was modified.",
        fr="Le programme mystère a été modifié.",
        ko="숨은 프로그램이 수정되었습니다.",
    )
