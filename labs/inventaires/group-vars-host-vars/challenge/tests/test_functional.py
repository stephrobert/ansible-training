"""Tests pytest+testinfra pour le challenge group_vars/host_vars.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.

Deux preuves, et il faut les deux :

1. l'inventaire : `ansible-inventory --host` résout `app_port` à trois valeurs,
   et ces valeurs viennent de fichiers rangés dans `group_vars/` et
   `host_vars/`, à côté du `hosts.yml` livré. L'inventaire en jeu est celui de
   l'apprenant s'il a écrit ses fichiers de variables, la référence chiffrée
   sinon (`lab_inventory_args`) ;
2. les machines : le marqueur posé par le playbook porte, ligne exacte, la
   valeur résolue pour chaque hôte. Comparer la ligne entière, et non chercher
   « 80 » dans le texte : « 8080 » contient « 80 ».
"""

import json
import subprocess
from pathlib import Path

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_host, lab_inventory_args, message

ATTENDU = {"web1.lab": 9090, "web2.lab": 8080, "db1.lab": 80}


def _ligne(hote):
    return f"port resolu pour {hote} : {ATTENDU[hote]}"


def _marqueur(hote):
    f = lab_host(hote).file(f"/tmp/lab55-port-{hote}.txt")
    assert f.exists, message(
        en=f"/tmp/lab55-port-{hote}.txt is missing on {hote}. Each host writes "
           f"its own marker: the name depends on inventory_hostname.",
        fr=f"/tmp/lab55-port-{hote}.txt est absent de {hote}. Chaque hôte "
           f"écrit son propre marqueur : le nom dépend d'inventory_hostname.",
    )
    return f


def _dossier_inventaire():
    args = lab_inventory_args(__file__)
    return REPO_ROOT / args[args.index("-i") + 1]


def _variables(hote):
    res = subprocess.run(
        ["ansible-inventory", *lab_inventory_args(__file__), "--host", hote],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0, message(
        en=f"ansible-inventory --host {hote} failed:\n{res.stderr.strip()}",
        fr=f"ansible-inventory --host {hote} a échoué :\n{res.stderr.strip()}",
    )
    return json.loads(res.stdout)


def _present(dossier: Path, nom: str) -> bool:
    """`<nom>.yml`, `<nom>.yaml` ou un dossier `<nom>/` : Ansible lit les trois."""
    return any((dossier / f"{nom}{ext}").exists() for ext in (".yml", ".yaml", ""))


def test_trois_fichiers_de_variables():
    """La valeur est rangée sur les trois niveaux, dans des fichiers à côté de hosts.yml."""
    inventaire = _dossier_inventaire()
    manquants = [
        chemin for chemin, present in (
            ("group_vars/all.yml", _present(inventaire / "group_vars", "all")),
            ("group_vars/webservers.yml", _present(inventaire / "group_vars", "webservers")),
            ("host_vars/web1.lab.yml", _present(inventaire / "host_vars", "web1.lab")),
        ) if not present
    ]
    assert not manquants, message(
        en=f"Missing next to inventory/hosts.yml: {', '.join(manquants)}. The "
           f"mission puts the default, the web tier value and the web1.lab "
           f"value in three files that Ansible loads by itself.",
        fr=f"Absent à côté d'inventory/hosts.yml : {', '.join(manquants)}. La "
           f"mission range la valeur par défaut, celle du tier web et celle de "
           f"web1.lab dans trois fichiers qu'Ansible charge de lui-même.",
    )


@pytest.mark.parametrize("hote", sorted(ATTENDU))
def test_inventaire_resout_le_port(hote):
    """`ansible-inventory --host` donne la valeur du niveau le plus précis."""
    valeur = _variables(hote).get("app_port")
    assert valeur == ATTENDU[hote], message(
        en=f"ansible-inventory --host {hote} resolves app_port to {valeur!r}, "
           f"expected {ATTENDU[hote]}. web1.lab takes its host value, web2.lab "
           f"the web tier value, db1.lab the default.",
        fr=f"ansible-inventory --host {hote} résout app_port à {valeur!r}, "
           f"attendu {ATTENDU[hote]}. web1.lab prend sa valeur d'hôte, web2.lab "
           f"celle du tier web, db1.lab la valeur par défaut.",
    )


@pytest.mark.parametrize("hote", sorted(ATTENDU))
def test_marqueur_porte_la_valeur_resolue(hote):
    """Le marqueur de chaque hôte porte, ligne exacte, le port résolu pour lui."""
    f = _marqueur(hote)
    contenu = f.content_string.strip()
    assert contenu == _ligne(hote), message(
        en=f"The marker on {hote} reads « {contenu[:80]} », expected "
           f"« {_ligne(hote)} ». The playbook writes the value resolved for "
           f"the current host, nothing typed by hand.",
        fr=f"Le marqueur de {hote} contient « {contenu[:80]} », attendu "
           f"« {_ligne(hote)} ». Le playbook écrit la valeur résolue pour "
           f"l'hôte courant, rien de tapé à la main.",
    )
    assert f.mode == 0o644, message(
        en=f"The marker on {hote} is {oct(f.mode)}, expected 0644.",
        fr=f"Le marqueur de {hote} est en {oct(f.mode)}, attendu 0644.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
