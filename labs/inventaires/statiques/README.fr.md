# Inventaire statique : écrire ses groupes de zéro

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -i inventory/hosts.yml -m ansible.builtin.ping
> ```

## 🧠 Rappel

🔗 [**Inventaire statique au format YAML**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/statiques-yaml/)
· [Version INI](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/statiques-ini/)
· [Vérifier son inventaire](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/verifier-inventaire/)

L'inventaire dit à Ansible sur quelles machines agir. Les autres labs de cette
section vous en fournissaient un ; ici, vous l'écrivez vous-même. C'est
l'objectif EX294 « Create static host inventory files ».

Un inventaire statique est un fichier, YAML ou INI, qui déclare :

1. **les hôtes**, rangés dans des **groupes** ;
2. des **groupes parents**, qui regroupent d'autres groupes par `children` ;
3. des **variables de groupe**, qui valent pour chaque hôte du groupe et
   descendent du parent vers les hôtes de ses enfants.

L'inventaire ne contient aucune adresse IP. dsoxlab donne à chaque VM une
adresse fixe, calculée d'après sa place dans la liste des machines du
catalogue : elle ne change pas quand la VM est recréée, mais elle change si
cette liste change. L'adresse appartient donc à l'infrastructure, pas à votre
inventaire, qui ne connaît que les noms. La connexion passe par le `ssh_config` généré par dsoxlab,
donné à Ansible par `ansible_ssh_common_args`, avec le compte de service
**`ansible`**. Ce bloc de connexion est le même dans les exercices et dans le
challenge.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Déclarer un groupe et ses hôtes en YAML, et le vérifier avec `--graph`.
2. Reconnaître l'erreur d'un hôte écrit en liste.
3. Agréger deux groupes dans un groupe parent.
4. Poser une variable sur un groupe et sur un parent, et voir qui en hérite.
5. Écrire le même inventaire en INI.

## 🔧 Préparation

Travaillez depuis le dossier du lab. Les exercices écrivent dans `essai/`,
jamais dans `inventory/`, qui est réservé au challenge :

```bash
cd $ANSIBLE_TRAINING/labs/inventaires/statiques
mkdir essai
```

## 📚 Exercice 1 : un groupe, un hôte

Créez `essai/hosts.yml` avec le bloc de connexion et un groupe `app` qui ne
contient que web2.lab :

```yaml
---
all:
  vars:
    ansible_user: ansible
    ansible_ssh_common_args: >-
      -F {{ lookup('env', 'HOME') }}/.cache/dsoxlab/ansible-training/ssh_config
      -o StrictHostKeyChecking=no
      -o UserKnownHostsFile=/dev/null
    ansible_ssh_private_key_file: "{{ inventory_dir }}/../../../../ssh/id_ed25519"
    ansible_python_interpreter: /usr/bin/python3
  children:
    app:
      hosts:
        web2.lab:
```

Demandez à Ansible ce qu'il a compris, puis joignez le groupe :

```bash
ansible-inventory -i essai/hosts.yml --graph
ansible app -i essai/hosts.yml -m ansible.builtin.ping
```

```text
@all:
  |--@ungrouped:
  |--@app:
  |  |--web2.lab
```

Le ping répond `web2.lab | SUCCESS` avec `"ping": "pong"`.

🔍 **Observation** : un hôte s'écrit `web2.lab:`, avec les deux-points final.
C'est une clé YAML, à laquelle on pourra plus tard accrocher des variables.

## 📚 Exercice 2 : l'hôte écrit en liste

Remplacez la ligne `web2.lab:` par `- web2.lab`, la forme d'une liste YAML,
puis relancez les deux commandes.

`--graph` répond avec un code de retour 0, mais l'inventaire est vide :

```text
[WARNING]: Failed to parse inventory with 'yaml' plugin: Invalid "hosts" entry for "app" group, requires a dictionary, found "<class 'ansible.module_utils._internal._datatag._AnsibleTaggedList'>" instead.
...
[WARNING]: Unable to parse /home/…/labs/inventaires/statiques/essai/hosts.yml as an inventory source
[WARNING]: No inventory was parsed, only implicit localhost is available
@all:
  |--@ungrouped:
