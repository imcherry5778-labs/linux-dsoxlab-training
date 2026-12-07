"""test_functional.py — l1-prepare-vm (refonte : inventaire matériel réel)

Avant : l'apprenant tapait hostname/distro/kernel/ip en texte libre — jamais
vérifié, et doublon avec l1-01 (kernel/distro) et l1-04 (hostname). Après :
il inventorie les RESSOURCES de sa machine (CPU, mémoire, architecture,
périphérique bloc), chaque champ comparé à l'état réel du système. C'est le
premier réflexe d'un administrateur devant une machine neuve.
"""
from __future__ import annotations

import os
import pathlib
import platform
import re

from conftest import message

WORK = pathlib.Path(".")
ANSWER_FILE = WORK / "vm-info.txt"
PLACEHOLDER = "<value>"


def _read() -> str:
    assert ANSWER_FILE.exists(), message(
        en="vm-info.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-prepare-vm",
        fr="vm-info.txt introuvable — lance : dsoxlab run l1-prepare-vm",
        ko="vm-info.txt 파일을 찾을 수 없습니다. 다음 명령을 실행하세요: dsoxlab run l1-prepare-vm",
    )
    return ANSWER_FILE.read_text(encoding="utf-8")


def _field(text: str, key: str) -> str:
    m = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, re.MULTILINE)
    return m.group(1).strip() if m else ""


def _real_mem_total_kb() -> int:
    for line in pathlib.Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("MemTotal:"):
            return int(re.search(r"(\d+)", line).group(1))
    return -1


def _first_int(value: str) -> int | None:
    m = re.search(r"\d+", value)
    return int(m.group()) if m else None


# ── Présence & complétude ─────────────────────────────────────────────────────

def test_no_placeholder() -> None:
    assert PLACEHOLDER not in _read(), message(
        en=f"파일에 '{PLACEHOLDER}' 플레이스홀더가 남아 있습니다. "
        "4개 필드를 머신의 실제 값으로 채워 주세요.",
        fr=f"Le fichier contient encore '{PLACEHOLDER}'. Renseigne les 4 champs "
        "avec les valeurs réelles de ta machine.",
        ko=f"파일에 '{PLACEHOLDER}' 플레이스홀더가 남아 있습니다. "
        "4개 필드를 머신의 실제 값으로 채워 주세요.",
    )


# ── Validation contre l'état RÉEL du système ──────────────────────────────────

def test_cpu_count_matches_real() -> None:
    """CPU_COUNT doit être le nombre réel de CPU (`nproc`)."""
    value = _first_int(_field(_read(), "CPU_COUNT"))
    real = os.cpu_count()
    assert value is not None, message(
        en="CPU_COUNT 필드가 비어 있거나 숫자가 아닙니다. 다음 명령을 실행하세요: nproc",
        fr="Champ CPU_COUNT vide ou non numérique. Lance : nproc",
        ko="CPU_COUNT 필드가 비어 있거나 숫자가 아닙니다. 다음 명령을 실행하세요: nproc",
    )
    assert value == real, message(
        en=f"입력된 CPU_COUNT 값('{value}')이 실제 CPU 개수({real}개)와 일치하지 않습니다. `nproc` 명령을 실행해 확인하세요.",
        fr=f"CPU_COUNT vaut '{value}' mais ta machine a {real} CPU. Lance `nproc`.",
        ko=f"입력된 CPU_COUNT 값('{value}')이 실제 CPU 개수({real}개)와 일치하지 않습니다. `nproc` 명령을 실행해 확인하세요.",
    )


def test_arch_matches_real() -> None:
    """ARCH doit être l'architecture réelle (`uname -m`)."""
    value = _field(_read(), "ARCH")
    real = platform.machine()
    assert value, message(
        en="ARCH 필드가 비어 있습니다. 다음 명령을 실행하세요: uname -m",
        fr="Champ ARCH vide. Lance : uname -m",
        ko="ARCH 필드가 비어 있습니다. 다음 명령을 실행하세요: uname -m",
    )
    assert value == real, message(
        en=f"입력된 ARCH 값('{value}')이 실제 아키텍처('{real}')와 일치하지 않습니다. "
        "`uname -m` 명령을 실행해 확인하세요.",
        fr=f"ARCH vaut '{value}' mais l'architecture réelle est '{real}'. "
        "Lance `uname -m`.",
        ko=f"입력된 ARCH 값('{value}')이 실제 아키텍처('{real}')와 일치하지 않습니다. "
        "`uname -m` 명령을 실행해 확인하세요.",
    )


def test_mem_total_matches_real() -> None:
    """MEM_TOTAL_KB doit être le MemTotal réel de /proc/meminfo."""
    value = _first_int(_field(_read(), "MEM_TOTAL_KB"))
    real = _real_mem_total_kb()
    assert value is not None, message(
        en="MEM_TOTAL_KB 필드가 비어 있습니다. 다음 명령을 실행하세요: grep MemTotal /proc/meminfo",
        fr="Champ MEM_TOTAL_KB vide. Lance : grep MemTotal /proc/meminfo",
        ko="MEM_TOTAL_KB 필드가 비어 있습니다. 다음 명령을 실행하세요: grep MemTotal /proc/meminfo",
    )
    assert value == real, message(
        en=f"입력된 MEM_TOTAL_KB 값('{value}')이 실제 MemTotal 값('{real}' kB)과 일치하지 않습니다. "
        "`grep MemTotal /proc/meminfo` 출력값을 입력하세요.",
        fr=f"MEM_TOTAL_KB vaut '{value}' mais le vrai MemTotal est '{real}' kB. "
        "Relève la valeur de `grep MemTotal /proc/meminfo`.",
        ko=f"입력된 MEM_TOTAL_KB 값('{value}')이 실제 MemTotal 값('{real}' kB)과 일치하지 않습니다. "
        "`grep MemTotal /proc/meminfo` 출력값을 입력하세요.",
    )


def test_block_device_really_exists() -> None:
    """BLOCK_DEVICE doit nommer un périphérique bloc réel (visible dans lsblk)."""
    value = _field(_read(), "BLOCK_DEVICE")
    assert value, message(
        en="BLOCK_DEVICE 필드가 비어 있습니다. 다음 명령을 실행하세요: lsblk -dno NAME",
        fr="Champ BLOCK_DEVICE vide. Lance : lsblk -dno NAME",
        ko="BLOCK_DEVICE 필드가 비어 있습니다. 다음 명령을 실행하세요: lsblk -dno NAME",
    )
    name = value.split("/")[-1]
    assert (pathlib.Path("/sys/block") / name).exists(), message(
        en=f"입력된 값('{name}')은 이 머신의 블록 장치가 아닙니다. "
        "`lsblk -dno NAME` 명령을 실행해 실제 디스크 이름(예: vda, sda, nvme0n1)을 입력하세요.",
        fr=f"'{name}' n'est pas un périphérique bloc de ta machine. "
        "Lance `lsblk -dno NAME` et cite un disque réel (ex. vda, sda, nvme0n1).",
        ko=f"입력된 값('{name}')은 이 머신의 블록 장치가 아닙니다. "
        "`lsblk -dno NAME` 명령을 실행해 실제 디스크 이름(예: vda, sda, nvme0n1)을 입력하세요.",
    )
