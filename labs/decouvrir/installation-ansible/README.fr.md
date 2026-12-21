# Lab 02 — Installation d'Ansible (vérifier votre poste de contrôle)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Celui-ci se fait **entièrement sur
> votre poste** : aucune VM ni aucun serveur à préparer. Si Ansible n'est pas
> encore installé, la section « Préparation » ci-dessous dit comment faire.

## 🧠 Rappel

🔗 [**Installer Ansible : pipx, mise, dnf, Execution Environment**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/installation-ansible/)

Avant d'écrire le moindre playbook, il faut **un poste de contrôle qui marche** : Ansible installé, les bons binaires dans le `PATH`, les collections principales présentes. Vous allez d'abord **inspecter** votre installation avec quelques commandes, puis réunir ces contrôles dans un petit **script Bash** qui dit si le poste est prêt.

La page du blog présente les **5 méthodes d'installation** recommandées en 2026 :

| Méthode | Pour qui | Commande type |
| --- | --- | --- |
| **`pipx`** | Poste perso (recommandé) | `pipx install --include-deps ansible` |
| **`dnf` / `apt`** | Distro stable | `sudo dnf install ansible` |
| **`mise`** | Plusieurs versions côte à côte | `mise use ansible@latest` |
| **`uv tool install`** | Alternative moderne à pipx | `uv tool install ansible` |
| **Execution Environment** | Reproductibilité totale (cible RHCE 2026) | `ansible-navigator run …` |

Vous n'avez **pas** besoin des 5 sur votre poste — une seule suffit. Mais vous devez savoir laquelle vous utilisez : ça détermine **où** Ansible est installé et **comment** le mettre à jour.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lire `ansible --version` et identifier votre **méthode d'installation**.
2. Vérifier que les **8 binaires standard** Ansible sont dans votre `PATH`.
3. Mesurer combien de **modules** sont accessibles via `ansible-doc`.
4. Confirmer la présence des **collections clés** du repo (`ansible.posix`, `community.general`, `community.libvirt`).
5. Écrire un **script** qui fait ces vérifications à votre place, et le faire noter par `dsoxlab check`.

## 🔧 Préparation

Aucune VM nécessaire — toutes les commandes tournent **sur votre poste de travail** (le control node). Placez-vous à la racine du repo :

```bash
cd $ANSIBLE_TRAINING
```

> 💡 **Si Ansible n'est pas du tout installé** : la page du blog cite `pipx install --include-deps ansible` comme installation rapide, ou `mise install` à la racine du repo qui installe la totalité de la chaîne (Ansible + outils de lint + libvirt). Lancez-la **avant** de continuer.

## 📚 Exercice 1 — Quelle version d'Ansible avez-vous ?

```bash
ansible --version
```

Sortie typique :

```text
ansible [core 2.20.1]
  config file = /home/<vous>/Projets/ansible-training/ansible.cfg
  configured module search path = ['/home/<vous>/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /home/<vous>/.local/share/pipx/venvs/ansible/lib/python3.12/site-packages/ansible
  ansible collection location = /home/<vous>/.ansible/collections:/usr/share/ansible/collections
  executable location = /home/<vous>/.local/bin/ansible
  python version = 3.12.x (...) [GCC 13.3.0] (/home/<vous>/.local/share/pipx/venvs/ansible/bin/python)
  jinja version = 3.1.6
  pyyaml version = 6.0.3 (with libyaml v0.2.5)
```

🔍 **Observation** — trois lignes à analyser :

| Ligne | Ce qu'elle vous dit |
| --- | --- |
| `ansible [core 2.x.y]` | La version d'`ansible-core`. La cible RHCE 2026 attend **`core 2.18+`** (RHEL 9/10). |
| `config file =` | Le `ansible.cfg` chargé. Doit pointer sur **celui du repo** quand vous êtes dedans (`/.../ansible-training/ansible.cfg`). Sinon, vos paramètres locaux ne s'appliqueront pas. |
| `executable location =` | Le **chemin** du binaire. Si c'est `~/.local/bin/ansible` (wrapper qui pointe vers `~/.local/share/pipx/venvs/ansible/...`) → installation pipx. Si `/usr/bin/...` → paquet distro. Si `~/.local/share/mise/shims/...` → mise. C'est ainsi qu'on identifie la méthode. |

