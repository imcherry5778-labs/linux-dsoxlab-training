"""test_functional.py — l1-git-basics

Prouve l'ÉTAT du dépôt Git réel : on interroge le dépôt avec git lui-même
(log, ls-files, branch, status). Taper les commandes sans obtenir l'état
attendu (rien commité, aucune branche) échoue.

Point de départ : un répertoire de travail vide. L'apprenant crée le dépôt
`monprojet/`.
"""
from __future__ import annotations

import pathlib
import subprocess

from conftest import message

WORK = pathlib.Path(".")
REPO = WORK / "monprojet"


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO), *args],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def test_repo_initialized() -> None:
    assert (REPO / ".git").is_dir(), message(
        en="The monprojet/ repository does not exist. Create it: mkdir monprojet && "
        "cd monprojet && git init",
        fr="Le dépôt monprojet/ n'existe pas. Crée-le : mkdir monprojet && "
        "cd monprojet && git init",
        ko="monprojet/ 저장소가 존재하지 않습니다. 다음 명령으로 생성하세요: mkdir monprojet && "
        "cd monprojet && git init",
    )


def test_at_least_two_commits() -> None:
    res = _git("log", "--oneline")
    assert res.returncode == 0, message(
        en="git log fails: the repository has no commit. Make at least two commits.",
        fr="git log échoue : le dépôt n'a aucun commit. Fais au moins deux commits.",
        ko="git log 실행에 실패했습니다. 저장소에 커밋이 없습니다. 최소 두 개의 커밋을 만드세요.",
    )
    commits = [ln for ln in res.stdout.splitlines() if ln.strip()]
    assert len(commits) >= 2, message(
        en=f"The repository must have at least 2 commits, found {len(commits)}.",
        fr=f"Le dépôt doit avoir au moins 2 commits, trouvé {len(commits)}.",
        ko=f"저장소에 최소 2개의 커밋이 있어야 합니다(현재 커밋 수: {len(commits)}).",
    )


def test_files_are_tracked() -> None:
    tracked = set(_git("ls-files").stdout.split())
    for expected in ("README.md", "app.sh"):
        assert expected in tracked, message(
            en=f"{expected} must be tracked by Git (git add + git commit). "
            f"Tracked files: {sorted(tracked)}",
            fr=f"{expected} doit être suivi par Git (git add + git commit). "
            f"Fichiers suivis : {sorted(tracked)}",
            ko=f"Git이 추적해야 하는 파일이 누락되었습니다: {expected} (git add + git commit 필요). "
            f"현재 추적 중인 파일: {sorted(tracked)}",
        )


def test_feature_branch_exists() -> None:
    branches = _git("branch", "--format=%(refname:short)").stdout.split()
    assert "feature" in branches, message(
        en=f"The 'feature' branch must exist (git branch feature or "
        f"git switch -c feature). Branches: {branches}",
        fr=f"La branche 'feature' doit exister (git branch feature ou "
        f"git switch -c feature). Branches : {branches}",
        ko="feature 브랜치가 존재해야 합니다(git branch feature 또는 "
        f"git switch -c feature). 현재 브랜치 목록: {branches}",
    )


def test_working_tree_clean() -> None:
    """Tout est commité : git status ne signale rien en attente."""
    # Sans dépôt, `git status` échoue et ne dit rien : un arbre absent passait
    # pour un arbre propre, et le lab donnait des points avant tout travail.
    statut = _git("status", "--porcelain")
    assert statut.returncode == 0, message(
        en="monprojet is not a Git repository: git init first.",
        fr="monprojet n'est pas un dépôt Git : git init d'abord.",
        ko="monprojet이 Git 저장소가 아닙니다. 먼저 git init을 실행하세요.",
    )
    porcelain = statut.stdout.strip()
    assert porcelain == "", message(
        en="The working tree must be clean (everything committed). "
        f"Pending:\n{porcelain}",
        fr="L'arbre de travail doit être propre (tout commité). "
        f"En attente :\n{porcelain}",
        ko="작업 트리가 깨끗해야 합니다(모든 변경 사항이 커밋되어야 함). "
        f"커밋 대기 중:\n{porcelain}",
    )
