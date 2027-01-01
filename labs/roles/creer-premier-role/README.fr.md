# Créer son premier rôle Ansible

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```

## 🧠 Rappel

🔗 [**Créer son premier rôle Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/creer-premier-role/)

La leçon présente le rôle : un dossier à structure fixe qui regroupe des
tâches, des variables par défaut, des handlers et une fiche d'identité. Ce
cours vous fait d'abord lancer un rôle fourni, puis créer le vôtre avec
`ansible-galaxy role init`, le remplir et l'appeler.

Le cours travaille sur **web1.lab**, avec un rôle `motd` qui pose le message
d'accueil du serveur. Le challenge vous demandera un autre rôle, sur
**db1.lab** : n'y touchez pas pendant le cours.

## 🔧 Préparation

Lancez le lab. La session s'ouvre sur votre poste, à la racine du dépôt :

```bash
dsoxlab run roles-creer-premier-role
```

Vérifiez que web1 répond :

```bash
ansible web1.lab -m ansible.builtin.ping
```

Si un lab précédent ou ma vidéo sur les rôles a laissé Apache sur web1, il
tient le port 80 et nginx ne démarrera pas à l'exercice 1. Arrêtez-le :

```bash
ansible web1.lab -b -m ansible.builtin.systemd_service -a "name=httpd state=stopped"
```

Si web1 n'a pas Apache, la commande répond `Could not find the requested
service httpd` : il n'y a rien à arrêter, passez à la suite.

## 📚 Exercice 1 : lancer un rôle fourni

Le lab fournit un rôle `webserver` et un playbook qui l'appelle. Listez le
contenu du rôle :

```bash
find labs/roles/creer-premier-role/roles/webserver
```

Ouvrez `labs/roles/creer-premier-role/playbook.yml` : il ne contient aucune
tâche, seulement `roles: - role: webserver`. Ansible trouve le rôle dans le
dossier `roles/` placé à côté du playbook.

**À vous** : ouvrez `roles/webserver/tasks/main.yml`, comptez ses tâches et
prédisez la ligne `PLAY RECAP`. Puis lancez :

```bash
ansible-playbook labs/roles/creer-premier-role/playbook.yml
```

```text
TASK [webserver : Installer nginx] *********************************************
changed: [web1.lab]

TASK [webserver : Démarrer et activer nginx] ***********************************
changed: [web1.lab]

