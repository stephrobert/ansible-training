# Installer Ansible et vérifier son poste de contrôle

## 🧠 Rappel

🔗 [**Installer Ansible : pipx, mise, dnf, Execution Environment**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/installation-ansible/)

Ansible s'installe sur une seule machine, celle d'où vous pilotez vos
serveurs : le poste de contrôle (control node). Ici, c'est votre poste.

Ce lab n'installe rien. Il ouvre un terminal sur votre poste, et c'est vous qui
installez Ansible. Les commandes de ce cours marchent aussi en dehors du lab.

La leçon compare cinq méthodes d'installation. Ce cours en suit une seule,
celle de la formation : `ansible-core` 2.21.7 installé avec `pipx`. Si
`ansible --version` affiche déjà `ansible [core 2.21.7]` sur votre poste,
passez directement à l'exercice 2.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Installer `ansible-core` 2.21.7 avec `pipx`.
2. Lire `ansible --version` : la version, le fichier de configuration chargé et
   la méthode d'installation.
3. Vérifier que les huit commandes d'Ansible sont dans votre `PATH`.
4. Compter les modules disponibles avec `ansible-doc`.
5. Installer les collections du dépôt depuis son `requirements.yml`, puis les
   vérifier.

## 🔧 Ouvrir le lab

Ouvrez le lab en premier. Tout le cours se joue dans le terminal qu'il ouvre :

```bash
dsoxlab run decouvrir-installation-ansible
```

```text
ℹ Démarrage du lab decouvrir-installation-ansible (runtime: shell)…
✔ Lab decouvrir-installation-ansible prêt. Vous êtes dans challenge/work/, votre
répertoire de travail isolé.
```

Vous êtes dans le dossier `challenge/work` du lab. `exit` ferme ce terminal, et
la même commande `dsoxlab run` vous y ramène.

## 📚 Exercice 1 : installer Ansible avec pipx

**Prédisez** ce que répond `command -v ansible` sur un poste sans Ansible,
puis lancez-la. Elle n'affiche rien : `command -v` donne le chemin d'une
commande trouvée, et se tait sinon. Son code retour le confirme :

```bash
command -v ansible
echo $?
```

```text
1
```

`pipx` installe chaque outil Python dans son propre environnement et place ses
commandes dans `~/.local/bin`. Installez-le avec le gestionnaire de paquets de
votre système. Mettez d'abord à jour la liste des paquets : sur une machine
neuve, apt ne connaît pas encore `pipx` et répond « Unable to locate package ».

```bash
sudo apt update               # Ubuntu 24.04, Debian 13
sudo apt install -y pipx
```

Sur AlmaLinux 10, c'est `sudo dnf install -y pipx`, avec le dépôt EPEL activé.
Pour un autre système, suivez l'onglet qui lui correspond dans la leçon.

Demandez ensuite à `pipx` de mettre son dossier dans votre `PATH` :

```bash
pipx ensurepath
```

```text
/home/<vous>/.local/bin is already in PATH.

⚠️  All pipx binary directories have been added to PATH. If you are sure you want to proceed,
try again with the '--force' flag.

Otherwise pipx is ready to go! ✨ 🌟 ✨
```

Le dossier y est déjà, parce que `dsoxlab` s'y trouve aussi. Si `pipx` vous
répond au contraire qu'il l'a ajouté, tapez `exit`, ouvrez un nouveau terminal,
puis relancez `dsoxlab run decouvrir-installation-ansible`.

**Installez** maintenant `ansible-core` en version 2.21.7. La version s'écrit
après le nom du paquet, séparée par `==` :

```bash
pipx install ansible-core==2.21.7
```

La fin de la sortie liste les commandes installées :

```text
  installed package ansible-core 2.21.7, installed using Python 3.12.3
  These apps are now globally available
    - ansible
    - ansible-config
    - ansible-console
    - ansible-doc
    - ansible-galaxy
    - ansible-inventory
    - ansible-playbook
    - ansible-pull
    - ansible-test
    - ansible-vault
done! ✨ 🌟 ✨
```

**Comptez-les** : `ansible-core` installe dix commandes. Le lab en vérifie
huit, celles que vous utiliserez dans la formation. `ansible-pull` et
`ansible-test` servent à d'autres usages.

## 📚 Exercice 2 : lire `ansible --version`

```bash
ansible --version
```

