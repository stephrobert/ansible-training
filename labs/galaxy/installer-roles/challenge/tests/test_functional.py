"""Tests du lab installer-roles : rôles et collections depuis Git, jamais Galaxy.

Le requirements.yml est livré en squelette : l'apprenant l'écrit, avec une
liste `roles:` et une liste `collections:`, puis l'installe dans
challenge/deps/. Les tests contrôlent le manifeste ET l'état du disque après
installation ; ils n'ont pas besoin du réseau (c'est l'installation, faite par
l'apprenant, qui en a besoin).

Galaxy a subi un incident de sécurité en décembre 2026, et rien ne garantit le
contenu qu'il sert : aucune entrée ne doit en venir.
"""

import json
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest
import yaml

from conftest import message

LAB_ROOT = Path(__file__).resolve().parents[2]
REQS = LAB_ROOT / "requirements.yml"
DEPS = LAB_ROOT / "challenge" / "deps"
ROLES_DIR = DEPS / "roles"
COLLECTIONS_DIR = DEPS / "collections" / "ansible_collections"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def _config():
    return yaml.safe_load(REQS.read_text()) or {}


def _roles():
    return [r for r in (_config().get("roles") or []) if isinstance(r, dict)]


def _collections():
    return [c for c in (_config().get("collections") or []) if isinstance(c, dict)]


def _url(src: str) -> bool:
    """Une source que ansible-galaxy clone ou télécharge, pas un nom Galaxy."""
    return "://" in src or src.startswith(("git+", "git@"))


def _nom_du_depot(src: str) -> str:
    chemin = urlparse(src.replace("git+", "")).path.rstrip("/")
    nom = chemin.rsplit("/", 1)[-1]
    return nom.removesuffix(".git")


@pytest.fixture(scope="module", autouse=True)
def _precondition_requirements_present():
    """Précondition posée par l'infra du lab, pas par l'apprenant."""
    assert REQS.exists(), message(
        en="requirements.yml missing: was the skeleton deleted?",
        fr="requirements.yml manquant : le squelette a-t-il été supprimé ?",
    )


def test_le_manifeste_porte_deux_listes():
    assert len(_roles()) >= 2 and _collections(), message(
        en="requirements.yml must declare at least 2 roles under roles: and at "
        "least 1 collection under collections:, in the same file.",
        fr="requirements.yml doit déclarer au moins 2 rôles sous roles: et au "
        "moins 1 collection sous collections:, dans le même fichier.",
    )


def test_aucune_entree_ne_vient_de_galaxy():
    galaxy = [
        r.get("name") or r.get("src") or "?"
        for r in _roles()
        if not _url(str(r.get("src", "")))
    ] + [
        c.get("name", "?")
        for c in _collections()
        if c.get("type") not in ("git", "dir", "file", "url", "subdirs")
    ]
    assert (_roles() or _collections()) and not galaxy, message(
        en="These entries would be downloaded from Galaxy: "
        f"{', '.join(map(str, galaxy))}. A role needs src: with the Git "
        "repository URL, a collection needs type: git.",
        fr="Ces entrées seraient téléchargées sur Galaxy : "
        f"{', '.join(map(str, galaxy))}. Un rôle a besoin de src: avec l'URL du "
        "dépôt Git, une collection de type: git.",
    )


def test_chaque_role_vient_de_git_au_commit():
    fautifs = [
        r.get("name") or r.get("src") or "?"
        for r in _roles()
        if not (
            _url(str(r.get("src", "")))
            and r.get("scm") == "git"
            and r.get("name")
            and COMMIT_RE.match(str(r.get("version", "")))
        )
    ]
    assert _roles() and not fautifs, message(
        en="Each role needs src: (Git URL), scm: git, name: and version: set "
        f"to a full 40-character commit. To fix: {', '.join(map(str, fautifs)) or 'no role'}.",
        fr="Chaque rôle a besoin de src: (URL Git), scm: git, name: et d'un "
        f"version: égal au commit complet de 40 caractères. À corriger : "
        f"{', '.join(map(str, fautifs)) or 'aucun rôle'}.",
    )


def test_chaque_collection_vient_de_git_au_commit():
    fautives = [
        c.get("name", "?")
        for c in _collections()
        if not (c.get("type") == "git" and COMMIT_RE.match(str(c.get("version", ""))))
    ]
    assert _collections() and not fautives, message(
        en="Each collection needs type: git and version: set to a full commit. "
        f"To fix: {', '.join(map(str, fautives)) or 'no collection'}.",
        fr="Chaque collection a besoin de type: git et d'un version: égal au "
        f"commit complet. À corriger : {', '.join(map(str, fautives)) or 'aucune collection'}.",
    )


