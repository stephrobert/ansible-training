"""Tests pytest+testinfra pour le challenge facts-magic-vars.

Chaque assertion porte un message, et dans les deux langues : c'est le seul
texte que `dsoxlab check` affiche quand un test échoue. Le fichier ne pouvant
pas exister en deux versions, son nom étant imposé par le contrat, il suit le
modèle de `hints.yaml` et porte ses deux langues avec `message(en=, fr=)`.

Le dépôt active un cache de facts (`fact_caching = jsonfile`, 2 h). Avec lui,
un playbook sans le play qui collecte web1 marche quand même, tant que le cache
garde les facts d'une exécution précédente. Deux tests rejouent donc la
solution avec un cache vide, dans un dossier à eux : le cache de l'apprenant
n'est pas touché.
"""

import json
import re
import subprocess
import tempfile

import pytest

from conftest import REPO_ROOT, assert_idempotent, lab_host, message, run_solution

TARGET_HOST = "db1.lab"
SUMMARY_FILE = "/tmp/facts-summary.txt"


@pytest.fixture(scope="module")
def host():
    return lab_host(TARGET_HOST)


@pytest.fixture(scope="module")
def web1_ip():
    """L'adresse réelle de web1, lue sur la machine et jamais codée."""
    ip = lab_host("web1.lab").check_output(
        "ip -4 -o addr show scope global | awk '{print $4}' | cut -d/ -f1 | head -1"
    ).strip()
    assert ip, message(
        en="Could not read web1.lab's address: the test cannot establish what "
           "it should compare against.",
        fr="Impossible de lire l'adresse de web1.lab : le test ne peut pas "
           "établir ce à quoi il devrait comparer.",
    )
    return ip


@pytest.fixture(scope="module")
def empty_cache_run():
    """Rejoue la solution avec un cache de facts vide et rend ce cache.

    Rend `(erreur, noms des facts de web1 en cache)`. `erreur` vaut None si le
    playbook a réussi.

    Le cache se relit par `hostvars`, depuis un ad-hoc sur localhost, et non
    en ouvrant ses fichiers : leur format est interne à ansible-core et a
    changé en 2.21 (`s1_<hôte>`, contenu sous `__payload__`).
    """
    with (
        tempfile.TemporaryDirectory(prefix="fmv-cache-") as cache_dir,
        pytest.MonkeyPatch.context() as mp,
    ):
        mp.setenv("ANSIBLE_CACHE_PLUGIN", "jsonfile")
        mp.setenv("ANSIBLE_CACHE_PLUGIN_CONNECTION", cache_dir)
        try:
            run_solution(__file__, "--flush-cache")
            error = None
        except RuntimeError as exc:
            error = str(exc)
        res = subprocess.run(
            ["ansible", "localhost", "-m", "ansible.builtin.debug", "-a",
             "msg={{ hostvars['web1.lab']['ansible_facts'] | default({}) | list }}"],
            capture_output=True, text=True, cwd=REPO_ROOT, check=False,
        )
    assert res.returncode == 0 and "=>" in res.stdout, message(
        en=f"Could not read the fact cache back.\n{res.stdout}{res.stderr}",
        fr=f"Impossible de relire le cache de facts.\n{res.stdout}{res.stderr}",
    )
    web1_facts = json.loads(res.stdout.split("=>", 1)[1])["msg"]
    return error, web1_facts


def test_summary_file_exists(host):
    assert host.file(SUMMARY_FILE).exists, message(
        en=f"{SUMMARY_FILE} is missing. The summary gathers facts and magic "
           f"variables in a single file, written with copy and content:.",
        fr=f"{SUMMARY_FILE} est absent. Le résumé rassemble facts et "
           f"variables magiques dans un seul fichier, écrit avec copy et "
           f"content:.",
    )


def test_inventory_hostname_resolved(host):
    content = host.file(SUMMARY_FILE).content_string
    assert "db1_hostname=db1.lab" in content, message(
        en="« db1_hostname=db1.lab » is missing. inventory_hostname is a "
           "MAGIC variable: it is the name the inventory uses, and it needs "
           "no gather_facts.",
        fr="« db1_hostname=db1.lab » manque. inventory_hostname est une "
           "variable MAGIQUE : c'est le nom que porte l'inventaire, et elle "
           "n'a besoin d'aucun gather_facts.",
    )


def test_os_fact(host):
    content = host.file(SUMMARY_FILE).content_string
    assert "db1_os=AlmaLinux" in content, message(
        en="« db1_os=AlmaLinux » is missing. ansible_facts['distribution'] is "
           "a FACT, not a magic variable: without fact gathering, it does not "
           "exist.",
        fr="« db1_os=AlmaLinux » manque. ansible_facts['distribution'] est un "
           "FACT, et non une variable magique : sans collecte des facts, il "
           "n'existe pas.",
    )


def test_memory_fact_is_positive_integer(host):
    """db1_memory doit être le fact memtotal_mb, un entier > 0.

    La valeur exacte dépend de la RAM de la VM (elle change au
    reprovisionnement), donc on prouve la FORME : `db1_memory=<entier positif>`,
    ce qui échoue si le fact est absent, vide ou non numérique.
    """
    content = host.file(SUMMARY_FILE).content_string
    m = re.search(r"^db1_memory=(\d+)$", content, re.MULTILINE)
    assert m, message(
        en=f"The summary must carry 'db1_memory=<integer>' (the "
           f"ansible_facts['memtotal_mb'] fact).\nSeen: {content.strip()}",
        fr=f"Le résumé doit contenir 'db1_memory=<entier>' (le fact "
           f"ansible_facts['memtotal_mb']).\nVu : {content.strip()}",
    )
    assert int(m.group(1)) > 0, message(
        en=f"db1_memory must be a strictly positive integer, seen: "
           f"{m.group(1)}",
        fr=f"db1_memory doit être un entier strictement positif, vu : "
           f"{m.group(1)}",
    )


