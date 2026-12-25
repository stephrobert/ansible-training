"""Tests pytest+testinfra pour le challenge precedence-variables.

Deux duels sont vérifiés ici, et il faut les deux :

- `winner` : le conftest passe `--extra-vars "winner=extra_vars_wins"`, donc ce
  duel ne prouve QUE le niveau 22. C'est ce que testait la version précédente,
  et c'est pour ça qu'elle n'a jamais attrapé l'erreur du cours : avec
  `--extra-vars` dans la boucle, l'ordre relatif de `vars:` et `vars_files:`
  n'est jamais observé.
- `duel` : personne ne le passe en `--extra-vars`. Il oppose donc directement
  les `vars:` du play (niveau 12) au `vars_files:` (niveau 14), et c'est
  `vars_files` qui doit gagner. C'est le coeur pédagogique du lab, et le
  garde-fou qui empêche le cours de redériver vers l'ordre inverse.
"""

import pytest
import yaml

from conftest import assert_idempotent, lab_host, lab_solution_text, message

TARGET_HOST = "db1.lab"
RESULT_FILE = "/tmp/precedence-result.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def resultat(host):
    """Le fichier de résultat, parsé en dict {variable: valeur}.

    Parsé plutôt que cherché en sous-chaîne : `assert "duel=vars_files" in
    content` passerait aussi sur une ligne `autre_duel=vars_files`, et surtout
    ne distingue pas une variable absente d'une variable fausse.
    """
    fichier = host.file(RESULT_FILE)
    assert fichier.exists, message(
        en=f"{RESULT_FILE} is absent from {TARGET_HOST}. Your solution.yml must "
        "write it with the resolved values of `winner` and `duel`.",
        fr=f"{RESULT_FILE} est absent de {TARGET_HOST}. Votre solution.yml doit le "
        "poser avec les valeurs résolues de `winner` et `duel`.",
    )
    valeurs = {}
    for ligne in fichier.content_string.splitlines():
        if "=" in ligne:
            cle, _, valeur = ligne.partition("=")
            valeurs[cle.strip()] = valeur.strip()
    return valeurs


def test_extra_vars_wins(resultat):
    """--extra-vars (niveau 22) écrase tous les autres niveaux."""
    assert resultat.get("winner") == "extra_vars_wins", message(
        en="--extra-vars (level 22) must beat the play's `vars:` (12) and the "
        f"`vars_files:` (14). Received: winner={resultat.get('winner')!r}",
        fr="--extra-vars (niveau 22) doit gagner sur les `vars:` du play (12) et "
        f"sur le `vars_files:` (14). Reçu : winner={resultat.get('winner')!r}",
    )


def test_vars_files_bat_play_vars(resultat):
    """vars_files: (14) bat les vars: du play (12). LE point du lab.

    Contre-intuitif : on croit spontanément que ce qui est écrit dans le play
    l'emporte sur un fichier chargé à côté. C'est l'inverse, et c'est ce que
    l'EX294 vérifie.
    """
    assert "duel" in resultat, message(
        en=f"The `duel` variable is absent from {RESULT_FILE}. It must be "
        "declared BOTH in the play's `vars:` and in `vars/loader.yml`, then "
        "written into the result file: it is what demonstrates the "
        "`vars_files:` > `vars:` order.",
        fr=f"La variable `duel` est absente de {RESULT_FILE}. Elle doit être "
        "déclarée À LA FOIS dans les `vars:` du play et dans "
        "`vars/loader.yml`, puis écrite dans le fichier de résultat : c'est "
        "elle qui démontre l'ordre `vars_files:` > `vars:`.",
    )
    assert resultat["duel"] == "vars_files", message(
        en="`vars_files:` (level 14) must beat the play's `vars:` (level 12). "
        f"Received: duel={resultat['duel']!r}.\n"
        "If you got 'play_vars', check that `duel` really is defined in "
        "vars/loader.yml AND that the file is loaded by `vars_files:`.",
        fr="`vars_files:` (niveau 14) doit gagner sur les `vars:` du play "
        f"(niveau 12). Reçu : duel={resultat['duel']!r}.\n"
        "Si vous avez obtenu 'play_vars', vérifiez que `duel` est bien défini "
        "dans vars/loader.yml ET que ce fichier est chargé par `vars_files:`.",
    )


def test_play_vars_does_not_win(resultat):
    """Les `vars:` du play (12) ne gagnent aucun des deux duels."""
    perdants = {c: v for c, v in resultat.items() if v == "play_vars"}
    assert not perdants, message(
        en="The play's `vars:` (level 12) are the WEAKEST of the three at play "
        "here: they lose to `vars_files:` (14) as well as to `--extra-vars` "
        f"(22). Yet they win for: {sorted(perdants)}.",
        fr="Les `vars:` du play (niveau 12) sont le niveau le plus FAIBLE des "
        "trois en jeu ici : ils perdent contre `vars_files:` (14) comme contre "
        f"`--extra-vars` (22). Or ils gagnent pour : {sorted(perdants)}.",
    )


def test_vars_files_ne_bat_pas_extra_vars(resultat):
    """vars_files: (14) gagne sur le play, mais jamais sur --extra-vars (22)."""
    assert resultat.get("winner") != "vars_files", message(
        en="`vars_files:` must NOT beat `--extra-vars`: level 22 beats "
        "everything, with no exception.",
        fr="`vars_files:` ne doit PAS gagner sur `--extra-vars` : le niveau 22 "
        "gagne sur tout, sans exception.",
    )


def test_les_deux_variables_sont_declarees_aux_deux_endroits():
    """`winner` et `duel` existent dans les vars: du play ET dans vars/loader.yml.

    Sans ce test, une variable écrite dans le seul loader.yml donne
    `duel=vars_files` sans avoir eu de concurrente : le résultat est juste et
    ne démontre rien.
    """
    plays = yaml.safe_load(lab_solution_text(__file__)) or []
    play = next(
        (p for p in plays if isinstance(p, dict) and p.get("vars_files")), None
    )
    assert play is not None, message(
        en="No play of solution.yml has a `vars_files:` block loading "
        "vars/loader.yml.",
        fr="Aucun play de solution.yml ne porte de bloc `vars_files:` qui "
        "charge vars/loader.yml.",
    )
    fichiers = [str(f) for f in play["vars_files"]]
    assert any(f.endswith("loader.yml") for f in fichiers), message(
        en=f"The play's `vars_files:` must load vars/loader.yml. Received: {fichiers}",
        fr=f"Le `vars_files:` du play doit charger vars/loader.yml. Reçu : {fichiers}",
    )
    variables = play.get("vars") or {}
    cote_play = {cle: variables.get(cle) for cle in ("winner", "duel")}
    assert cote_play == {"winner": "play_vars", "duel": "play_vars"}, message(
        en="The play's `vars:` must define winner: play_vars and duel: "
        f"play_vars. Received: {cote_play}",
        fr="Les `vars:` du play doivent définir winner: play_vars et duel: "
        f"play_vars. Reçu : {cote_play}",
    )
    fichier = yaml.safe_load(lab_solution_text(__file__, "vars/loader.yml")) or {}
    cote_fichier = {cle: fichier.get(cle) for cle in ("winner", "duel")}
    assert cote_fichier == {"winner": "vars_files", "duel": "vars_files"}, message(
        en="challenge/vars/loader.yml must define winner: vars_files and duel: "
        f"vars_files. Received: {cote_fichier}",
        fr="challenge/vars/loader.yml doit définir winner: vars_files et duel: "
        f"vars_files. Reçu : {cote_fichier}",
    )

def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
