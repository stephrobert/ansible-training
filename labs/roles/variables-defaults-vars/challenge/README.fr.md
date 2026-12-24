# Un rôle, deux équipes, deux ports

## La situation

Le rôle `webserver` fonctionne, mais il fige le port 80. L'équipe base de données
veut maintenant ce même rôle sur **db1.lab**, en écoute sur **8080** : le port 80
est déjà pris par un agent de supervision. Un collègue a voulu éditer les tâches
du rôle ; vous refusez. Un rôle qu'il faut modifier pour le réutiliser n'est pas
un rôle, c'est une copie en sursis. Les réglages appartiennent à l'appelant, les
détails internes non.

Votre mission, depuis **control-node.lab** :

1. Déployer le rôle `webserver` sur **db1.lab** en **surchargeant** son port
   d'écoute à **8080** et ses worker connections à **2048**, depuis le playbook
   uniquement, sans toucher au rôle.
2. Injecter une page d'accueil personnalisée qui porte le nom de l'hôte ciblé.
3. Prouver que la surcharge a bien pris : le port ouvert dans firewalld et la
   configuration générée doivent afficher **8080**, pas la valeur livrée.
4. Établir quelles variables sont faites pour être surchargées et lesquelles
   sont des détails internes que l'appelant ne doit jamais atteindre.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/variables-defaults-vars/

## 🎯 Challenge — Surcharger les variables à l'appel du rôle

Vous avez vu le rôle `webserver` paramétré par `defaults/main.yml`. Le challenge consiste à **surcharger** ces valeurs depuis un playbook qui appelle le rôle, et à **prouver** que les nouvelles valeurs sont bien appliquées.

### ✅ Objectif

Écrire `solution.yml` qui :

1. Cible **`db1.lab`** uniquement.
2. Appelle le rôle `webserver` avec **3 variables surchargées** :
   - `webserver_listen_port: 8080` (au lieu de 80)
   - `webserver_worker_connections: 2048` (au lieu de 1024)
   - `webserver_index_content: "Custom page from challenge lab 59 on {{ inventory_hostname }}"`

### 🧩 Consignes

Squelette à compléter (`challenge/solution.yml`) :

```yaml
---
- name: Challenge — surcharger les defaults d'un rôle à son appel
  hosts: ???
  become: ???
  roles:
    - role: webserver
      vars:                              # vars de l'appel du rôle
        webserver_listen_port: ???       # 8080
        webserver_worker_connections: ???    # 2048
        webserver_index_content: "{{ ??? }}"   # avec inventory_hostname
```

Lancement (note l'env var `ANSIBLE_ROLES_PATH`, pas `-e`) :

```bash
ANSIBLE_ROLES_PATH=labs/roles/variables-defaults-vars/roles \
ansible-playbook labs/roles/variables-defaults-vars/challenge/solution.yml
```

> 💡 **Pièges** :
>
> - **Précédence** : un `vars:` posé sous `- role:` est appliqué juste après
>   `vars/main.yml` du rôle. Il bat donc `defaults/` **et** `vars/`. Un
>   `vars:` posé au niveau du play (niveau 12), lui, bat `defaults/` (niveau 2)
>   mais pas `vars/` (niveau 15). Le challenge ne demande de toucher qu'à des
>   variables de `defaults/` : les deux emplacements marchent, celui du
>   squelette garde les réglages du rôle à côté de son appel.
> - **`ANSIBLE_ROLES_PATH`** est une env var Ansible, **pas un `-e`** du
>   playbook. Le `-e ansible_roles_path=...` ne configure rien (c'est une
>   extra-var inutile au play).
> - **Variables avec `inventory_hostname`** : pensez à les poser entre
>   guillemets car `{{ }}` peut être interprété par YAML (`"{{ ... }}"`).

Vérifier sur `db1.lab` :

```bash
ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab "sudo firewall-cmd --zone=public --list-ports"
# → 8080/tcp doit apparaître

ssh -F ~/.cache/dsoxlab/ansible-training/ssh_config db1.lab "cat /usr/share/nginx/html/index.html"
# → Custom page from challenge lab 59 on db1.lab
```

### 🧪 Validation

Les tests vérifient automatiquement :

- nginx installé.
- Service nginx démarré et activé.
- Firewalld a le port **8080/tcp** ouvert (preuve que `webserver_listen_port=8080` a été passé à l'appel du rôle, **pas** la valeur 80 des `defaults/`).
- Le fichier `/usr/share/nginx/html/index.html` contient le **message personnalisé** avec le nom de l'hôte.
- `/etc/nginx/nginx.conf` contient `worker_connections 2048;`.
- Un second passage de `solution.yml` ne change rien.

```bash
dsoxlab check roles-variables-defaults-vars
```

### 🚀 Pour aller plus loin

- Déplacez le bloc `vars:` au niveau du play, aligné sur `hosts:`. Relancez : le résultat est le **même**, parce que les trois variables viennent de `defaults/`.
- Ajoutez au même bloc, toujours au niveau du play, `__webserver_html_dir: /srv/cas-a`. La page reste dans `/usr/share/nginx/html` : `vars/` (niveau 15) gagne sur le `vars:` du play (niveau 12). Remettez ensuite le bloc sous `- role:` : cette fois la surcharge s'applique.
- Relancez avec `-e webserver_listen_port=8009` : cette valeur **gagne sur tout** (niveau 22, le plus haut de la précédence). Un port comme 9090 fait au contraire échouer le démarrage de nginx : SELinux refuse l'écoute (`bind() to 0.0.0.0:9090 failed (13: Permission denied)`).

---

Bonne chance ! 🧠

### 🧹 Reset

Pour rejouer le challenge dans un état neutre :

```bash
dsoxlab clean roles-variables-defaults-vars
```

Cette commande désinstalle nginx sur web1.lab et db1.lab, supprime sa
configuration et les dossiers d'essai, et referme les ports ouverts dans
firewalld. Vous pouvez alors relancer la solution depuis zéro.