TASK [webserver : Ouvrir le service HTTP dans firewalld] ***********************
changed: [web1.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=3    changed=3    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Chaque tâche porte le préfixe `webserver :` : dans un play à plusieurs rôles,
vous savez d'où vient chaque ligne.

Le bandeau `TASK [Gathering Facts]` n'apparaît pas toujours. Le dépôt garde
les facts en cache pendant deux heures : tant qu'ils sont en cache, Ansible ne
les collecte pas. Avec `--flush-cache`, il les recollecte et le bandeau
revient.

Vérifiez la page servie :

```bash
curl -s http://web1.lab/ | grep '<title>'
```

```text
		<title>Test Page for the HTTP Server on AlmaLinux</title>
```

C'est la page de test qu'AlmaLinux livre avec nginx.

**À vous** : relancez le même playbook et prédisez le `PLAY RECAP`. Vous
devez obtenir `changed=0` : le rôle est idempotent.

## 📚 Exercice 2 : générer un rôle

Créez un dossier d'essai et générez-y un rôle `motd` :

```bash
mkdir ~/essai-roles
ansible-galaxy role init --init-path ~/essai-roles/roles motd
```

```text
- Role motd was created successfully
```

**À vous** : prédisez les dossiers créés, puis vérifiez :

```bash
ls ~/essai-roles/roles/motd
```

```text
defaults  files  handlers  meta  README.md  tasks  templates  tests  vars
```

Huit dossiers et un `README.md`. Les fichiers `main.yml` générés ne
contiennent qu'un commentaire : à vous de les remplir. Vous n'êtes pas obligé
d'utiliser tous les dossiers. Ce rôle se servira de `defaults/`, `tasks/`,
`handlers/` et `meta/`.

## 📚 Exercice 3 : remplir le rôle

Remplacez le contenu de `~/essai-roles/roles/motd/defaults/main.yml` par une
valeur par défaut :

```yaml
---
motd_message: "Serveur géré par Ansible"
```

**À vous** : écrivez `~/essai-roles/roles/motd/tasks/main.yml`. Il contient
une seule tâche, qui utilise `ansible.builtin.copy` pour écrire
`{{ motd_message }}` dans `/etc/motd`, avec le mode `"0644"`, et qui notifie le
handler `Signaler le nouveau message`. Complétez :

```yaml
---
- name: Écrire le message d'accueil
  ansible.builtin.copy:
    content: "{{ ??? }}\n"
    dest: ???
    mode: "0644"
  notify: ???
```

Un handler peut être n'importe quelle tâche. Celui-ci affiche un message.
Écrivez `~/essai-roles/roles/motd/handlers/main.yml` :

```yaml
---
- name: Signaler le nouveau message
  ansible.builtin.debug:
    msg: "Nouveau message d'accueil : {{ motd_message }}"
```

Le nom du handler doit être identique, au caractère près, à celui de
`notify:`.

## 📚 Exercice 4 : appeler le rôle

Écrivez le playbook `~/essai-roles/motd.yml`, à côté du dossier `roles/` :

```yaml
---
- name: Poser le message d'accueil
  hosts: web1.lab
  become: true
  roles:
    - role: motd
```

**À vous** : prédisez combien de tâches s'exécutent, et si le handler part.
Puis lancez :

```bash
ansible-playbook ~/essai-roles/motd.yml
```

```text
TASK [motd : Écrire le message d'accueil] **************************************
changed: [web1.lab]

RUNNING HANDLER [motd : Signaler le nouveau message] ***************************
ok: [web1.lab] => {
    "msg": "Nouveau message d'accueil : Serveur géré par Ansible"
}

PLAY RECAP *********************************************************************
web1.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

**À vous** : prédisez ce que donnent ces deux commandes, puis lancez-les.

```bash
ansible-playbook ~/essai-roles/motd.yml
ansible-playbook ~/essai-roles/motd.yml -e motd_message=Maintenance
```

La première rend `changed=0`, sans handler : le fichier est déjà bon. La
seconde remplace la valeur de `defaults/main.yml`, le fichier change et le
handler part. Vérifiez sur web1 :

```bash
ansible web1.lab -m ansible.builtin.command -a "cat /etc/motd"
```

```text
Maintenance
```

## 📚 Exercice 5 : un rôle introuvable

Copiez le playbook ailleurs que dans `~/essai-roles`, puis lancez la copie :

```bash
cp ~/essai-roles/motd.yml ~/motd-ailleurs.yml
ansible-playbook ~/motd-ailleurs.yml
```

**À vous** : lisez l'erreur. Où Ansible a-t-il cherché le rôle ?

```text
[ERROR]: The role 'motd' was not found in: /home/<vous>/roles:/home/<vous>/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:/home/<vous>
```

Ansible cherche d'abord dans le dossier `roles/` voisin du playbook, puis
dans les chemins de `roles_path`. C'est pour cela que le challenge place son
rôle dans `challenge/roles/`, à côté de `challenge/solution.yml`.

Supprimez la copie :

```bash
rm ~/motd-ailleurs.yml
```

## 📚 Exercice 6 : la fiche d'identité

Ouvrez `~/essai-roles/roles/motd/meta/main.yml`. `init` y a mis des valeurs
d'exemple : `your name`, `your role description`, et une
`min_ansible_version` à `2.2`.

**À vous** : remplacez le contenu par une fiche réelle. Gardez au moins
l'auteur, la description, la licence, la version minimale d'Ansible entre
guillemets et la plateforme :

```yaml
---
galaxy_info:
  author: ???
  description: Pose le message d'accueil des serveurs
  license: MIT
  min_ansible_version: "2.16"
  platforms:
    - name: EL
      versions:
        - "9"
dependencies: []
```

Ouvrez aussi `~/essai-roles/roles/motd/README.md` : `init` y a mis un modèle.
Remplacez-le par trois lignes qui disent ce que fait le rôle, sa variable
`motd_message` et sa valeur par défaut.

## 🧹 Nettoyage

Remettez web1 dans son état de départ. Au départ, `/etc/motd` est vide :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "truncate -s 0 /etc/motd"
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "service=http permanent=true immediate=true state=disabled"
rm -r ~/essai-roles
```

Le cours n'a pas touché db1. Le challenge est donc intact :

```bash
dsoxlab check roles-creer-premier-role
```

Le score vaut 0 : c'est le résultat attendu.

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous demande
d'écrire un rôle `nginx-server` et de le déployer sur db1.lab.

## 💡 Pour aller plus loin

- **Pourquoi `defaults/` et pas `vars/`** : une valeur de `defaults/` se
  surcharge facilement, celle de `vars/` presque jamais. C'est le sujet du lab
  `roles/variables-defaults-vars`.
- **Préfixer les variables** par le nom du rôle (`motd_message`,
  `webserver_state`) évite qu'elles entrent en collision avec celles d'un
  autre rôle.
- **`firewalld` vient de la collection `ansible.posix`**, pas
  d'`ansible.builtin` : les modules propres à une famille de systèmes vivent
  dans des collections.
