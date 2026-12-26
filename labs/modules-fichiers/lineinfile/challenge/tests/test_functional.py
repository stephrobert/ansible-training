"""Tests pytest+testinfra pour le challenge lineinfile (sshd hardening)."""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def _sshd_effectif(host) -> dict:
    """La configuration que sshd CHARGE réellement, via `sshd -T`.

    Les tests lisaient /etc/ssh/sshd_config en cherchant une sous-chaîne. Une
    ligne restée COMMENTÉE les satisfaisait donc : `#MaxAuthTries 3` contient
    « MaxAuthTries 3 ». Le fichier peut aussi être syntaxiquement valide et
    ignoré (Include, Match, dernière occurrence qui gagne).

    `sshd -T` est le critère que le challenge/README annonce depuis toujours
    (ligne 18) sans que rien ne l'exécute. Il rend la config effective, en
    minuscules, une directive par ligne.
    """
    sortie = host.check_output("sshd -T")
    conf = {}
    for ligne in sortie.splitlines():
        if " " in ligne:
            cle, _, valeur = ligne.partition(" ")
            conf.setdefault(cle.lower(), []).append(valeur.strip())
    return conf


def _sshd_config(host) -> str:
    return host.file("/etc/ssh/sshd_config").content_string




def test_permit_root_login_disabled(host):
    _garde_sshd_running(host)
    _garde_sshd_config_valide(host)
    content = _sshd_config(host)
    assert "PermitRootLogin no" in content, message(
        en="sshd_config must contain 'PermitRootLogin no' (lineinfile + regexp + validate).",
        fr="sshd_config doit contenir 'PermitRootLogin no' (lineinfile + regexp + validate).",
    )
    # La ligne commentée d'origine ne doit plus être active
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("PermitRootLogin"):
            assert stripped == "PermitRootLogin no", message(
                en=f"Exactly one PermitRootLogin line expected, found: {stripped}",
                fr=f"Une seule ligne PermitRootLogin attendue, trouvé : {stripped}",
            )


def test_max_auth_tries_3(host):
    """MaxAuthTries doit valoir 3 dans la config EFFECTIVE, pas dans un commentaire."""
    _garde_sshd_running(host)
    _garde_sshd_config_valide(host)
    conf = _sshd_effectif(host)
    assert conf.get("maxauthtries") == ["3"], message(
        en="sshd must load « MaxAuthTries 3 ». Seen in `sshd -T`: "
        f"{conf.get('maxauthtries', 'directive absent')}.\n"
        "A commented line does not count: the loaded configuration is what "
        "matters.",
        fr="sshd doit charger « MaxAuthTries 3 ». Vu dans `sshd -T` : "
        f"{conf.get('maxauthtries', 'directive absente')}.\n"
        "Une ligne commentée ne compte pas : c'est la config chargée qui fait foi.",
    )


# Le setup pose la directive indentée de deux espaces : « garder l'indentation
# existante » se voit donc dans le fichier. Une ligne réécrite en entier
# (line: "MaxAuthTries 3" sans backrefs) la perd.
INDENTATION_SETUP = "  "


def test_max_auth_tries_indentation_kept(host):
    """La ligne MaxAuthTries active garde l'indentation posée par le setup."""
    _garde_sshd_running(host)
    _garde_sshd_config_valide(host)
    actives = [
        ligne for ligne in _sshd_config(host).splitlines()
        if ligne.strip().startswith("MaxAuthTries")
    ]
    assert actives == [f"{INDENTATION_SETUP}MaxAuthTries 3"], message(
        en="sshd_config must hold exactly one active MaxAuthTries line, still "
        f"indented by two spaces: '{INDENTATION_SETUP}MaxAuthTries 3'. Seen: "
        f"{actives or 'no active line'}.\n"
        "Capture the start of the line in the regexp and give it back with "
        "backrefs: true and \\g<1>.",
        fr="sshd_config doit porter une seule ligne MaxAuthTries active, toujours "
        f"indentée de deux espaces : '{INDENTATION_SETUP}MaxAuthTries 3'. Vu : "
        f"{actives or 'aucune ligne active'}.\n"
        "Capture le début de la ligne dans la regexp et rends-le avec "
        "backrefs: true et \\g<1>.",
    )


def test_allow_users_ansible(host):
    """AllowUsers doit être EFFECTIF et porter le compte du lab."""
    _garde_sshd_running(host)
    _garde_sshd_config_valide(host)
    conf = _sshd_effectif(host)
    autorises = " ".join(conf.get("allowusers", [])).split()
    assert autorises == ["ansible"], message(
        en="sshd must load « AllowUsers ansible »: the service account the "
        f"automation connects through. Seen in `sshd -T`: "
        f"{autorises or 'directive absent'}.\n"
        "Careful: restricting to another account (« student » for instance) "
        "LOCKS OUT the Ansible connection, and nobody can drive the VM any "
        "more.",
        fr="sshd doit charger « AllowUsers ansible » : le compte de service par "
        f"lequel l'automatisation se connecte. Vu dans `sshd -T` : "
        f"{autorises or 'directive absente'}.\n"
        "Attention : restreindre à un autre compte (p. ex. « student ») VERROUILLE "
        "la connexion Ansible, plus personne ne peut piloter la VM.",
    )


# Garde-fou : vrai avant tout travail, il ne se compte pas seul. Il est
# joué au début de chaque test d'objectif, si bien qu'un objectif atteint
# en cassant ce que la garde protège ne passe pas.
def _garde_sshd_config_valide(host):
    """sshd -t doit retourner 0 (config syntactiquement valide)."""
    cmd = host.run("sudo sshd -t")
    assert cmd.rc == 0, message(
        en=f"sshd_config is invalid after the changes: {cmd.stderr}. "
        f"Add `validate: 'sshd -t -f %s'` to every lineinfile task.",
        fr=f"sshd_config invalide après modifs : {cmd.stderr}. "
        f"Ajoutez `validate: 'sshd -t -f %s'` à chaque tâche lineinfile.",
    )


# Garde-fou : vrai avant tout travail, il ne se compte pas seul. Il est
# joué au début de chaque test d'objectif, si bien qu'un objectif atteint
# en cassant ce que la garde protège ne passe pas.
def _garde_sshd_running(host):
    svc = host.service("sshd")
    assert svc.is_running, message(
        en="The sshd service must still be active after the changes.",
        fr="Le service sshd doit être actif après les modifs.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
