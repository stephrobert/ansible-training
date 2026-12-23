"""Tests pytest+testinfra pour le challenge argument_specs.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.
"""

import os
import subprocess
from pathlib import Path

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_host, lab_playbook, message

LAB_ROOT = Path(__file__).resolve().parents[2]
TARGET_HOST = "db1.lab"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


def test_nginx_installed(host):
    assert host.package("nginx").is_installed, message(
        en="nginx is not installed: the role did not get as far as its "
           "install task, most likely because argument_specs rejected a "
           "parameter before anything ran.",
        fr="nginx n'est pas installé : le rôle n'est pas allé jusqu'à sa "
           "tâche d'installation, le plus souvent parce qu'argument_specs a "
           "refusé un paramètre avant que rien ne tourne.",
    )


def test_nginx_ecoute_reellement_sur_8090(host):
    """Preuve d'état : nginx tourne ET écoute vraiment sur 8090.

    Un nginx.conf contenant « listen 8090 » ne prouve rien. Le port 8090 n'est
    pas couvert par http_port_t (80, 81, 443, 488, 8008, 8009, 8443, 9000) :
    tant que le rôle ne l'étiquette pas (community.general.seport), SELinux
    refuse le bind et nginx meurt sur « bind() to 0.0.0.0:8090 failed
    (13: Permission denied) », fichier de conf parfait à l'appui.
    C'est donc l'écoute effective qu'on vérifie, pas la configuration.
    """
    svc = host.service("nginx")
    assert svc.is_running, message(
        en="nginx is not running. Most likely cause: the listening port is "
           "not labelled on the SELinux side (the role must set seport with "
           "setype http_port_t BEFORE starting the service).",
        fr="nginx n'est pas démarré. Cause la plus probable : le port "
           "d'écoute n'est pas étiqueté côté SELinux (le rôle doit poser "
           "seport avec setype http_port_t AVANT de démarrer le service).",
    )
    assert host.socket("tcp://0.0.0.0:8090").is_listening, message(
        en="nginx answers on no 0.0.0.0:8090 socket: either "
           "webserver_listen_port=8090 never reached the template, or "
           "SELinux refused the bind on that port.",
        fr="nginx ne répond sur aucun socket 0.0.0.0:8090 : soit "
           "webserver_listen_port=8090 n'a pas été injecté dans le template, "
           "soit SELinux a refusé le bind sur ce port.",
    )


def test_index_contains_validation_message(host):
    f = host.file("/usr/share/nginx/html/index.html")
    assert f.exists, message(
        en="/usr/share/nginx/html/index.html does not exist: the role did "
           "not deploy its page.",
        fr="/usr/share/nginx/html/index.html n'existe pas : le rôle n'a pas "
           "déposé sa page.",
    )
    assert "argument_specs validés" in f.content_string, message(
        en="The page does not carry « argument_specs validés »: the custom "
           "content did not reach the role.",
        fr="La page ne porte pas « argument_specs validés » : le contenu "
           "personnalisé n'a pas atteint le rôle.",
    )


@pytest.fixture(scope="module", autouse=True)
def _precondition_argument_specs_file_present():
    """meta/argument_specs.yml existe dans le rôle (mandatory pour validation auto)."""
    spec_path = LAB_ROOT / "roles/webserver/meta/argument_specs.yml"
    assert spec_path.exists(), message(
        en=f"{spec_path} is missing. Its name and location are imposed: "
           f"Ansible validates automatically only if the file is exactly "
           f"meta/argument_specs.yml inside the role.",
        fr=f"{spec_path} manque. Son nom et son emplacement sont imposés : "
           f"Ansible ne valide automatiquement que si le fichier est "
           f"exactement meta/argument_specs.yml dans le rôle.",
    )
    content = spec_path.read_text()
    assert "argument_specs:" in content, message(
        en="The file does not carry the argument_specs: root key.",
        fr="Le fichier ne porte pas la clé racine argument_specs:.",
    )
    assert "main:" in content, message(
        en="The file declares no main: entry point. The name matches the "
           "role's tasks file: main: validates tasks/main.yml.",
        fr="Le fichier ne déclare aucun point d'entrée main:. Le nom "
           "correspond au fichier de tâches du rôle : main: valide "
           "tasks/main.yml.",
    )


def test_invalid_choice_makes_play_fail():
    """Lancer la solution avec une valeur INVALIDE pour webserver_state doit échouer.

    Le playbook est résolu par lab_playbook (travail de l'apprenant s'il existe,
    sinon référence chiffrée du formateur). Coder en dur challenge/solution.yml
    ne tournait que chez l'apprenant : en mode formateur le fichier n'existe pas
    et le test « passait » son premier assert sur un « could not be found »,
    sans jamais exercer argument_specs.
    """
    playbook, vault_args = lab_playbook(__file__)
    # La référence vit dans solution/, loin des rôles du lab : sans ce chemin,
    # le play échouerait sur « the role 'webserver' was not found », ce qui
    # ferait passer le test pour une raison étrangère à argument_specs.
    env = os.environ.copy()
    env["ANSIBLE_ROLES_PATH"] = str(LAB_ROOT / "roles")
    result = subprocess.run(
        [
            "ansible-playbook",
            *vault_args,
            str(playbook),
            "--extra-vars", "webserver_state=valeur_invalide",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    # On attend un échec (rc != 0) avec le message de validation
    assert result.returncode != 0, message(
        en="argument_specs should have rejected the invalid value and failed "
           "the play. A role that accepts anything validates nothing: the "
           "choices: list is what refuses.",
        fr="argument_specs aurait dû refuser la valeur invalide et faire "
           "échouer le play. Un rôle qui accepte tout ne valide rien : c'est "
           "la liste choices: qui refuse.",
    )
    combined = result.stdout + result.stderr
    assert (
        "valeur_invalide" in combined
        or "argument_errors" in combined
        or "must be one of" in combined
    ), message(
        en=f"The play failed, but not on argument_specs validation: the "
           f"rejection must name the offending value.\n"
           f"stdout: {result.stdout[-500:]}\nstderr: {result.stderr[-500:]}",
        fr=f"Le play a échoué, mais pas sur la validation d'argument_specs : "
           f"le refus doit nommer la valeur fautive.\n"
           f"stdout : {result.stdout[-500:]}\nstderr : {result.stderr[-500:]}",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
