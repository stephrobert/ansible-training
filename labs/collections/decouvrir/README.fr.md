# Découvrir les collections Ansible (FQCN, structure, `ansible-galaxy`)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo.

## 🧠 Rappel

🔗 [**Découvrir les collections Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/collections/)

Une **collection** regroupe des **modules**, des **plugins** (filter, lookup,
inventory…), et parfois des **rôles**, des **playbooks** et de la
documentation.

Chaque ressource se nomme avec un **FQCN** (Fully Qualified Collection Name) :
**`namespace.collection.plugin`**. Exemples : `ansible.builtin.copy`,
`community.general.archive`. La règle `fqcn` d'`ansible-lint` signale tout
module appelé par son nom court.

Ce lab explore des collections **déjà installées** : où elles sont, ce
qu'elles déclarent, comment elles sont rangées, et comment retrouver un module.
Il n'installe rien depuis Galaxy : le serveur public a subi un incident de
sécurité en décembre 2026, et rien ne garantit le contenu qu'il sert
([le billet](https://www.stephane-robert.info/post/ansible-galaxy-compromis/)).

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Lister** les collections installées et leur emplacement
   (`ansible-galaxy collection list`).
2. **Lire** les métadonnées d'une collection installée (`MANIFEST.json`).
3. **Reconnaître** sa structure : `plugins/`, `meta/runtime.yml`, `roles/`.
4. **Lire** `requires_ansible` et les redirections de `meta/runtime.yml`.
5. **Trouver** un module et son FQCN avec `ansible-doc`.
6. **Distinguer** un rôle autonome d'un rôle livré dans une collection.

## 🔧 Préparation

Les collections du dépôt de labs sont déclarées dans son `requirements.yml`,
chacune depuis son dépôt Git, au commit. Si ce n'est pas déjà fait, installez-les
à la racine du dépôt :

```bash
cd $ANSIBLE_TRAINING
ansible-galaxy collection install -r requirements.yml --no-deps
```

Elles s'installent dans `~/.ansible/collections/ansible_collections/`. Les
exercices se font sur votre poste, dans un dossier de travail :

```bash
mkdir -p ~/demo-collections && cd ~/demo-collections
```

## 📚 Exercice 1 : lister les collections installées

```bash
ansible-galaxy collection list
```

Extrait :

```text
# /home/<vous>/.ansible/collections/ansible_collections
Collection        Version
----------------- -------
ansible.posix     2.2.2
community.general 11.4.7
```

Chaque bloc commence par un chemin : la commande parcourt tous les dossiers où
Ansible cherche des collections, et en liste le contenu dossier par dossier.

**À vous.** Votre sortie a-t-elle plusieurs blocs ? Si une même collection
apparaît dans deux blocs, laquelle Ansible charge-t-il ?

<details><summary>Réponse</summary>

Celle du premier dossier dans l'ordre de `collections_path` (variable
`ANSIBLE_COLLECTIONS_PATH`, ou réglage `collections_path` d'`ansible.cfg`).
Les autres sont ignorées, même si leur version est plus récente.

</details>

## 📚 Exercice 2 : lire les métadonnées d'une collection

Vous trouverez dans des tutoriels `ansible-galaxy collection info`. Cette
commande n'existe pas :

```text
ansible-galaxy collection: error: argument COLLECTION_ACTION: invalid choice: 'info' (choose from download, init, build, publish, install, list, verify)
```

Pour une seule collection, `list` accepte son nom :

```bash
ansible-galaxy collection list community.general
```

```text
# /home/<vous>/.ansible/collections/ansible_collections
Collection        Version
----------------- -------
community.general 11.4.7
```

Le reste est sur le disque. Une collection installée porte un `MANIFEST.json`,
écrit à sa construction :

```bash
cd ~/.ansible/collections/ansible_collections/community/general
head -22 MANIFEST.json
```

```text
{
 "collection_info": {
  "namespace": "community",
  "name": "general",
  "version": "11.4.7",
  "authors": [
   "Ansible (https://github.com/ansible)"
  ],
  "readme": "README.md",
  "tags": [
   "community"
  ],
  "description": "The community.general collection is a part of the Ansible package and includes many modules and plugins supported by Ansible community which are not part of more specialized community collections.",
  "license": [],
  "license_file": "COPYING",
  "dependencies": {},
  "repository": "https://github.com/ansible-collections/community.general",
  "documentation": "https://docs.ansible.com/projects/ansible/latest/collections/community/general/",
  "homepage": "https://github.com/ansible-collections/community.general",
  "issues": "https://github.com/ansible-collections/community.general/issues"
 },
```

| Champ | Rôle |
| --- | --- |
| `namespace`, `name` | les deux premiers morceaux du FQCN |
| `version` | la version déclarée par l'auteur |
| `dependencies` | les collections requises, avec leurs contraintes de version |
| `repository` | le dépôt Git source |

**À vous.** Cherchez un `galaxy.yml` dans ce dossier avec `ls galaxy.yml`.
Pourquoi n'y est-il pas ?

<details><summary>Réponse</summary>

`ls` répond `No such file or directory`. `galaxy.yml` est le fichier de
l'auteur, dans le dépôt source. `ansible-galaxy collection build` le lit et
écrit à sa place `MANIFEST.json` (les métadonnées) et `FILES.json` (l'empreinte
de chaque fichier). C'est cette version construite qui s'installe.

</details>

## 📚 Exercice 3 : la structure interne

Toujours dans le dossier de `community.general` :

```bash
ls
ls plugins
```

```text
action
become
cache
callback
connection
doc_fragments
filter
inventory
lookup
modules
module_utils
plugin_utils
test
```

Chaque type de plugin a son sous-dossier dans `plugins/` : les modules dans
`plugins/modules/`, les filtres Jinja2 dans `plugins/filter/`, etc.

**À vous.** Les rôles et les playbooks d'une collection vivent dans `roles/` et
`playbooks/`, à côté de `plugins/`. Que donnent `ls roles` et `ls playbooks`
ici ?

<details><summary>Réponse</summary>

`No such file or directory`, deux fois : `community.general` 11.4.7 ne livre ni
rôle ni playbook, seulement des plugins. Ces deux dossiers sont facultatifs.

</details>

## 📚 Exercice 4 : `meta/runtime.yml`

```bash
head -12 meta/runtime.yml
```

```text
---
# Copyright (c) Ansible Project
# GNU General Public License v3.0+ (see LICENSES/GPL-3.0-or-later.txt or https://www.gnu.org/licenses/gpl-3.0.txt)
# SPDX-License-Identifier: GPL-3.0-or-later
requires_ansible: '>=2.16.0'
action_groups:
  consul:
    - consul_agent_check
    - consul_agent_service
    - consul_auth_method
    - consul_binding_rule
```

`requires_ansible` déclare les versions d'ansible-core que la collection prend
en charge : ici 2.16 et au-delà.

Plus bas, `plugin_routing` dit quoi faire d'un ancien nom de module :

```bash
grep -n -B1 "redirect: community.general.say" meta/runtime.yml
```

```text
95-    osx_say:
96:      redirect: community.general.say
```

Un playbook qui appelle encore `community.general.osx_say` exécute en réalité
`community.general.say`.

**À vous.** Comptez les redirections avec
`grep -c "redirect:" meta/runtime.yml`. Toutes pointent-elles vers
`community.general` ?

<details><summary>Réponse</summary>

143 lignes `redirect:`. Non : certaines envoient vers une autre collection, par
exemple `redirect: community.docker.docker` ou `redirect: community.okd.oc`.
Le module a quitté `community.general`, et le playbook a alors besoin de cette
autre collection pour tourner.

</details>

## 📚 Exercice 5 : trouver un module et son FQCN

Revenez dans votre dossier de travail, et rangez la liste des modules de la
collection dans un fichier :

```bash
cd ~/demo-collections
ansible-doc -l community.general > liste.txt
grep -i archive liste.txt
```

```text
community.general.archive                                  Creates a compre...
```

Le premier mot de la ligne est le FQCN. La documentation du module :

```bash
ansible-doc community.general.archive > doc.txt
head -5 doc.txt
```

```text
> MODULE community.general.archive (/home/<vous>/.ansible/collections/ansible_collections/community/general/plugins/modules/archive.py)

  Creates or extends an archive.
  The source and archive are on the target host, and the archive `is
  not` copied to the controller host.
```

`ansible-doc` lit la collection **installée** : la documentation affichée est
celle de la version que vos playbooks utiliseront.

**À vous.** Combien de lignes compte `liste.txt` (`wc -l liste.txt`) ? Trouvez
le FQCN du module qui gère le fichier `sudoers`.

<details><summary>Réponse</summary>

575 lignes, une par module. `grep -i sudoers liste.txt` donne :

```text
community.general.sudoers                                  Manage sudoers f...
```

Le FQCN est `community.general.sudoers`.

</details>

## 📚 Exercice 6 : rôle autonome ou rôle dans une collection

| Type | Installation | Appel dans un playbook |
| --- | --- | --- |
| **Rôle autonome** | `ansible-galaxy role install` depuis son dépôt Git, au commit | `roles: [geerlingguy.docker]` |
| **Rôle dans une collection** | avec sa collection | `roles: [<namespace>.<collection>.<rôle>]` |

Les rôles d'une collection se listent avec `ansible-doc` :

```bash
ansible-doc -t role -l community.general
```

La commande ne rend rien, avec le code 0 : comme vu à l'exercice 3, cette
collection ne livre aucun rôle.

## 🧹 Nettoyage

```bash
cd ~ && rm -rf ~/demo-collections
```

## 🔍 Observations à noter

- **FQCN** = `namespace.collection.plugin`.
- `ansible-galaxy collection list [<nom>]` liste les collections installées,
  dossier par dossier. `collection info` n'existe pas.
- Une collection installée porte `MANIFEST.json` et `FILES.json`, pas
  `galaxy.yml`.
- `plugins/` range chaque type de plugin dans son sous-dossier. `roles/` et
  `playbooks/` sont facultatifs.
- `meta/runtime.yml` : `requires_ansible` et les redirections d'anciens noms.
- `ansible-doc` documente la version installée.

## 🤔 Questions de réflexion

1. Que se passe-t-il si **deux versions** de `community.general` sont installées
   dans des chemins différents ?
2. Une redirection envoie un ancien module vers une autre collection. Que
   faut-il ajouter au `requirements.yml` du projet ?
3. Comment connaître **toutes** les dépendances d'une collection donnée ?
4. À quoi sert **`build_ignore:`** dans `galaxy.yml` ? (Indice : exclure
   `.git/`, `.venv/`, secrets de tests de l'archive construite).

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md) : produire un fichier
d'inventaire des collections installées, avec **leurs versions**, déposé sur
`db1.lab`.

## 💡 Pour aller plus loin

- Le lab `collections/requirements` : un `requirements.yml` depuis Git, au
  commit.
- `ansible-galaxy collection init` : créer **votre propre collection**.
- `ansible-galaxy collection verify --offline` : contrôler qu'aucun fichier
  installé n'a changé depuis l'installation.

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint labs/collections/decouvrir/challenge/solution.yml
ansible-lint --profile production labs/collections/decouvrir/challenge/solution.yml
```

> 💡 **Astuce** : la règle **`fqcn`** d'ansible-lint signale tout module
> utilisé sans FQCN.
