"""Fige la base des VM du meta.yml pour l'isolation rapide des labs.

Appelé par `scripts/rebase-vms.sh` avec le Python de dsoxlab : le conftest
importe pytest, que le Python de mise n'a pas.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
c = importlib.import_module("conftest")


def main() -> int:
    fqdns = c._meta_vm_fqdns()
    if not fqdns:
        print("meta.yml ne déclare aucun hôte : rien à rebaser.", file=sys.stderr)
        return 1
    print(f"  hôtes : {', '.join(fqdns)}")
    try:
        c.snapshot_base(fqdns)
    except c.IsolationEteinte as exc:
        print(f"  ÉCHEC : {exc}", file=sys.stderr)
        return 1
    # Vérifie ce qu'on vient d'écrire plutôt que de l'annoncer : un golden dont
    # l'UUID ne correspond pas au domaine est exactement le défaut qu'on répare.
    mauvais = [f for f in fqdns if not c._golden_is_usable(f, c._mem_save_path(f))]
    if mauvais:
        print(f"golden toujours périmé pour : {', '.join(mauvais)}", file=sys.stderr)
        return 1
    print("  golden vérifiés : UUID cohérents, VM revenues en SSH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
