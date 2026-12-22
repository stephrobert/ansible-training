"""Épreuve A1 : converger un serveur web par un playbook idempotent.

Un test par état attendu, et chacun lit l'état des machines, jamais le
playbook. Les deux tests qui REJOUENT le playbook (idempotence, hôte
injoignable) vérifient d'abord que le parc est servi : sans ce garde-fou, ils
rejoueraient la solution de référence sur un parc vierge et passeraient au
vert à l'état de départ.
"""

import re
import subprocess
from pathlib import Path

from conftest import (
    REPO_ROOT,
    _find_lab_root,
    _inventory_args,
    _lab_key,
    assert_idempotent,
    lab_host,
    lab_playbook,
    message,
)

WEBSERVERS = ["web1.lab", "web2.lab"]
CONTROL_NODE = "control-node.lab"

# Le fichier de variables fourni : deux comptes actifs, un désactivé.
COMPTES_ACTIFS = ["noemie", "bastien"]
COMPTE_DESACTIVE = "karim"

_LAB_ROOT = _find_lab_root(Path(__file__))


def _nginx_sert(host_name):
    """Vrai si nginx tourne sur l'hôte : l'état minimal avant tout rejeu."""
    return lab_host(host_name).service("nginx").is_running


def _exiger_parc_servi():
    """Garde-fou des tests qui rejouent le playbook."""
    absents = [h for h in WEBSERVERS if not _nginx_sert(h)]
    assert not absents, message(
        en=f"nginx is not running on {', '.join(absents)}: converge the "
        "webservers first, this check replays your playbook afterwards.",
        fr=f"nginx ne tourne pas sur {', '.join(absents)} : convergez d'abord "
        "le groupe webservers, ce contrôle rejoue ensuite votre playbook.",
    )


def test_nginx_installe_actif_et_active():
    """P01 : nginx installé, démarré, et lancé au démarrage."""
    for host_name in WEBSERVERS:
        host = lab_host(host_name)
        assert host.package("nginx").is_installed, message(
            en=f"nginx is not installed on {host_name}.",
            fr=f"nginx n'est pas installé sur {host_name}.",
        )
        service = host.service("nginx")
        assert service.is_running, message(
            en=f"nginx is installed but not running on {host_name}.",
            fr=f"nginx est installé mais ne tourne pas sur {host_name}.",
        )
        assert service.is_enabled, message(
            en=f"nginx runs on {host_name} but will not start at boot.",
            fr=f"nginx tourne sur {host_name} mais ne démarrera pas au boot.",
        )


def test_http_ouvert_runtime_et_permanent():
    """P02 : le service http est ouvert maintenant ET après un rechargement."""
    for host_name in WEBSERVERS:
        host = lab_host(host_name)
        assert host.run("firewall-cmd --query-service=http").rc == 0, message(
            en=f"http is not open in the running firewall of {host_name}.",
            fr=f"http n'est pas ouvert dans le pare-feu en cours de {host_name}.",
        )
        permanent = host.run("firewall-cmd --permanent --query-service=http")
        assert permanent.rc == 0, message(
            en=f"http is open on {host_name} but not permanently: it closes "
            "at the next reload.",
            fr=f"http est ouvert sur {host_name} mais pas en permanent : il se "
            "referme au prochain rechargement.",
        )


def test_page_servie_porte_le_nom_d_hote():
    """P03 : la page reçue depuis le control node nomme la machine qui répond."""
    control = lab_host(CONTROL_NODE)
    for host_name in WEBSERVERS:
        court = host_name.split(".")[0]
        autre = next(h for h in WEBSERVERS if h != host_name).split(".")[0]
        reponse = control.run(f"curl -s --max-time 10 http://{host_name}/")
        assert reponse.rc == 0, message(
            en=f"No HTTP answer from {host_name} seen from {CONTROL_NODE} "
            f"(curl rc={reponse.rc}).",
            fr=f"Aucune réponse HTTP de {host_name} vue depuis {CONTROL_NODE} "
            f"(curl rc={reponse.rc}).",
        )
        page = reponse.stdout
        assert re.search(rf"\b{court}\b", page), message(
            en=f"The page served by {host_name} does not contain its host "
            f"name ({court}).",
            fr=f"La page servie par {host_name} ne contient pas son nom "
            f"d'hôte ({court}).",
        )
        assert not re.search(rf"\b{autre}\b", page), message(
            en=f"The page served by {host_name} also names {autre}: each "
            "machine must serve its own name.",
            fr=f"La page servie par {host_name} nomme aussi {autre} : chaque "
            "machine doit servir son propre nom.",
        )


