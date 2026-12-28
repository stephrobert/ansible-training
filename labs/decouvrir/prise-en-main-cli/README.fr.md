# Prise en main de la CLI Ansible : les commandes du quotidien

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est autonome. Les VM du lab doivent répondre au ping
> Ansible. Depuis la racine du dépôt :
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Cinq `pong` sont attendus : `localhost` et les quatre VM. Sinon, lancez à la
> racine du dépôt :
>
> ```bash
> mise install
> mise run provision
> ```
>
> `mise run provision` crée les VM puis prépare les managed nodes.
>
> Le détail est dans le [README racine](../../../README.fr.md#installation).

## 🧠 Rappel

🔗 [**Prise en main de la CLI Ansible : les 8 commandes du quotidien**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/prise-en-main-cli/)

Ansible s'utilise par huit commandes, chacune avec un rôle précis :

| Commande | À quoi elle sert |
| --- | --- |
| `ansible` | Lancer **un seul module** sur des hôtes (mode ad hoc) |
| `ansible-playbook` | Jouer un playbook YAML (vu dans le lab suivant) |
| `ansible-doc` | Lire la documentation d'un module, sans Internet |
| `ansible-config` | Voir la configuration réellement appliquée |
| `ansible-inventory` | Voir les groupes et les variables de l'inventaire |
| `ansible-galaxy` | Installer et lister les collections et les rôles |
| `ansible-vault` | Chiffrer un fichier qui contient un secret |
| `ansible-lint` | Signaler les erreurs et les mauvaises pratiques d'un playbook |

Ce lab vous fait pratiquer les sept dernières. Le challenge porte sur
`ansible-vault`.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lancer une commande ad hoc sur les managed nodes.
2. Trouver une option de module avec `ansible-doc`.
3. Lire la configuration active et l'inventaire.
4. Vérifier la version d'une collection installée.
5. Chiffrer et relire un fichier avec un fichier de mot de passe.
6. Corriger un playbook à partir d'un message d'`ansible-lint`.

## 🔧 Préparation

Toutes les commandes des exercices 1 à 5 se lancent depuis la racine du dépôt,
là où se trouve `ansible.cfg` :

```bash
cd $ANSIBLE_TRAINING
```

## 📚 Exercice 1 : `ansible` en mode ad hoc

Le mode ad hoc lance un seul module sur un groupe d'hôtes, sans playbook.
`-m` donne le module, `-a` ses arguments. Le module s'écrit par son nom
complet, ou FQCN : `ansible.builtin.ping` est le module `ping` de la collection
`ansible.builtin`.

```bash
ansible all -m ansible.builtin.ping
```

```text
localhost | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
control-node.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
web1.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
db1.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
web2.lab | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

L'ordre des hôtes peut changer d'un lancement à l'autre : Ansible les
interroge en parallèle. `ping` n'est pas un ping réseau. Il ouvre une connexion
SSH et lance un petit programme Python sur l'hôte. Un `pong` prouve donc que
toute la chaîne fonctionne.

L'option `-b` (pour *become*) lance le module en root, par `sudo`. **Prédisez**
le compte que verra la commande `id` sur `db1.lab`, lancée **sans** `-b` :

```bash
ansible db1.lab -m ansible.builtin.command -a id
```

```text
db1.lab | CHANGED | rc=0 >>
uid=0(root) gid=0(root) groups=0(root) context=unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023
```

Root, alors que vous n'avez pas demandé `-b`. Gardez cette surprise en tête :
l'exercice 3 vous donne la raison.

## 📚 Exercice 2 : `ansible-doc`, la documentation hors ligne

`ansible-doc` affiche la documentation livrée avec chaque module. Vous voulez
copier un fichier sur un hôte et fixer ses droits. Ouvrez la page du module
`copy` :

```bash
ansible-doc ansible.builtin.copy
```

La page s'ouvre dans le pager. Tapez `/` suivi d'un mot pour chercher, `n`
pour l'occurrence suivante, `q` pour sortir. **Trouvez** l'option qui fixe les
droits du fichier copié.

C'est `mode`. Voici le début de sa description :

```text
   mode    The permissions of the destination file or directory.
           For those used to `/usr/bin/chmod' remember that modes are
           actually octal numbers. You must either add a leading zero
           so that Ansible's YAML parser knows it is an octal number
           (like `0644' or `01777') or quote it (like `'644'' or
           `'1777'') so Ansible receives a string and can do its own
           conversion from string into number.
```

Retenez la règle : un mode s'écrit avec le zéro de tête ou entre guillemets,
par exemple `mode: "0644"`. `ansible-lint` vous le rappellera plus tard.

`ansible-doc -s ansible.builtin.copy` donne la liste des options sous forme de
tâche à compléter, et `ansible-doc -l` liste tous les modules installés.

## 📚 Exercice 3 : `ansible-config`, la configuration active

Quand Ansible fait quelque chose d'inattendu, un réglage en est presque
toujours la cause. Cette commande liste les réglages qui diffèrent du défaut,
avec le fichier qui les pose :

```bash
ansible-config dump --only-changed
```

La sortie passe par le pager : `q` pour sortir. **Cherchez** le réglage qui
explique le root de l'exercice 1, puis celui qui désigne l'inventaire.

Les chemins affichés sont ceux de votre dépôt. Ici, ils sont abrégés en
`$ANSIBLE_TRAINING` :

```text
ANSIBLE_PIPELINING($ANSIBLE_TRAINING/ansible.cfg) = True
CACHE_PLUGIN($ANSIBLE_TRAINING/ansible.cfg) = jsonfile
CACHE_PLUGIN_CONNECTION($ANSIBLE_TRAINING/ansible.cfg) = ./.ansible_facts
CACHE_PLUGIN_TIMEOUT($ANSIBLE_TRAINING/ansible.cfg) = 7200
CALLBACKS_ENABLED($ANSIBLE_TRAINING/ansible.cfg) = ['ansible.posix.profile_tasks', 'ansible.posix.timer']
CONFIG_FILE() = $ANSIBLE_TRAINING/ansible.cfg
DEFAULT_BECOME($ANSIBLE_TRAINING/ansible.cfg) = True
DEFAULT_BECOME_ASK_PASS($ANSIBLE_TRAINING/ansible.cfg) = False
DEFAULT_BECOME_METHOD($ANSIBLE_TRAINING/ansible.cfg) = sudo
DEFAULT_FORKS($ANSIBLE_TRAINING/ansible.cfg) = 10
DEFAULT_GATHERING($ANSIBLE_TRAINING/ansible.cfg) = smart
DEFAULT_HOST_LIST($ANSIBLE_TRAINING/ansible.cfg) = ['$ANSIBLE_TRAINING/inventory/hosts.yml']
DEFAULT_PRIVATE_KEY_FILE($ANSIBLE_TRAINING/ansible.cfg) = $ANSIBLE_TRAINING/ssh/id_ed25519
DEFAULT_REMOTE_USER($ANSIBLE_TRAINING/ansible.cfg) = ansible
DEFAULT_STDOUT_CALLBACK($ANSIBLE_TRAINING/ansible.cfg) = ansible.builtin.default
HOST_KEY_CHECKING($ANSIBLE_TRAINING/ansible.cfg) = False
INTERPRETER_PYTHON($ANSIBLE_TRAINING/ansible.cfg) = auto
RETRY_FILES_ENABLED($ANSIBLE_TRAINING/ansible.cfg) = False

GALAXY_SERVERS:
```

`DEFAULT_BECOME = True` : le `ansible.cfg` du dépôt active `become` pour toutes
les commandes. C'est pour cela que `id` répondait root sans `-b`. L'inventaire
vient de `DEFAULT_HOST_LIST`, et le compte de connexion de
`DEFAULT_REMOTE_USER` : Ansible se connecte en `ansible`, puis passe root par
`sudo`.

## 📚 Exercice 4 : `ansible-inventory`, les groupes et les variables

```bash
ansible-inventory --graph
```

**Prédisez** dans quels groupes se trouve `db1.lab`, puis vérifiez :

```text
@all:
  |--@ungrouped:
  |--@local:
  |  |--localhost
  |--@control:
  |  |--control-node.lab
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
  |--@rhce_lab:
  |  |--@webservers:
  |  |  |--web1.lab
  |  |  |--web2.lab
  |  |--@dbservers:
  |  |  |--db1.lab
```

`db1.lab` est dans `dbservers`, et donc aussi dans `rhce_lab`, qui contient ce
groupe. Un groupe peut contenir d'autres groupes.

Affichez maintenant toutes les variables de `web1.lab` avec l'option `--host`
de la même commande. **Trouvez** le compte de connexion :

```text
{
    "ansible_python_interpreter": "/usr/bin/python3.9",
    "ansible_ssh_common_args": "-F {{ lookup('env', 'HOME') }}/.cache/dsoxlab/ansible-training/ssh_config -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null",
    "ansible_ssh_private_key_file": "{{ inventory_dir }}/../ssh/id_ed25519",
    "ansible_user": "ansible",
    "lab_domain": "lab",
    "lab_keymap": "fr-oss",
    "lab_locale": "fr_FR.UTF-8",
    "lab_network_cidr": "10.10.20.0/24",
    "lab_network_dns": [
        "10.10.20.1",
        "1.1.1.1"
    ],
    "lab_network_gateway": "10.10.20.1",
    "lab_os_distribution": "AlmaLinux",
    "lab_os_family": "RedHat",
    "lab_os_major_version": "9",
    "lab_timezone": "Europe/Paris"
}
```

`ansible_user` vaut `ansible`, comme `DEFAULT_REMOTE_USER` dans la
configuration.

## 📚 Exercice 5 : `ansible-galaxy`, les collections installées

Le fichier `requirements.yml` du dépôt épingle la version 11.4.7 de la
collection `community.general`. **Vérifiez** la version installée :

```bash
ansible-galaxy collection list community.general
```

La sortie commence par une ligne en `#` : le dossier où la collection est
installée. Suit un tableau :

```text
Collection        Version
----------------- -------
community.general 11.4.7
```

Si la collection manque, ou si une autre version s'affiche, la commande
`ansible-galaxy collection install -r requirements.yml --no-deps`, lancée
depuis la racine du dépôt, installe exactement ce que le dépôt demande.

## 📚 Exercice 6 : chiffrer avec un fichier de mot de passe

Un secret ne se commite jamais en clair. `ansible-vault` chiffre un fichier en
AES-256. En automatisation, le mot de passe ne se tape pas au clavier : il vit
dans un fichier, passé par l'option `--vault-password-file`.

Les exercices 6 à 9 se font dans un dossier d'essai du lab, `essai/`. Git
l'ignore, et mise y sert les mêmes versions d'Ansible qu'à la racine du dépôt.
Hors du dépôt, mise ne s'applique plus : vous tomberiez sur une autre version,
ou sur aucune. Depuis la racine du dépôt :

```bash
cd labs/decouvrir/prise-en-main-cli
mkdir -p essai
cd essai
echo "mot-de-passe-essai" > pass-essai
chmod 600 pass-essai
ls -l pass-essai
```

Avec `-p`, `mkdir` ne signale rien si le dossier existe déjà, par exemple quand
vous reprenez le cours. La ligne affichée par `ls` commence par `-rw-------` :
vous seul pouvez lire et écrire ce fichier. Ansible ne vérifie pas ces droits.
C'est à vous de les poser, pour que les autres comptes de la machine ne lisent
pas le mot de passe.

Avec votre éditeur, créez `identifiants.yml` :

```yaml
smtp_user: alertes
smtp_password: s3cret-smtp
```

Chiffrez-le :

```bash
ansible-vault encrypt --vault-password-file pass-essai identifiants.yml
```

```text
Encryption successful
```

**Prédisez** la première ligne du fichier, puis vérifiez avec
`head -1 identifiants.yml` :

```text
$ANSIBLE_VAULT;1.1;AES256
```

`1.1` est la version du format, `AES256` l'algorithme. Avec une étiquette
(option `--vault-id`), l'en-tête devient `$ANSIBLE_VAULT;1.2;AES256;` suivi de
l'étiquette. Tout le reste du fichier est chiffré.

## 📚 Exercice 7 : relire sans déchiffrer sur le disque

`ansible-vault --help` liste les sous-commandes : `create`, `decrypt`, `edit`,
`view`, `encrypt`, `encrypt_string` et `rekey`, chacune avec une ligne
d'explication. **Trouvez** celle
qui affiche le contenu en clair sans réécrire le fichier, puis lancez-la avec le
même `--vault-password-file`.

C'est `view` :

```bash
ansible-vault view --vault-password-file pass-essai identifiants.yml
```

```text
smtp_user: alertes
smtp_password: s3cret-smtp
```

Relancez `head -1 identifiants.yml` : la première ligne est toujours
`$ANSIBLE_VAULT;1.1;AES256`. `view` n'a rien écrit. `decrypt`, lui, remet le
fichier en clair sur le disque.

## 📚 Exercice 8 : deux pannes à lire

**Première panne.** Relancez la commande de chiffrement de l'exercice 6 sur
`identifiants.yml`. **Prédisez** ce qui va se passer :

```text
[ERROR]: input is already encrypted
```

`ansible-vault` refuse de chiffrer deux fois le même fichier. Le code retour
vaut 1, et le fichier n'a pas changé.

**Deuxième panne.** Rendez le fichier de mot de passe exécutable, puis relisez
le secret :

```bash
chmod 755 pass-essai
ansible-vault view --vault-password-file pass-essai identifiants.yml
```

```text
[WARNING]: Error in vault password file loading (default): Problem running vault password script $ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai ([Errno 8] Exec format error: '$ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai'). If this is not a script, remove the executable bit from the file.
[ERROR]: Problem running vault password script $ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai ([Errno 8] Exec format error: '$ANSIBLE_TRAINING/labs/decouvrir/prise-en-main-cli/essai/pass-essai'). If this is not a script, remove the executable bit from the file.
```

Le chemin complet de votre dépôt apparaît à la place de `$ANSIBLE_TRAINING`.

Un fichier de mot de passe exécutable est lancé comme un programme, qui doit
afficher le mot de passe. C'est prévu pour aller le chercher dans un coffre de
secrets. Le vôtre n'est pas un programme. **Corrigez** les droits comme le
demande le message, et vérifiez que `view` affiche de nouveau le contenu.

## 📚 Exercice 9 : `ansible-lint` sur un petit playbook

`ansible-lint` est un outil séparé : `ansible-core` ne l'installe pas.
Vérifiez qu'il est là avec `command -v ansible-lint`. Si rien ne s'affiche,
par exemple parce que vous avez installé Ansible avec pipx seul, installez la
version que le dépôt épingle :

```bash
pipx install ansible-lint==26.11.1
```

Restez dans `essai/`. Avec votre éditeur, créez `ping.yml` :

```yaml
---
- name: Vérifier la connexion
  hosts: all
  tasks:
    - name: Répondre au ping
      ping:
```

Lancez l'outil :

```bash
ansible-lint ping.yml
```

Des lignes `CryptographyDeprecationWarning` peuvent s'afficher avant le
verdict. Elles viennent d'une bibliothèque Python et ne changent pas le
résultat.

```text
INFO     Identified $ANSIBLE_TRAINING as project root due config file $ANSIBLE_TRAINING/.ansible-lint.
...
INFO     Executing syntax check on playbook ping.yml (0.41s)
WARNING  Listing 1 violation(s) that are fatal
fqcn[action-core]: Use FQCN for builtin module actions (ping).
ping.yml:6:7 Use `ansible.builtin.ping` or `ansible.legacy.ping` instead.

Read documentation for instructions on how to ignore specific rule violations.

# Rule Violation Summary

  1 fqcn profile:production tags:formatting

Failed: 1 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, but 'shared' profile passed. Rating: 4/5 star
```

Les lignes `INFO`, dont six sont remplacées ici par `...`, disent où
`ansible-lint` a trouvé sa configuration : le fichier `.ansible-lint` à la
racine du dépôt. Ce fichier exige le profil `production`, le plus strict.
Deux de ces lignes montrent aussi qu'`ansible-lint` installe d'abord les rôles
et collections de `requirements.yml` : le premier lancement a besoin du réseau.

Le message donne la règle (`fqcn[action-core]`), la ligne et la colonne
(`6:7`), et la correction. **Corrigez** `ping.yml`, puis relancez jusqu'à
obtenir, après les mêmes lignes `INFO` :

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

## 🧹 Nettoyage

Revenez à la racine du dépôt et supprimez le dossier d'essai :

```bash
cd $ANSIBLE_TRAINING
rm -r labs/decouvrir/prise-en-main-cli/essai
```

Rien n'a été modifié sur les VM : les exercices 1 à 5 n'ont fait que lire.

## 🔍 Observations à noter

- `ansible` lance un module, `ansible-playbook` un playbook. Ce sont deux
  commandes différentes.
- `ansible-doc` lit la documentation livrée avec les modules installés. Elle
  correspond donc toujours à votre version.
- Le `ansible.cfg` du dépôt change le comportement de toutes les commandes.
  Dans le dépôt, mise pose `ANSIBLE_CONFIG` sur ce fichier : il s'applique
  aussi depuis un sous-dossier comme `essai/`.
  `ansible-config dump --only-changed` le montre.
- `ansible-vault encrypt` chiffre un fichier entier. Pour une seule variable
  dans un fichier en clair, il existe `ansible-vault encrypt_string`.

## 🤔 Questions de réflexion

1. Vous voulez vérifier que les managed nodes répondent **et** que `sudo`
   fonctionne. `-m ansible.builtin.ping` suffit-il ?

   Non. `ping` prouve la connexion SSH et Python, pas `sudo`. La commande
   `ansible all -b -m ansible.builtin.command -a id` doit répondre `uid=0(root)`
   sur les quatre VM. `localhost` répond avec votre propre compte : l'inventaire
   du dépôt lui pose `ansible_become: false`, et cette variable d'hôte l'emporte
   sur `-b`.

2. Un collègue lance la même commande ad hoc que vous, depuis un dossier
   hors du dépôt, et n'obtient pas root. Que lui faites-vous lancer en premier ?

   `ansible-config dump --only-changed`, depuis son dossier. Hors du dépôt,
   mise ne pose plus `ANSIBLE_CONFIG` : la commande affiche
   `CONFIG_FILE() = None`. Sans le `ansible.cfg` du dépôt, `DEFAULT_BECOME`
   reste à sa valeur par défaut, `False`.

3. Vous voulez chiffrer un seul mot de passe dans un `vars.yml` qui contient
   dix autres variables non sensibles. `ansible-vault encrypt` est-il le bon
   outil ?

   Non : il chiffrerait tout le fichier, qui deviendrait illisible en revue de
   code. `ansible-vault encrypt_string` chiffre la seule valeur.

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous fait
chiffrer un vrai secret avec un fichier de mot de passe, comme aux exercices 6
et 7.

## 💡 Pour aller plus loin

- `ansible-vault rekey` change le mot de passe d'un fichier chiffré sans
  toucher à son contenu.
- `ansible-navigator` lance les playbooks dans un environnement d'exécution
  (une image de conteneur qui embarque Ansible et ses collections).
