# Trancher le débat sur le port réellement utilisé par l'application

## La situation

L'équipe tourne en rond depuis deux jours. L'application écoute sur le port
standard partout, sauf sur le tier web qui en utilise un autre, sauf sur
**web1.lab** qui a encore été déplacé pour un conflit que personne n'a
documenté. Trois réponses différentes selon la personne interrogée, et la
variable est répartie sur trois niveaux d'inventaire qui se surchargent. Lire le
YAML ne suffit pas : ce qui tranche, c'est ce qu'Ansible **résout à
l'exécution**, sur chaque hôte, depuis **control-node.lab**.

Votre mission :

1. Répartir le port de l'application, `app_port`, sur les **trois niveaux** de
   l'inventaire : la valeur par défaut pour tous, la surcharge du tier web, et
   la valeur spécifique de **web1.lab**. Chaque valeur va dans son fichier,
   dans `group_vars/` ou `host_vars/` à côté d'`inventory/hosts.yml`, que vous
   ne modifiez pas.
2. Écrire un play visant **tous les hôtes** qui pose sur chacun un marqueur
   contenant **le port résolu pour cet hôte**, nommé d'après l'hôte lui-même.
3. Prouver la précédence sur les trois managed nodes : **web1.lab** prend sa
   valeur de niveau host, **web2.lab** celle du groupe, et **db1.lab** retombe
   sur la valeur par défaut.
4. Lancer le tout sur l'**inventaire du lab**, sans lequel aucune variable de
   groupe n'est chargée et la démonstration ne prouve rien.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/inventaires/group-vars-host-vars/

## 🎯 Challenge — Démontrer la précédence avec un playbook

Une fois vos trois fichiers écrits, `ansible-inventory --host` doit donner la bonne valeur de `app_port` pour chaque hôte. Le playbook en apporte la preuve sur les machines : il pose sur chacune un fichier marqueur qui contient la valeur de `app_port` résolue pour cet hôte.

### ✅ Objectif

Écrire `solution.yml` qui :

1. Cible **tous les hôtes** (`hosts: all`)
2. Pose un fichier marqueur `/tmp/lab55-port-{{ inventory_hostname }}.txt` qui contient la valeur de `app_port` résolue pour l'hôte courant
3. Utilise le module `ansible.builtin.copy:` (avec `content:`)

L'inventaire à utiliser : **celui du lab parent** (`../inventory/hosts.yml`), pas celui du challenge.

### 🧩 Consignes

Squelette à compléter :

```yaml
---
- name: Challenge — démontrer la précédence des variables
  hosts: ???                            # tous les hôtes de l'inventaire
  become: ???
  gather_facts: false
  tasks:
    - name: Poser un marqueur par hôte avec la valeur de app_port résolue
      ansible.builtin.copy:
        dest: ???                       # /tmp/lab55-port-<inventory_hostname>.txt
        content: "port resolu pour {{ ??? }} : {{ ??? }}\n"
        mode: "0644"
```

> 💡 **Pièges** :
>
> - **Précédence des variables** (de la plus faible à la plus forte) :
>   `group_vars/all` < `group_vars/<groupe>` < `host_vars/<hôte>`. Donc
>   sur web1, le `host_vars/web1.lab.yml` gagne sur `group_vars/webservers.yml`.
> - **Inventaire du challenge** : utilisez `-i inventory/hosts.yml` du lab
>   (pas l'inventaire racine du repo). Sinon les `group_vars` ne sont pas
>   chargées.
> - **`inventory_hostname`** : c'est le nom **dans l'inventaire**
>   (`web1.lab`), pas le hostname système. À privilégier dans les playbooks.
> - **`become: false`** suffit : `/tmp` est inscriptible par tous, et
>   l'utilisateur `ansible` peut écrire ses propres fichiers.

Lancez la solution depuis le **dossier du lab** :

```bash
cd labs/inventaires/group-vars-host-vars/
ansible-playbook -i inventory/hosts.yml challenge/solution.yml
```

Vérifier les fichiers sur chaque hôte :

   ```bash
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web1.lab cat /tmp/lab55-port-web1.lab.txt
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config web2.lab cat /tmp/lab55-port-web2.lab.txt
   ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab  cat /tmp/lab55-port-db1.lab.txt
   ```

   Sorties attendues :

   ```text
   port resolu pour web1.lab : 9090
   port resolu pour web2.lab : 8080
   port resolu pour db1.lab : 80
   ```

### 🧪 Validation

Le fichier `tests/test_functional.py` vérifie automatiquement :

- `group_vars/all`, `group_vars/webservers` et `host_vars/web1.lab` existent à côté d'`inventory/hosts.yml`, en fichier `.yml` ou en dossier.
- `ansible-inventory --host` résout `app_port` à `9090` pour `web1.lab`, `8080` pour `web2.lab` et `80` pour `db1.lab`.
- Sur chaque hôte, `/tmp/lab55-port-<hôte>.txt` contient exactement la ligne attendue ci-dessus, en mode `0644`.
- Un second passage du playbook ne change rien.

```bash
pytest -v challenge/tests/
```

### 🚀 Pour aller plus loin

- Ajoutez `app_port: 5555` dans `--extra-vars` à la ligne de commande et observez : la valeur **écrase** tout (priorité 22 sur 22).
- Ajoutez un dossier `group_vars/webservers/main.yml` au lieu d'un fichier `webservers.yml` : Ansible accepte les deux formats, mais pas les deux à la fois pour un même groupe (le fichier est alors ignoré, sans message). Préférer le **dossier** si vous splittez en plusieurs fichiers (`main.yml`, `vault.yml`, `network.yml`).
- Créez un nouveau host `db2.lab` dans `dbservers` sans aucune variable spécifique : il hérite de `app_port: 80`.

---

Bonne chance ! 🧠

### 🧹 Reset

Pour rejouer le challenge dans un état neutre :

```bash
dsoxlab clean inventaires-group-vars-host-vars
```

Cette cible désinstalle/supprime ce que la solution a posé sur les managed
nodes (paquets, fichiers, services, règles firewall) afin que vous puissiez
relancer la solution from scratch.