def test_roles_installes_au_commit_declare():
    """Le disque garde le commit installé dans meta/.galaxy_install_info."""
    assert ROLES_DIR.is_dir(), message(
        en="challenge/deps/roles missing: run ansible-galaxy role install "
        "-r requirements.yml -p challenge/deps/roles --no-deps",
        fr="challenge/deps/roles absent : lancez ansible-galaxy role install "
        "-r requirements.yml -p challenge/deps/roles --no-deps",
    )
    for r in _roles():
        nom = r.get("name") or _nom_du_depot(str(r.get("src", "")))
        info = ROLES_DIR / nom / "meta" / ".galaxy_install_info"
        assert info.is_file(), message(
            en=f"Role {nom} is not installed in challenge/deps/roles.",
            fr=f"Le rôle {nom} n'est pas installé dans challenge/deps/roles.",
        )
        installe = str((yaml.safe_load(info.read_text(errors="replace")) or {}).get("version", ""))
        assert installe == str(r.get("version", "")), message(
            en=f"{nom} is installed at {installe}, while requirements.yml asks "
            f"for {r.get('version')}. An installed role is not replaced without --force.",
            fr=f"{nom} est installé à {installe}, alors que requirements.yml "
            f"demande {r.get('version')}. Un rôle installé n'est pas remplacé sans --force.",
        )


def test_un_role_s_installe_sous_le_nom_choisi():
    """`name:` fixe le dossier : sans lui, il porterait le nom du dépôt."""
    renommes = [
        r for r in _roles()
        if r.get("name") and r["name"] != _nom_du_depot(str(r.get("src", "")))
    ]
    assert renommes, message(
        en="At least one role must have a name: different from its repository "
        "name (for example geerlingguy.nginx for ansible-role-nginx).",
        fr="Au moins un rôle doit avoir un name: différent du nom de son dépôt "
        "(par exemple geerlingguy.nginx pour ansible-role-nginx).",
    )
    for r in renommes:
        depot = _nom_du_depot(str(r.get("src", "")))
        assert (ROLES_DIR / r["name"]).is_dir() and not (ROLES_DIR / depot).exists(), message(
            en=f"challenge/deps/roles must hold {r['name']}/ and no {depot}/: "
            "the folder name is the one playbooks call.",
            fr=f"challenge/deps/roles doit contenir {r['name']}/ et aucun {depot}/ : "
            "le nom du dossier est celui que les playbooks appellent.",
        )


def test_rien_d_installe_qui_ne_soit_declare():
    """Avec --no-deps, seuls les rôles déclarés sont sur le disque."""
    declares = {r.get("name") or _nom_du_depot(str(r.get("src", ""))) for r in _roles()}
    presents = {p.name for p in ROLES_DIR.iterdir() if p.is_dir()} if ROLES_DIR.is_dir() else set()
    assert presents and presents == declares, message(
        en=f"challenge/deps/roles holds {sorted(presents) or 'nothing'}, while "
        f"requirements.yml declares {sorted(declares)}. Every installed role "
        "must be declared, and only those.",
        fr=f"challenge/deps/roles contient {sorted(presents) or 'rien'}, alors "
        f"que requirements.yml déclare {sorted(declares)}. Chaque rôle installé "
        "doit être déclaré, et seulement eux.",
    )


def test_collections_installees():
    assert COLLECTIONS_DIR.is_dir(), message(
        en="challenge/deps/collections missing: run ansible-galaxy collection "
        "install -r requirements.yml -p challenge/deps/collections --no-deps",
        fr="challenge/deps/collections absent : lancez ansible-galaxy collection "
        "install -r requirements.yml -p challenge/deps/collections --no-deps",
    )
    installees = sorted(
        json.loads(m.read_text())["collection_info"]["namespace"]
        + "."
        + json.loads(m.read_text())["collection_info"]["name"]
        for m in COLLECTIONS_DIR.glob("*/*/MANIFEST.json")
    )
    assert len(installees) >= len(_collections()) >= 1, message(
        en=f"{len(installees)} collection(s) installed in challenge/deps/collections "
        f"({', '.join(installees) or 'none'}) for {len(_collections())} declared.",
        fr=f"{len(installees)} collection(s) installée(s) dans challenge/deps/collections "
        f"({', '.join(installees) or 'aucune'}) pour {len(_collections())} déclarée(s).",
    )
