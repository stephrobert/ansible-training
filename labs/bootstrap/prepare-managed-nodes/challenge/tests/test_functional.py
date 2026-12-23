"""
Tests testinfra du lab bootstrap-prepare-managed-nodes.

Ils se connectent aux trois managed nodes (web1, web2, db1) et vérifient l'état
que le playbook de l'apprenant doit converger :

- chronyd démarré et activé au démarrage ;
- firewalld démarré et activé, et SSH toujours autorisé, dans la configuration
  active comme dans la configuration permanente ;
- une seule ligne de /etc/hosts pour control-node.lab, avec son adresse réelle ;
- un second passage du playbook à changed=0.

Le setup du lab arrête chronyd et firewalld et retire la ligne de
control-node.lab : chaque test échoue donc au départ.

SELinux, le fuseau horaire et les paquets ne sont pas notés : l'image les livre
déjà dans l'état voulu, un test sur eux serait vrai avant tout travail.
"""

import re

import pytest

from conftest import assert_idempotent, lab_host, message

MANAGED_NODES = ["web1.lab", "web2.lab", "db1.lab"]
CONTROL_NODE = "control-node.lab"


@pytest.fixture(scope="module")
def adresse_control_node():
    """Adresse IPv4 que control-node.lab porte vraiment, lue sur la machine."""
    sortie = lab_host(CONTROL_NODE).check_output("ip -4 -o addr show scope global")
    m = re.search(r"\binet (\d+\.\d+\.\d+\.\d+)/", sortie)
    assert m, message(
        en=f"No global IPv4 found on {CONTROL_NODE}: {sortie!r}",
        fr=f"Aucune IPv4 globale trouvée sur {CONTROL_NODE} : {sortie!r}",
    )
    return m.group(1)


@pytest.fixture(scope="module", params=MANAGED_NODES)
def host(request):
    return lab_host(request.param)


def test_chronyd_demarre_et_active(host):
    """chronyd tourne et redémarre avec la machine."""
    nom = host.backend.hostname
    chronyd = host.service("chronyd")
    assert chronyd.is_running, message(
        en=f"chronyd is not running on {nom}: state: started.",
        fr=f"chronyd ne tourne pas sur {nom} : state: started.",
    )
    assert chronyd.is_enabled, message(
        en=f"chronyd is not enabled at boot on {nom}: enabled: true, which is "
        "a different option from state: started.",
        fr=f"chronyd n'est pas activé au démarrage sur {nom} : enabled: true, "
        "qui est une option différente de state: started.",
    )


def test_firewalld_actif_et_ssh_autorise(host):
    """firewalld tourne, redémarre avec la machine, et laisse passer SSH.

    Un seul test pour les trois conditions : SSH est déjà autorisé dans la
    configuration permanente au départ, et ce point seul ne doit rapporter
    aucun point.
    """
    nom = host.backend.hostname
    firewalld = host.service("firewalld")
    assert firewalld.is_running, message(
        en=f"firewalld is not running on {nom}: state: started.",
        fr=f"firewalld ne tourne pas sur {nom} : state: started.",
    )
    assert firewalld.is_enabled, message(
        en=f"firewalld is not enabled at boot on {nom}: enabled: true.",
        fr=f"firewalld n'est pas activé au démarrage sur {nom} : enabled: true.",
    )
    actif = host.run("firewall-cmd --query-service=ssh")
    assert actif.rc == 0, message(
        en=f"SSH is not allowed in the running firewalld configuration of "
        f"{nom} (firewall-cmd --query-service=ssh: {actif.stdout.strip()}): "
        "add immediate: true to the ansible.posix.firewalld task.",
        fr=f"SSH n'est pas autorisé dans la configuration active de firewalld "
        f"sur {nom} (firewall-cmd --query-service=ssh : {actif.stdout.strip()}) : "
        "ajoutez immediate: true à la tâche ansible.posix.firewalld.",
    )
    permanent = host.run("firewall-cmd --permanent --query-service=ssh")
    assert permanent.rc == 0, message(
        en=f"SSH is not allowed in the permanent firewalld configuration of "
        f"{nom}: it would be lost at the next reload or reboot. Add "
        "permanent: true to the ansible.posix.firewalld task.",
        fr=f"SSH n'est pas autorisé dans la configuration permanente de "
        f"firewalld sur {nom} : il serait perdu au prochain rechargement ou "
        "redémarrage. Ajoutez permanent: true à la tâche "
        "ansible.posix.firewalld.",
    )


def test_etc_hosts_une_ligne_pour_le_control_node(host, adresse_control_node):
    """/etc/hosts porte une ligne, et une seule, pour control-node.lab."""
    nom = host.backend.hostname
    lignes = [
        ligne.split()
        for ligne in host.file("/etc/hosts").content_string.splitlines()
        if ligne.strip() and not ligne.lstrip().startswith("#")
    ]
    pour_control = [champs for champs in lignes if CONTROL_NODE in champs[1:]]
    assert pour_control, message(
        en=f"No line of /etc/hosts on {nom} names {CONTROL_NODE}: write it "
        "with ansible.builtin.lineinfile.",
        fr=f"Aucune ligne de /etc/hosts sur {nom} ne nomme {CONTROL_NODE} : "
        "écrivez-la avec ansible.builtin.lineinfile.",
    )
    assert len(pour_control) == 1, message(
        en=f"/etc/hosts on {nom} has {len(pour_control)} lines for "
        f"{CONTROL_NODE}, expected one: anchor the regexp of lineinfile so "
        "that a new run replaces the line instead of adding one.",
        fr=f"/etc/hosts sur {nom} a {len(pour_control)} lignes pour "
        f"{CONTROL_NODE}, une seule attendue : ancrez le regexp de lineinfile "
        "pour qu'un nouveau passage remplace la ligne au lieu d'en ajouter une.",
    )
    adresse = pour_control[0][0]
    assert adresse == adresse_control_node, message(
        en=f"/etc/hosts on {nom} maps {CONTROL_NODE} to {adresse}, while the "
        f"machine really carries {adresse_control_node}: take the address from "
        "the facts of control-node.lab in the line of lineinfile.",
        fr=f"/etc/hosts sur {nom} associe {CONTROL_NODE} à {adresse}, alors "
        f"que la machine porte réellement {adresse_control_node} : prenez "
        "l'adresse dans les facts de control-node.lab pour la ligne de "
        "lineinfile.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
