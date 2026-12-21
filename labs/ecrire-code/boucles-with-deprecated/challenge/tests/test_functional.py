"""Tests pytest+testinfra pour le challenge boucles-with-deprecated.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

import re

import pytest
import yaml

from conftest import assert_idempotent, lab_host, lab_solution_text, message

TARGET_HOST = "db1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.mark.parametrize("fruit", ["apple", "banana", "cherry"])
def test_withitems_files(host, fruit):
    f = host.file(f"/tmp/withitems-{fruit}.txt")
    assert f.exists, message(
        en=f"/tmp/withitems-{fruit}.txt is missing. with_items walks a flat "
           f"list and exposes each element as item; loop: does the same "
           f"thing, and is the form to prefer today.",
        fr=f"/tmp/withitems-{fruit}.txt manque. with_items parcourt une liste "
           f"plate et expose chaque élément en item ; loop: fait la même "
           f"chose, et c'est la forme à préférer aujourd'hui.",
    )


def test_withdict_nginx(host):
    f = host.file("/tmp/withdict-nginx.txt")
    assert f.exists, message(
        en="/tmp/withdict-nginx.txt is missing. with_dict walks a mapping and "
           "exposes item.key and item.value, where with_items would hand over "
           "the whole dictionary.",
        fr="/tmp/withdict-nginx.txt manque. with_dict parcourt un "
           "dictionnaire et expose item.key et item.value, là où with_items "
           "rendrait le dictionnaire entier.",
    )
    assert "80" in f.content_string, message(
        en="The file does not carry the port 80: that is item.value, the "
           "name of the file being item.key.",
        fr="Le fichier ne porte pas le port 80 : c'est item.value, le nom du "
           "fichier étant item.key.",
    )


def test_withdict_redis(host):
    f = host.file("/tmp/withdict-redis.txt")
    assert f.exists, message(
        en="/tmp/withdict-redis.txt is missing: the loop only produced part "
           "of the mapping's entries.",
        fr="/tmp/withdict-redis.txt manque : la boucle n'a produit qu'une "
           "partie des entrées du dictionnaire.",
    )
    assert "6379" in f.content_string, message(
        en="The file does not carry the port 6379.",
        fr="Le fichier ne porte pas le port 6379.",
    )


def _taches():
    """Toutes les tâches du playbook en jeu, blocs compris."""
    def ouvrir(taches):
        for tache in taches or []:
            yield tache
            for cle in ("block", "rescue", "always"):
                yield from ouvrir(tache.get(cle))

    plays = yaml.safe_load(lab_solution_text(__file__)) or []
    return [
        tache
        for play in plays
        for cle in ("pre_tasks", "tasks", "post_tasks", "handlers")
        for tache in ouvrir(play.get(cle))
    ]


def test_boucles_ecrites_avec_loop():
    taches = _taches()
    anciennes = sorted({c for t in taches for c in t if c.startswith("with_")})
    assert not anciennes, message(
        en=f"solution.yml still uses {', '.join(anciennes)}. The brief asks "
           f"for loop: only.",
        fr=f"solution.yml emploie encore {', '.join(anciennes)}. L'énoncé "
           f"demande uniquement loop:.",
    )
    boucles = [t for t in taches if "loop" in t]
    assert len(boucles) >= 2, message(
        en=f"solution.yml has {len(boucles)} task(s) with loop:, expected two: "
           f"one for the fruit list, one for the port mapping.",
        fr=f"solution.yml contient {len(boucles)} tâche(s) avec loop:, il en "
           f"faut deux : une pour la liste de fruits, une pour la table des "
           f"ports.",
    )


def _etiquette_utile(tache):
    """Un label qui n'affiche pas l'élément entier."""
    label = str((tache.get("loop_control") or {}).get("label") or "")
    return re.sub(r"\W", "", label) not in ("", "item")


def test_boucle_des_ports_etiquetee():
    # La boucle des fruits se reconnaît à ses fichiers : un label posé sur elle
    # ne répond pas à la demande.
    autres = [t for t in _taches() if "loop" in t and "withitems-" not in str(t)]
    assert any(_etiquette_utile(t) for t in autres), message(
        en="The port mapping loop has no label that prints only the service "
           "name. Without it, the console prints the whole pair on each "
           "iteration: add loop_control with label to that task.",
        fr="La boucle de la table des ports n'a pas de label qui affiche "
           "seulement le nom du service. Sans lui, la console affiche la paire "
           "entière à chaque tour : ajoutez loop_control avec label à cette "
           "tâche.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