## 📚 Exercice 2 — Les 8 binaires standard sont-ils tous présents ?

Ansible n'est pas un seul binaire : c'est une **famille de 8 commandes** que vous utiliserez tour à tour (lab 03 fait le tour). Vérifiez qu'aucune ne manque :

```bash
for bin in ansible ansible-playbook ansible-doc ansible-galaxy \
           ansible-vault ansible-inventory ansible-config ansible-console; do
  command -v "$bin" || echo "$bin MANQUANT"
done
```

🔍 **Observation** : tous les binaires doivent retourner un chemin. Les huit sont livrés avec `ansible-core` : s'il en manque un, par exemple `ansible-vault MANQUANT`, l'installation est cassée. Réinstallez Ansible.

`ansible-lint`, que vous utiliserez dans les labs suivants, ne fait pas partie de cette liste : c'est un outil séparé. `mise install` l'installe avec le reste. Avec pipx, lancez `pipx install ansible-lint`.

## 📚 Exercice 3 — Combien de modules sont disponibles ?

```bash
ansible-doc -l | wc -l
```

🔍 **Observation** : avec `ansible-core` 2.18 et les collections de `requirements.yml`, la commande affiche `863`. Votre nombre peut être différent : il dépend des collections installées. `ansible-core` seul n'apporte qu'environ 70 modules, ceux de `ansible.builtin`.

Si vous obtenez **moins de 100 modules**, il manque des collections. Lancez `ansible-galaxy collection install -r requirements.yml` à la racine du repo.

## 📚 Exercice 4 — Les collections clés sont-elles installées ?

Le repo dépend de 3 collections (déclarées dans `requirements.yml`) :

```bash
ansible-galaxy collection list | grep -E "ansible.posix|community.general|community.libvirt"
```

Sortie attendue (extrait) :

```text
ansible.posix             2.2.2
community.general         11.4.7
community.libvirt         2.2.0
```

🔍 **Observation** :

- **`ansible.posix`** : modules POSIX standard (`firewalld`, `mount`, `selinux`, `sysctl`). Indispensable pour les labs serveurs.
- **`community.general`** : très large — utilitaires (`timezone`, `archive`, `pacman`, etc.).
- **`community.libvirt`** : utilisé par l'infra de provisioning du repo (création des VMs).

Si l'une manque :

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml
```

## 📚 Exercice 5 — Lancer les tests du lab

Vous avez fait les 4 vérifications à la main. Le challenge vous demandera de les écrire dans un script, et `dsoxlab check` notera ce script. Lancez les tests une première fois, avant de l'écrire. `dsoxlab run` prépare le lab et ouvre une session, que vous quittez par `exit` :

```bash
dsoxlab run decouvrir-installation-ansible
exit
dsoxlab check decouvrir-installation-ansible
```

Début et fin de ce que `dsoxlab check` affiche :

```text
ℹ Validation de decouvrir-installation-ansible…
  ✘ test_functional.py::test_solution_script_exists  (FAILED)
  ✘ test_functional.py::test_solution_script_executable  (FAILED)
  ✘ test_functional.py::test_solution_script_uses_set_eu  (FAILED)
  ✘ test_functional.py::test_solution_script_checks_ansible_version  (FAILED)
  ✘ test_functional.py::test_solution_script_checks_binaries  (FAILED)
  ✘ test_functional.py::test_solution_script_checks_modules_count  (FAILED)
  ✘ test_functional.py::test_solution_script_checks_collections  (FAILED)
  ✘ test_functional.py::test_solution_script_returns_zero  (FAILED)
