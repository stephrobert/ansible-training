#!/usr/bin/env bash
# Refige l'état de base des VM pour l'isolation RAPIDE des labs.
#
# C'EST L'OPÉRATION À LANCER APRÈS TOUT `dsoxlab provision`.
#
# Pourquoi elle est obligatoire : provision recrée les domaines libvirt, et
# Terraform leur attribue un UUID neuf. Or libvirt REFUSE de restaurer un état
# mémoire vers un domaine dont l'UUID diffère, alors que le NOM, lui, n'a pas
# bougé. Les `.mem.save` d'avant le provision sont donc morts sans que rien ne
# le signale : chaque lab tentait un restore voué à l'échec, laissait sa VM
# éteinte, puis attendait 240 s par hôte. Sur 113 labs, la suite paraissait
# figée. Le conftest détecte désormais ce cas et retombe sur un boot complet,
# mais le boot complet coûte des heures sur le catalogue entier : rebaser reste
# la bonne réponse.
#
# À NE PAS CONFONDRE avec `mise run snapshot`, qui pose des snapshots libvirt
# internes (refusés sur nos domaines UEFI/pflash) et ne prépare RIEN pour
# l'isolation des labs.
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${LAB_DIR}"

log() { echo -e "\033[0;34m[rebase]\033[0m $*"; }
ok()  { echo -e "\033[0;32m[OK]\033[0m $*"; }

log "Basing des VM du meta.yml : boot complet puis gel mémoire, comptez quelques minutes."

# Le conftest importe pytest : seul le Python de l'outil dsoxlab l'a. Le
# `python3` de mise ne l'a pas, et `mise run rebase` sortait en
# ModuleNotFoundError. Même choix que `_python_dsoxlab()` de valider-labs.py.
PYTHON=""
if DSOXLAB="$(command -v dsoxlab)"; then
  CANDIDAT="$(dirname "$(readlink -f "${DSOXLAB}")")/python"
  [[ -x "${CANDIDAT}" ]] && PYTHON="${CANDIDAT}"
fi
if [[ -z "${PYTHON}" ]]; then
  echo "dsoxlab introuvable dans le PATH : son Python porte pytest, requis ici." >&2
  exit 1
fi

"${PYTHON}" scripts/rebase_vms.py

ok "VM rebasées : le reset par lab repart en mode rapide."