```

Le ping, lui, ne joint personne et sort aussi en 0 :
`[WARNING]: provided hosts list is empty, only localhost is available`.

🔍 **Observation** : Ansible ne s'arrête pas sur un inventaire illisible. Il
avertit, continue sans hôte, et rend 0. Lisez les avertissements, et vérifiez
toujours le `--graph` avant de lancer un playbook.

Remettez `web2.lab:` avant de continuer.

## 📚 Exercice 3 : un second groupe et un parent

Ajoutez sous `children` un groupe `data` qui contient db1.lab, et un groupe
parent `prod` qui agrège `app` et `data` :

```yaml
    data:
      hosts:
        db1.lab:
    prod:
      children:
        app:
        data:
```

```bash
ansible-inventory -i essai/hosts.yml --graph
ansible prod -i essai/hosts.yml -m ansible.builtin.ping
```

```text
@all:
  |--@ungrouped:
  |--@app:
  |  |--web2.lab
  |--@data:
  |  |--db1.lab
  |--@prod:
  |  |--@app:
  |  |  |--web2.lab
  |  |--@data:
  |  |  |--db1.lab
```

Le ping de `prod` joint web2.lab et db1.lab. Essayez maintenant un hôte que
vous n'avez pas déclaré :

```bash
ansible web1.lab -i essai/hosts.yml -m ansible.builtin.ping
```

```text
[WARNING]: Could not match supplied host pattern, ignoring: web1.lab
[WARNING]: No hosts matched, nothing to do
```

🔍 **Observation** : `prod` n'a aucun `hosts:` en propre, seulement des
`children:`. Ses hôtes sont ceux de ses enfants. Et un hôte absent de
l'inventaire n'existe pas pour Ansible, même si la machine répond.

## 📚 Exercice 4 : variables de groupe et héritage

Ajoutez une variable au groupe `app` et une au parent `prod` :

```yaml
    app:
      hosts:
        web2.lab:
      vars:
        tier: application
    ...
    prod:
      children:
        app:
        data:
      vars:
        env_name: production
```

Lisez chaque variable sur les hôtes de `prod` :

```bash
ansible prod -i essai/hosts.yml -m ansible.builtin.debug -a var=env_name
ansible prod -i essai/hosts.yml -m ansible.builtin.debug -a var=tier
```

`env_name` vaut `production` sur web2.lab et sur db1.lab. `tier` vaut
`application` sur web2.lab, et db1.lab répond :

```text
db1.lab | SUCCESS => {
    "tier": "<< error 1 - 'tier' is undefined >>"
}
```

🔍 **Observation** : une variable posée sur le parent descend vers les hôtes de
tous ses enfants. Une variable posée sur un groupe reste dans ce groupe. Le
module `debug` lit les variables sans se connecter aux machines.

## 📚 Exercice 5 : le même inventaire en INI

Le format INI reste courant, y compris à l'examen. Créez `essai/hosts.ini` :

```ini
[app]
web2.lab

[data]
db1.lab

[prod:children]
app
data

[app:vars]
tier=application

[prod:vars]
env_name=production
```

```bash
ansible-inventory -i essai/hosts.ini --graph
ansible prod -i essai/hosts.ini -m ansible.builtin.debug -a var=env_name
```

```text
@all:
  |--@ungrouped:
  |--@prod:
  |  |--@app:
  |  |  |--web2.lab
  |  |--@data:
  |  |  |--db1.lab
```

`env_name` vaut `production` sur les deux hôtes, comme en YAML.

🔍 **Observation** : un parent s'écrit `[<parent>:children]`, des variables de
groupe `[<groupe>:vars]`. Le `--graph` range les groupes un peu autrement qu'en
YAML (`app` et `data` n'apparaissent que sous `prod`), mais les hôtes et les
variables sont les mêmes. Le challenge exige le YAML.

## 🧹 Nettoyage

```bash
rm -r essai
```

`dsoxlab clean inventaires-statiques` retire aussi `essai/`. Il ne touche
jamais à `inventory/`, qui porte votre travail du challenge.

## 🚀 Challenge

L'énoncé est dans [`challenge/README.fr.md`](challenge/README.fr.md) : écrire
`inventory/hosts.yml` de zéro, avec d'autres groupes et d'autres variables que
ceux des exercices.
