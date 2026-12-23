"""
Tests pytest+testinfra du challenge « Premier playbook » : httpd sur db1.lab.

Ils valident le playbook écrit par l'apprenant dans
labs/premiers-pas/premier-playbook/challenge/solution.yml.

La page est demandée depuis control-node.lab, pas depuis db1 : le pare-feu ne
filtre pas localhost, et une requête locale répondrait 200 même avec le port
fermé (mesuré avec ansible-core 2.21.7 et firewalld 1.3.4).
"""

import pytest

from conftest import assert_idempotent, lab_host, message

TARGET_HOST = "db1.lab"
CLIENT_HOST = "control-node.lab"
EXPECTED_CONTENT = "Hello from db1.lab, Ansible RHCE 2026"
URL = f"http://{TARGET_HOST}/"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def client():
    return lab_host(CLIENT_HOST)


def test_httpd_installe(host):
    assert host.package("httpd").is_installed, message(
        en=f"httpd is not installed on {TARGET_HOST}.",
        fr=f"httpd n'est pas installé sur {TARGET_HOST}.",
    )


def test_httpd_demarre_et_active(host):
    svc = host.service("httpd")
    assert svc.is_running, message(
        en=f"httpd is not running on {TARGET_HOST}: state: started.",
        fr=f"httpd ne tourne pas sur {TARGET_HOST} : state: started.",
    )
    assert svc.is_enabled, message(
        en=f"httpd is not enabled at boot on {TARGET_HOST}: enabled: true, "
        "which is a different option from state: started.",
        fr=f"httpd n'est pas activé au démarrage sur {TARGET_HOST} : "
        "enabled: true, qui est une option différente de state: started.",
    )


def _http_autorise(host, permanent):
    """Le service http ou le port 80/tcp est-il autorisé dans firewalld ?"""
    option = "--permanent " if permanent else ""
    service = host.run(f"firewall-cmd {option}--query-service=http")
    port = host.run(f"firewall-cmd {option}--query-port=80/tcp")
    return service.rc == 0 or port.rc == 0


def test_http_ouvert_maintenant_et_apres_redemarrage(host):
    """HTTP est autorisé dans la configuration active ET dans la permanente."""
    assert _http_autorise(host, permanent=False), message(
        en=f"HTTP is not allowed in the running firewalld configuration of "
        f"{TARGET_HOST}: the page cannot be reached from another machine.",
        fr=f"HTTP n'est pas autorisé dans la configuration active de firewalld "
        f"sur {TARGET_HOST} : la page est injoignable depuis une autre machine.",
    )
    assert _http_autorise(host, permanent=True), message(
        en=f"HTTP is not allowed in the permanent firewalld configuration of "
        f"{TARGET_HOST}: the rule would be lost at the next reload or reboot.",
        fr=f"HTTP n'est pas autorisé dans la configuration permanente de "
        f"firewalld sur {TARGET_HOST} : la règle serait perdue au prochain "
        "rechargement ou redémarrage.",
    )


def test_page_servie_en_200_depuis_le_control_node(client):
    res = client.run(f"curl -s -o /dev/null -w '%{{http_code}}' --max-time 5 {URL}")
    code = res.stdout.strip()
    assert code == "200", message(
        en=f"From {CLIENT_HOST}, {URL} answers {code or 'nothing'} "
        f"(curl rc={res.rc}), expected 200. rc=7 means the connection was "
        "refused or filtered: httpd stopped, or port 80 closed in firewalld.",
        fr=f"Depuis {CLIENT_HOST}, {URL} répond {code or 'rien'} "
        f"(curl rc={res.rc}), 200 attendu. rc=7 veut dire connexion refusée ou "
        "filtrée : httpd arrêté, ou port 80 fermé dans firewalld.",
    )


def test_contenu_de_la_page(client):
    res = client.run(f"curl -s --max-time 5 {URL}")
    assert EXPECTED_CONTENT in res.stdout, message(
        en=f"The page served by {URL} does not contain '{EXPECTED_CONTENT}'. "
        f"Received: {res.stdout[:200]!r}",
        fr=f"La page servie par {URL} ne contient pas '{EXPECTED_CONTENT}'. "
        f"Reçu : {res.stdout[:200]!r}",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE)."""
    assert_idempotent(__file__)
