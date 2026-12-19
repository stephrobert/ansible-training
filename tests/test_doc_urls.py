"""Vérifie que le `doc_url` de chaque lab pointe une page qui répond.

`dsoxlab validate-structure` impose qu'un `doc_url` existe et soit en http(s).
Avec `--check-urls`, il vérifie aussi que la page répond. Une page renommée ou
déplacée côté site laisse sinon un lien mort que rien ne signale, et
l'apprenant tombe sur un 404 au moment où il cherche le cours.

Ce test délègue la vérification à dsoxlab au lieu de faire ses propres
requêtes. Le pare-feu du site reconnaît le contrôle de dsoxlab (son
User-Agent, son débit limité à 5 requêtes par seconde, HEAD d'abord) : un
contrôle maison, avec un autre User-Agent, se ferait bloquer ou compter comme
un robot inconnu.

Ce qui fait échouer : une page qui répond par un code d'erreur (404, 410,
500…). Ce qui ne fait pas échouer : une page que dsoxlab n'a pas pu lire
(réseau coupé, blocage du pare-feu, limite de débit). Ces cas ne disent rien
du lab ; ils s'affichent en avertissement, et le test est sauté si aucune page
n'a pu être lue.

Le test prouve qu'une page répond, pas qu'elle traite le sujet du lab. Une
relecture reste nécessaire quand on change un `doc_url`.

**Ce module n'est pas collecté par la suite normale** : `testpaths = ["labs"]`
dans `pyproject.toml` limite la collecte aux challenges. Il sort sur le réseau
et échouerait pendant une indisponibilité du site, ce qui n'a rien à voir avec
la justesse des labs. C'est aussi pourquoi il n'est câblé en aucun hook
`pre-commit`.

On le lance explicitement, typiquement après une refonte du site :

    pytest tests/test_doc_urls.py -v

Une page écrite mais pas encore publiée sort logiquement en 404 : dans ce cas,
c'est le déploiement qu'il faut attendre, pas le `doc_url` qu'il faut changer.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import warnings
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).parent.parent.resolve()

#: La clé que dsoxlab donne à une page qui répond par un code d'erreur.
CLE_LIEN_MORT = "content_doc_url_status"

#: Assez pour une centaine de pages à 5 requêtes par seconde, avec les
#: réessais : le contrôle a pris 25 secondes sur ce dépôt.
DELAI = 600


def _rapport() -> dict[str, Any]:
    """Le rapport JSON de `dsoxlab validate-structure --check-urls`."""
    dsoxlab = shutil.which("dsoxlab")
    if dsoxlab is None:
        pytest.fail(
            "dsoxlab est introuvable dans le PATH : ce test ne peut rien vérifier. "
            "Installez-le avec `uv tool install dsoxlab`."
        )
    env = {**os.environ, "LAB_HOME": str(REPO_ROOT)}
    resultat = subprocess.run(
        [dsoxlab, "validate-structure", "--check-urls", "--json"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=DELAI,
        check=False,
    )
    # 0 : tout va bien ; 1 : au moins une anomalie. Tout autre code est une
    # panne de dsoxlab, pas un verdict sur les liens.
    assert resultat.returncode in (0, 1), (
        f"dsoxlab validate-structure sort en {resultat.returncode}.\n"
        f"stderr : {resultat.stderr[-2000:]}"
    )
    try:
        document: dict[str, Any] = json.loads(resultat.stdout)
    except json.JSONDecodeError:
        pytest.fail(f"sortie JSON illisible :\n{resultat.stdout[-2000:]}")
    return document


@pytest.fixture(scope="module")
def rapport() -> dict[str, Any]:
    return _rapport()


def test_les_doc_url_ont_ete_verifies(rapport: dict[str, Any]) -> None:
    """Garde-fou : sans vérification réelle, le test suivant serait vert à vide."""
    assert rapport["doc_urls_checked"] is True, (
        "dsoxlab n'a pas vérifié les doc_url : l'option --check-urls n'a pas joué."
    )
    assert rapport["labs_checked"] > 0, "aucun lab examiné : la découverte est cassée"


def test_aucun_doc_url_ne_rend_une_erreur(rapport: dict[str, Any]) -> None:
    non_verifies = rapport["doc_urls_unreachable"]
    for entree in non_verifies:
        warnings.warn(
            f"{entree['lab']} : {entree['url']} non vérifiée ({entree['key']})",
            stacklevel=1,
        )
    if non_verifies and len(non_verifies) >= rapport["labs_checked"]:
        pytest.skip("aucune page n'a pu être lue : réseau ou pare-feu, pas les labs")

    morts = [i for i in rapport["issues"] if i["key"] == CLE_LIEN_MORT]
    detail = "\n".join(
        f"  {i['lab']} : HTTP {i['params'].get('code')} sur {i['params'].get('url')}"
        for i in morts
    )
    assert not morts, (
        f"{len(morts)} doc_url rendent une erreur :\n{detail}\n"
        "Soit la page a été renommée ou déplacée côté site et le doc_url doit "
        "suivre, soit elle est écrite mais pas encore publiée, et il faut "
        "attendre le déploiement."
    )