...
╭─ Résultat : decouvrir-installation-ansible ─╮
│  0 / 100 pts                                │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests            │
╰─────────────────────────────────────────────╯
```

🔍 **Observation** : `0 / 100` est normal ici, le script n'existe pas encore. Chaque ligne nomme un point que les tests vérifient. Votre installation, elle, n'est pas en cause.

## 🔍 Observations à noter

- `ansible-core` ≠ `ansible` : `core` est le moteur (modules `ansible.builtin.*`), `ansible` est le metapackage qui ajoute les collections de base.
- Le `executable location =` de `ansible --version` est l'**indicateur n°1** de votre méthode d'installation. Mémorisez-le, c'est la première chose à regarder en cas de problème.
- `ansible.cfg` est cherché dans cet ordre : **(1)** variable d'env `ANSIBLE_CONFIG`, **(2)** `./ansible.cfg`, **(3)** `~/.ansible.cfg`, **(4)** `/etc/ansible/ansible.cfg`. Le premier trouvé gagne — pas de fusion. C'est pour ça qu'il faut **lancer Ansible depuis la racine du repo**.
- Une collection est **versionnée** (ex: `ansible.posix 2.2.2`). Mettre à jour Ansible n'upgrade **pas** automatiquement les collections — il faut `ansible-galaxy collection install --upgrade`.

## 🤔 Questions de réflexion

1. Vous travaillez sur 3 projets : un projet RHCE 2026 qui exige `ansible-core 2.18+`, un projet legacy qui plante au-delà de `core 2.14`, et un projet expérimental sur `core 2.20`. Quelle méthode d'installation choisissez-vous, et pourquoi ?

2. Un collègue vous dit : « Mon `ansible --version` montre `core 2.16` mais j'ai bien `pipx install ansible` dans la commande la plus récente ». Quelle est la première hypothèse à vérifier ?

3. Pourquoi est-il important que `config file =` pointe sur le `ansible.cfg` du repo, et pas sur `~/.ansible.cfg` ou `/etc/ansible/ansible.cfg` ? Quel paramètre du repo serait perdu sinon ?

## 🚀 Challenge final

Le challenge ([`challenge/README.md`](challenge/README.md)) demande d'écrire le script `challenge/solution.sh`, qui automatise les 4 vérifications avec un **exit code clair** : 0 si tout va bien, 1 sinon. C'est le genre de contrôle qu'on place dans un job CI.

Quand il est écrit et exécutable, relancez les tests :

```bash
dsoxlab check decouvrir-installation-ansible
```

```text
ℹ Validation de decouvrir-installation-ansible…
  ✔ test_functional.py::test_solution_script_exists
  ✔ test_functional.py::test_solution_script_executable
  ✔ test_functional.py::test_solution_script_uses_set_eu
  ✔ test_functional.py::test_solution_script_checks_ansible_version
  ✔ test_functional.py::test_solution_script_checks_binaries
  ✔ test_functional.py::test_solution_script_checks_modules_count
  ✔ test_functional.py::test_solution_script_checks_collections
  ✔ test_functional.py::test_solution_script_returns_zero
...
╭─ Résultat : decouvrir-installation-ansible ─╮
│  100 / 100 pts                              │
│  ████████████████████  8/8 tests            │
╰─────────────────────────────────────────────╯
```

## 💡 Pour aller plus loin

- **Tester `mise`** : créez un `.tool-versions` dans un dossier de test contenant `ansible 2.18.0`, entrez dans le dossier, et vérifiez que `ansible --version` bascule automatiquement sur cette version.
- **Tester un Execution Environment** : suivez la section EE de la page du blog pour construire un EE avec `ansible-builder` puis lancer un playbook via `ansible-navigator run playbook.yml --mode stdout`. Comparez le résultat avec votre install locale — c'est l'approche de référence pour la RHCE 2026 (reproductibilité totale via image OCI).
- **Auditer la configuration active** : `ansible-config dump --only-changed` montre uniquement les paramètres qui diffèrent des défauts. Utile pour comprendre ce que le `ansible.cfg` du repo modifie réellement.
