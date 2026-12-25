# group_vars et host_vars : ranger les variables d'inventaire

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les VM du lab
> doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```
>
> Si une machine ne répond pas, lancez `mise run provision` à la racine du
> dépôt (voir le [README racine](../../../README.fr.md#installation)).

## 🧠 Rappel

🔗 [**Inventaires Ansible : group_vars et host_vars**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/group-vars-host-vars/)

Ansible charge de lui-même les fichiers rangés dans deux dossiers placés à côté
de l'inventaire : `group_vars/<groupe>.yml` pour les hôtes d'un groupe, et
`host_vars/<hôte>.yml` pour un seul hôte. `group_vars/all.yml` vaut pour tous.
Quand une variable est définie à plusieurs niveaux, le plus précis gagne :
l'hôte, puis le groupe, puis `all`.

Le lab livre l'inventaire `inventory/hosts.yml`, avec deux groupes :
`webservers` (web1.lab, web2.lab) et `dbservers` (db1.lab). Il ne livre aucun
fichier de variables : c'est vous qui les écrivez.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Écrire un fichier de variables pour tous les hôtes, puis pour un groupe.
2. Lire la valeur qu'Ansible retient pour un hôte avec `ansible-inventory --host`.
3. Ranger les variables d'un groupe dans un dossier, sans perdre celles d'un fichier.
4. Trouver pourquoi un fichier `host_vars` n'a aucun effet.

## 🔧 Préparation

Placez-vous dans le dossier du lab, et affichez les groupes de l'inventaire
livré :

```bash
cd $ANSIBLE_TRAINING/labs/inventaires/group-vars-host-vars
ansible-inventory -i inventory/hosts.yml --graph
```

```text
@all:
  |--@ungrouped:
  |--@webservers:
  |  |--web1.lab
  |  |--web2.lab
  |--@dbservers:
  |  |--db1.lab
```

Les exercices utilisent une variable `log_level`, que le challenge ne demande
pas. Vous les retirerez toutes à la fin du cours.

## 📚 Exercice 1 : une valeur pour tous les hôtes

Créez le fichier `inventory/group_vars/all.yml` (le dossier `group_vars/`
n'existe pas encore) :

```yaml
---
log_level: info
```

Demandez à Ansible les variables qu'il retient pour db1.lab :

```bash
ansible-inventory -i inventory/hosts.yml --host db1.lab
```

```json
{
    "ansible_python_interpreter": "/usr/bin/python3.9",
    "ansible_ssh_common_args": "-F {{ lookup('env', 'HOME') }}/.cache/dsoxlab/ansible-training/ssh_config -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null",
    "ansible_ssh_private_key_file": "{{ inventory_dir }}/../../../ssh/id_ed25519",
    "ansible_user": "ansible",
    "log_level": "info"
}
```

Regardez la dernière ligne : `log_level` vient de votre fichier. Les quatre
lignes `ansible_*` viennent du bloc `all: vars:` de `hosts.yml`. La commande
mélange les deux sources et ne dit pas d'où vient chaque valeur. Les modèles
`{{ … }}` restent tels quels : `ansible-inventory` lit l'inventaire, il ne
calcule rien.

**À vous.** Lancez la même commande pour web2.lab. Avant de lire la sortie,
dites quelle valeur aura `log_level`. Réponse : `info`, comme pour db1.lab,
puisque `all` contient tous les hôtes.

## 📚 Exercice 2 : surcharger pour un groupe

Créez `inventory/group_vars/dbservers.yml` :

```yaml
---
log_level: warning
```

Relancez `ansible-inventory --host` pour db1.lab, puis pour web2.lab. Les
dernières lignes des deux sorties :

```text
db1.lab   →    "log_level": "warning"
web2.lab  →    "log_level": "info"
```

db1.lab est dans `dbservers` : la valeur du groupe passe avant celle de `all`.
web2.lab n'y est pas, il garde `info`.

Une commande ad hoc lit les mêmes fichiers. Le module `debug` affiche une
variable sans rien changer sur la machine :

```bash
ansible dbservers -i inventory/hosts.yml -m ansible.builtin.debug -a var=log_level
```

```text
db1.lab | SUCCESS => {
    "log_level": "warning"
}
```

## 📚 Exercice 3 : un dossier à côté d'un fichier

Quand un groupe a beaucoup de variables, on les range dans un dossier
`group_vars/<groupe>/`, avec un fichier par thème. Ajoutez une variable de
sauvegarde dans `inventory/group_vars/dbservers/main.yml`, sans toucher à
`dbservers.yml` :

```yaml
---
backup_hour: 2
```

Vous avez maintenant `group_vars/dbservers.yml` **et**
`group_vars/dbservers/main.yml`. Avant de lancer la commande, dites ce que
vaudront `backup_hour` et `log_level` pour db1.lab.

```bash
ansible-inventory -i inventory/hosts.yml --host db1.lab
```

Les deux dernières lignes :

```text
    "backup_hour": 2,
    "log_level": "info"
```

`log_level` est revenu à `info`, la valeur de `all`. Dès que le dossier
`dbservers/` existe, Ansible ne lit plus le fichier `dbservers.yml`, et il ne
le signale par aucun message, même avec `-vvv`. Il faut choisir une seule forme
par groupe.

Corrigez en rangeant le fichier dans le dossier :

```bash
mv inventory/group_vars/dbservers.yml inventory/group_vars/dbservers/logs.yml
```

Relancez `ansible-inventory --host db1.lab`. Vous devez lire `"backup_hour": 2`
et `"log_level": "warning"` : les deux fichiers du dossier sont lus.

## 📚 Exercice 4 : un fichier host_vars sans effet

Un collègue veut des journaux détaillés sur db1 seulement. Il crée
`inventory/host_vars/db1.yml` :

```yaml
---
log_level: error
```

Créez ce fichier, puis lancez `ansible-inventory --host db1.lab`. La valeur
lue est toujours `"log_level": "warning"`, et aucun message ne dit que le
fichier a été ignoré.

Cherchez la cause dans la sortie de `--graph` (en préparation) : comment
s'appelle l'hôte dans l'inventaire ? Réponse : `db1.lab`. Le nom du fichier
`host_vars` doit être exactement le nom de l'hôte dans l'inventaire, suivi de
`.yml`. Ce n'est ni le nom court de la machine, ni son adresse.

Renommez le fichier avec `mv`, à vous d'écrire la commande, puis vérifiez les
trois hôtes d'un coup :

```bash
ansible all -i inventory/hosts.yml -m ansible.builtin.debug -a var=log_level -f 1
```

```text
web1.lab | SUCCESS => {
    "log_level": "info"
}
web2.lab | SUCCESS => {
    "log_level": "info"
}
db1.lab | SUCCESS => {
    "log_level": "error"
}
```

`-f 1` traite les hôtes un par un : la sortie garde l'ordre de l'inventaire.
Les trois niveaux sont visibles : `all` pour web1 et web2, l'hôte pour db1. La
valeur du groupe `dbservers` existe toujours, mais celle de l'hôte passe avant.

## 🧹 Nettoyage

Retirez les deux dossiers que vous avez créés :

```bash
rm -r inventory/group_vars inventory/host_vars
ls inventory
```

```text
hosts.yml
```

Le dossier `inventory/` est revenu à son état de départ. `dsoxlab check`
rend 0 : le challenge n'a rien de fait.

## 🎯 Challenge

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous demande
de répartir le port de l'application sur les trois niveaux, puis de prouver la
valeur retenue sur chaque machine avec un playbook.