def test_webservers_group_count(host):
    """Le groupe webservers contient 2 hôtes (web1 + web2)."""
    content = host.file(SUMMARY_FILE).content_string
    assert "webservers_count=2" in content, message(
        en="« webservers_count=2 » is missing. groups is a magic variable: "
           "groups['webservers'] | length counts the hosts of a group, even "
           "those the play does not target.",
        fr="« webservers_count=2 » manque. groups est une variable magique : "
           "groups['webservers'] | length compte les hôtes d'un groupe, même "
           "ceux que le play ne vise pas.",
    )


def test_hostvars_web1_ip(host, web1_ip):
    """web1_ip = l'adresse réelle de web1, lue dans ses facts par hostvars.

    L'IP attendue est LUE sur web1, jamais codée : Terraform les attribue, et
    elles changent à chaque reprovisionnement.
    """
    content = host.file(SUMMARY_FILE).content_string
    assert f"web1_ip={web1_ip}" in content, message(
        en=f"The summary must carry web1's address ({web1_ip}), read through "
           f"hostvars['web1.lab'] in web1's facts.\nSeen in the summary: "
           f"{content.strip()}",
        fr=f"Le résumé doit porter l'adresse de web1 ({web1_ip}), lue par "
           f"hostvars['web1.lab'] dans les facts de web1.\nVu dans le "
           f"résumé : {content.strip()}",
    )


def test_summary_survives_empty_fact_cache(host, web1_ip, empty_cache_run):
    """Le playbook collecte lui-même les facts de web1.

    Rejoué avec un cache de facts vide, il doit réussir et réécrire la bonne
    adresse. Sans le play qui collecte web1, il échoue : hostvars ne porte que
    ce qui a été collecté, dans ce run ou dans le cache.
    """
    error, _ = empty_cache_run
    assert error is None, message(
        en="Replayed with an EMPTY fact cache, the playbook fails. On your "
           "machine it may have worked because the repository keeps facts "
           "in a cache for 2 hours (fact_caching in ansible.cfg): web1's "
           "facts came from an earlier run. A first play targeting web1.lab "
           "must collect them. Reproduce with: ansible-playbook <playbook> "
           f"--flush-cache\n{(error or '')[-1500:]}",
        fr="Rejoué avec un cache de facts VIDE, le playbook échoue. Chez vous "
           "il a pu marcher parce que le dépôt garde les facts en cache "
           "pendant 2 heures (fact_caching dans ansible.cfg) : ceux de web1 "
           "venaient d'une exécution précédente. Un premier play qui vise "
           "web1.lab doit les collecter. Pour le reproduire : "
           f"ansible-playbook <playbook> --flush-cache\n{(error or '')[-1500:]}",
    )
    content = host.file(SUMMARY_FILE).content_string
    assert f"web1_ip={web1_ip}" in content, message(
        en=f"Replayed with an empty fact cache, the summary no longer carries "
           f"web1_ip={web1_ip}.\nSeen: {content.strip()}",
        fr=f"Rejoué avec un cache de facts vide, le résumé ne porte plus "
           f"web1_ip={web1_ip}.\nVu : {content.strip()}",
    )


def test_web1_collection_limited_to_network(empty_cache_run):
    """Le play qui collecte web1 limite sa collecte au sous-ensemble network.

    On juge le résultat, pas l'écriture : après le rejeu à cache vide, les
    facts de web1 en cache doivent porter l'adresse (network) et pas la
    mémoire (hardware). ['network'], ['!all', 'network'] et
    ['!all', '!min', 'network'] passent tous les trois.
    """
    error, web1_facts = empty_cache_run
    if error is not None:
        pytest.fail(message(
            en="Not evaluated: the replay with an empty fact cache failed "
               "(see test_summary_survives_empty_fact_cache).",
            fr="Non évalué : le rejeu avec un cache de facts vide a échoué "
               "(voir test_summary_survives_empty_fact_cache).",
        ))
    assert web1_facts, message(
        en="No fact of web1.lab was collected by the playbook. A first play "
           "targeting web1.lab must collect them.",
        fr="Le playbook n'a collecté aucun fact de web1.lab. Un premier play "
           "qui vise web1.lab doit les collecter.",
    )
    assert "default_ipv4" in web1_facts, message(
        en="web1's facts carry no default_ipv4: the collection of web1 must "
           "include the network subset.",
        fr="Les facts de web1 ne portent pas default_ipv4 : la collecte de "
           "web1 doit inclure le sous-ensemble network.",
    )
    assert "memtotal_mb" not in web1_facts, message(
        en="web1's facts carry the memory (memtotal_mb): the play that "
           "collects web1 gathers everything. Limit it with gather_subset to "
           "the network subset: only the address is needed.",
        fr="Les facts de web1 portent la mémoire (memtotal_mb) : le play qui "
           "collecte web1 ramasse tout. Limitez-le avec gather_subset au "
           "sous-ensemble network : seule l'adresse sert.",
    )


def test_solution_idempotente():
    """Le second passage du playbook ne doit rien changer (critère RHCE).

    Un playbook qui rejoue et annonce encore des `changed` n'est pas
    idempotent, même si l'état final paraît correct.
    """
    assert_idempotent(__file__)