def test_comptes_actifs_seulement():
    """P04 : les comptes actifs existent, le compte désactivé n'existe pas."""
    for host_name in WEBSERVERS:
        host = lab_host(host_name)
        manquants = [
            c for c in COMPTES_ACTIFS if host.run(f"getent passwd {c}").rc != 0
        ]
        assert not manquants, message(
            en=f"Active accounts missing on {host_name}: "
            f"{', '.join(manquants)}.",
            fr=f"Comptes actifs absents sur {host_name} : "
            f"{', '.join(manquants)}.",
        )
        assert host.run(f"getent passwd {COMPTE_DESACTIVE}").rc != 0, message(
            en=f"{COMPTE_DESACTIVE} is disabled in the variables file but "
            f"exists on {host_name}.",
            fr=f"{COMPTE_DESACTIVE} est désactivé dans le fichier de variables "
            f"mais existe sur {host_name}.",
        )


def test_second_passage_sans_changement():
    """P05 : rejoué sur un parc convergé, le playbook ne change rien."""
    _exiger_parc_servi()
    assert_idempotent(__file__)


def test_hote_injoignable_ne_bloque_pas(tmp_path):
    """P06 : un hôte injoignable du groupe ne prive pas les deux autres."""
    _exiger_parc_servi()
    # 192.0.2.10 appartient à TEST-NET-1 (RFC 5737) : aucune machine n'y répond.
    fantome = tmp_path / "fantome.yml"
    fantome.write_text(
        "all:\n"
        "  children:\n"
        "    webservers:\n"
        "      hosts:\n"
        "        fantome.lab:\n"
        "          ansible_host: 192.0.2.10\n"
        "          ansible_ssh_common_args: >-\n"
        "            -o ConnectTimeout=5 -o StrictHostKeyChecking=no\n"
        "            -o UserKnownHostsFile=/dev/null\n",
        encoding="utf-8",
    )
    playbook, vault_args = lab_playbook(__file__)
    lab_name = _lab_key(_LAB_ROOT)
    cmd = [
        "ansible-playbook", *vault_args, str(playbook.relative_to(REPO_ROOT)),
        *_inventory_args(lab_name, _LAB_ROOT), "-i", str(fantome),
    ]
    res = subprocess.run(
        cmd, cwd=REPO_ROOT, capture_output=True, text=True, check=False,
        timeout=900,
    )
    recap = {}
    for line in res.stdout.splitlines():
        m = re.match(
            r"^(\S+)\s*:\s*ok=(\d+)\s+changed=(\d+)\s+unreachable=(\d+)"
            r"\s+failed=(\d+)",
            line.strip(),
        )
        if m:
            recap[m.group(1)] = {
                "ok": int(m.group(2)),
                "unreachable": int(m.group(4)),
                "failed": int(m.group(5)),
            }
    assert recap.get("fantome.lab", {}).get("unreachable", 0) >= 1, message(
        en="The unreachable host was not tried: does your playbook target the "
        "webservers group?\n" + res.stdout[-1500:],
        fr="L'hôte injoignable n'a pas été tenté : votre playbook vise-t-il le "
        "groupe webservers ?\n" + res.stdout[-1500:],
    )
    for host_name in WEBSERVERS:
        etat = recap.get(host_name)
        assert etat and etat["failed"] == 0 and etat["unreachable"] == 0, message(
            en=f"With an unreachable host in the group, {host_name} did not "
            f"finish the play: {etat}.\n" + res.stdout[-1500:],
            fr=f"Avec un hôte injoignable dans le groupe, {host_name} n'est pas "
            f"allé au bout du play : {etat}.\n" + res.stdout[-1500:],
        )
        assert _nginx_sert(host_name), message(
            en=f"nginx no longer runs on {host_name} after this run.",
            fr=f"nginx ne tourne plus sur {host_name} après ce passage.",
        )