```text
/home/<vous>/.local/share/pipx/venvs/ansible-core/lib/python3.12/site-packages/ansible/_internal/_ssh/_ssh_agent.py:18: CryptographyDeprecationWarning: DSA is deprecated and support will be removed in a future release. Use a more modern signature algorithm.
  from cryptography.hazmat.primitives.asymmetric.dsa import (
ansible [core 2.21.7]
  config file = None
  configured module search path = ['/home/<vous>/.ansible/plugins/modules', '/usr/share/ansible/plugins/modules']
  ansible python module location = /home/<vous>/.local/share/pipx/venvs/ansible-core/lib/python3.12/site-packages/ansible
  ansible collection location = /home/<vous>/.ansible/collections:/usr/share/ansible/collections
  executable location = /home/<vous>/.local/bin/ansible
  python version = 3.12.3 (…) (/home/<vous>/.local/share/pipx/venvs/ansible-core/bin/python)
  jinja version = 3.1.6
  pyyaml version = 6.0.5 (with libyaml v0.2.6)
```

Les deux premières lignes ne sont pas une panne. L'avertissement
`CryptographyDeprecationWarning` vient de la bibliothèque Python `cryptography`,
qui annonce la fin d'un ancien algorithme qu'Ansible charge encore. Il revient
au début de chaque commande `ansible*` et n'empêche rien. Le correctif est suivi
par Ansible dans le ticket
[ansible/ansible#88014](https://github.com/ansible/ansible/issues/88014).

Trois lignes disent l'essentiel :

| Ligne | Ce qu'elle vous dit |
| --- | --- |
| `ansible [core 2.21.7]` | La version du moteur, celle de la formation. |
| `config file` | Le fichier `ansible.cfg` chargé. Ici `None` : aucun. |
| `executable location` | Le chemin de la commande, donc la méthode d'installation : `~/.local/bin/ansible` avec `pipx`, `/usr/bin/ansible` avec un paquet de la distribution. |

Ansible cherche son `ansible.cfg` dans cet ordre, et prend le premier trouvé :
la variable `ANSIBLE_CONFIG`, puis `./ansible.cfg` dans le dossier courant,
puis `~/.ansible.cfg`, puis `/etc/ansible/ansible.cfg`. Le dépôt de labs a son
`ansible.cfg` à sa racine. Dans `challenge/work`, aucun des quatre n'existe.

**Trouvez** la racine du dépôt de labs. `dsoxlab catalog list` l'affiche, dans
la colonne `Chemin` du tableau « Catalogues installés » :

```text
┃ Identifiant ┃ Actif ┃ Chemin                                              ┃
│ ansible     │   ✔   │ /home/<vous>/.local/share/dsoxlab/catalogs/ansible │
```

Si vous jouez le lab depuis un clone du dépôt, la racine est le dossier de ce
clone. Placez-vous à la racine avec `cd`, relancez `ansible --version`, et
**comparez** la ligne `config file` :

```text
ansible [core 2.21.7]
  config file = /home/<vous>/.local/share/dsoxlab/catalogs/ansible/ansible.cfg
```

C'est pour cela qu'on lance Ansible depuis la racine d'un projet : ses réglages
n'y sont lus que là. Revenez dans `challenge/work` avec `cd -`, qui ramène au
dossier précédent.

## 📚 Exercice 3 : les huit commandes

`command -v` accepte plusieurs noms et affiche une ligne par commande trouvée :

```bash
command -v ansible ansible-playbook ansible-doc ansible-galaxy ansible-vault ansible-inventory ansible-config ansible-console
```

```text
/home/<vous>/.local/bin/ansible
/home/<vous>/.local/bin/ansible-playbook
/home/<vous>/.local/bin/ansible-doc
/home/<vous>/.local/bin/ansible-galaxy
/home/<vous>/.local/bin/ansible-vault
/home/<vous>/.local/bin/ansible-inventory
/home/<vous>/.local/bin/ansible-config
/home/<vous>/.local/bin/ansible-console
```

Comptez huit lignes. S'il en manque une ou deux, l'installation est
incomplète : réinstallez avec `pipx reinstall ansible-core`. Si aucune ne
s'affiche, c'est `~/.local/bin` qui manque dans le `PATH` : lancez
`pipx ensurepath`, puis ouvrez un nouveau terminal.

**Prédisez** le résultat de `command -v ansible-lint`, puis vérifiez avec
`echo $?`. Rien ne s'affiche et le code retour vaut `1`. `ansible-lint`, qui
relit vos playbooks dans d'autres labs, est un outil séparé : `ansible-core` ne
l'installe pas. Il s'ajoute avec `pipx install ansible-lint==26.11.1` quand
vous en avez besoin.

## 📚 Exercice 4 : combien de modules ?

Un module est l'action qu'Ansible exécute sur une machine : copier un fichier,
installer un paquet, démarrer un service. `ansible-doc -l` les liste, un par
ligne, et `wc -l` compte les lignes :

```bash
ansible-doc -l | wc -l
```

```text
71
```

Avant le nombre, l'avertissement `CryptographyDeprecationWarning` revient, avec
une ligne `[WARNING]: Collection at '…/_protomatter' does not have a
MANIFEST.json file…`. Elle concerne une collection interne d'Ansible et n'a pas
d'effet. Ces lignes ne sont pas comptées : elles sortent sur la sortie
d'erreur, et le tube `|` ne transmet à `wc` que la sortie normale.

`ansible-core` seul apporte environ 70 modules, ceux de `ansible.builtin`. Les
autres viennent des collections, que vous installez à l'exercice suivant.

## 📚 Exercice 5 : les collections du dépôt

Une collection est un paquet de modules publié dans un dépôt Git, avec son
propre numéro de version. Listez celles que vous avez :

```bash
ansible-galaxy collection list
```

```text
[WARNING]: None of the provided paths were usable. Please specify a valid path with --collections-path.
```

Aucune. Le dépôt de labs déclare les siennes dans le fichier `requirements.yml`,
à sa racine. Placez-vous à la racine et **trouvez** combien il en déclare :
chaque collection y occupe une ligne `- name:` :

```bash
grep name: requirements.yml
```

```text
  - name: https://github.com/ansible-collections/ansible.posix.git
  - name: https://github.com/ansible-collections/community.general.git
  - name: https://github.com/ansible-collections/ansible.utils.git
  - name: https://github.com/ansible-collections/ansible.netcommon.git
  - name: https://github.com/ansible-collections/community.libvirt.git
  - name: https://github.com/containers/ansible-podman-collections.git
  - name: https://github.com/ansible-collections/community.hashi_vault.git
  - name: https://github.com/passbolt/lab-passbolt-ansible-collection.git
```

Chaque collection est désignée par son dépôt Git, et non par son nom sur
Ansible Galaxy, le site public de partage des collections. Ouvrez le fichier :
chaque entrée porte aussi un `version:`, l'identifiant exact d'un commit. Le
dépôt installe donc toujours le code qui a servi à valider les labs.

Installez-les toutes d'un coup. Comptez moins d'une minute, le temps de les
télécharger :

```bash
ansible-galaxy collection install -r requirements.yml --no-deps
```

`--no-deps` empêche `ansible-galaxy` d'aller chercher sur Galaxy les
dépendances de ces collections. Le fichier les déclare lui-même : par exemple
`ansible.netcommon` a besoin d'`ansible.utils`, qui figure dans la liste.

Relancez `ansible-galaxy collection list` et **comptez** les lignes du tableau :

```text
# /home/<vous>/.ansible/collections/ansible_collections
Collection            Version
--------------------- -------
anatomicjc.passbolt   0.0.15
ansible.netcommon     8.5.0
ansible.posix         2.2.2
ansible.utils         6.0.2
community.general     11.4.7
community.hashi_vault 7.1.0
community.libvirt     2.2.0
containers.podman     1.19.2
```

Huit collections déclarées, huit installées : rien n'a été ajouté sans que le
fichier le dise.

Recomptez les modules avec la commande de l'exercice 4. Avec `ansible-core`
2.21.7 et ces huit collections, le compte passe de 71 à 745.

Une collection précise se vérifie en donnant son nom :

```bash
ansible-galaxy collection list ansible.posix
```

```text
# /home/<vous>/.ansible/collections/ansible_collections
Collection    Version
------------- -------
ansible.posix 2.2.2
```

**Essayez** avec un nom qui n'existe pas, puis lisez `echo $?`. Le tableau ne
s'affiche pas, mais le code retour vaut quand même `0`. Pour savoir si une
collection est installée, il faut donc lire la sortie, pas seulement le code
retour. Vous en aurez besoin dans le challenge.

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous fait
écrire `challenge/solution.sh`, un script qui refait ces vérifications et sort
en code 0 si le poste est conforme, en code 1 sinon. C'est le genre de contrôle
qu'on place dans un job de CI.

Avant de l'écrire, lancez les tests une fois depuis la racine du dépôt :

```bash
dsoxlab check decouvrir-installation-ansible
```

Le résultat est `0 / 100` : le script n'existe pas encore. Chaque ligne en
échec nomme un point que les tests vérifient. Quand le script est écrit et
exécutable, la même commande doit afficher `100 / 100 pts`.

## 🧹 Nettoyage

```bash
dsoxlab clean decouvrir-installation-ansible
```

`dsoxlab clean` remet le lab dans son état de départ. Il ne retire ni Ansible
ni les collections, et c'est voulu : les labs suivants s'en servent. Pour
désinstaller Ansible, c'est `pipx uninstall ansible-core`.

## 💡 Pour aller plus loin

- `ansible-config dump --only-changed`, lancé à la racine du dépôt, liste les
  seuls réglages que son `ansible.cfg` change par rapport aux valeurs par
  défaut, avec le fichier d'où vient chacun.
- `type -a ansible` liste toutes les commandes `ansible` de votre `PATH`. Quand
  deux installations cohabitent, c'est la première qui s'exécute.
