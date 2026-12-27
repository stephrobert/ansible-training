# Lab 71 : consommer un rôle avec `roles:`, `import_role` et `include_role`

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```
>
> Si KO, lancez `mise install && dsoxlab provision` à la racine du repo (cf.
> [README racine](../../../README.fr.md#installation) pour les détails).

## 🧠 Rappel

🔗 [**Consommer un rôle Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/consommer-role/)

Un play peut appeler un rôle de trois façons. Elles ne diffèrent pas par ce que
fait le rôle, mais par le moment où Ansible le charge :

| Forme | Où elle s'écrit | Quand le rôle est chargé |
| --- | --- | --- |
| `roles:` | au niveau du play | à la lecture du playbook, avant toute tâche |
| `import_role:` | dans `tasks:` | à la lecture du playbook |
| `include_role:` | dans `tasks:` | à l'exécution, au moment où la tâche arrive |

Un rôle chargé à la lecture voit ses tâches recopiées dans le play. Un `when:`
ou un `tags:` posé sur l'appel est alors recopié sur **chacune** de ses tâches,
et le `when:` est évalué tâche par tâche, à l'exécution. Un rôle inclus n'est
chargé que si son `when:` est vrai.

Le cours travaille sur **web1.lab**. Le challenge, lui, porte sur **db1.lab** :
n'y touchez pas pendant le cours.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Appeler un rôle avec `roles:`, et placer ses tâches par rapport à
   `pre_tasks`, `tasks` et `post_tasks`.
2. Appeler un autre point d'entrée du rôle avec `tasks_from:`.
3. Prévoir ce qu'affiche `--list-tasks` selon la forme d'appel.
4. Dire quelles variables du rôle restent visibles dans le play après l'appel.
5. Choisir `include_role` quand le rôle est conditionnel, en boucle, ou absent
   de certaines machines.

## 🔧 Préparation

Lancez le lab. La session s'ouvre sur votre poste, à la racine du dépôt :

```bash
dsoxlab run roles-consommer-role
```

Vérifiez que web1 répond :

```bash
ansible web1.lab -m ansible.builtin.ping
```

Le lab fournit le rôle `roles/webserver`. Il a deux points d'entrée :

- `tasks/main.yml` installe et configure nginx ;
- `tasks/stamp.yml` écrit `/tmp/consommer-<nom>.txt`, où `<nom>` vient de la
  variable `webserver_invocation`. Ce fichier prouve que l'appel a eu lieu.

Vos playbooks du cours s'écrivent dans `labs/roles/consommer-role/`, à côté du
dossier `roles/`. Ansible cherche les rôles dans le dossier `roles/` voisin du
playbook : vous n'avez rien à régler pour qu'il trouve `webserver`.

## 📚 Exercice 1 : `roles:` et l'ordre d'exécution

Créez `labs/roles/consommer-role/cours-ordre.yml` et complétez les `???` :
le rôle `webserver`, à l'écoute sur le port 8008.

```yaml
---
- name: Ordre d'exécution
  hosts: web1.lab
  become: true
  gather_facts: false
  pre_tasks:
    - name: Message pre_tasks
      ansible.builtin.debug:
        msg: "pre_tasks"
  roles:
    - role: ???
      vars:
        webserver_listen_port: ???
  tasks:
    - name: Message tasks
      ansible.builtin.debug:
        msg: "tasks"
  post_tasks:
    - name: Message post_tasks
      ansible.builtin.debug:
        msg: "post_tasks"
```

**À vous** : avant de lancer, écrivez dans quel ordre vont passer les trois
messages, les tâches du rôle et le handler `Restart nginx`. Puis lancez :

```bash
ansible-playbook labs/roles/consommer-role/cours-ordre.yml
```

Extrait de la sortie (les lignes `ok:` et `changed:` sont retirées) :

```text
TASK [Message pre_tasks] *******************************************************
TASK [webserver : Installer le paquet nginx] ***********************************
TASK [webserver : Supprimer la conf par défaut conflictuelle] ******************
TASK [webserver : Déployer nginx.conf depuis le template (utilise les variables)] ***
TASK [webserver : Déployer la page d'accueil personnalisée] ********************
TASK [webserver : Ouvrir le port HTTP custom dans firewalld] *******************
TASK [webserver : Démarrer et activer nginx] ***********************************
TASK [Message tasks] ***********************************************************
RUNNING HANDLER [webserver : Restart nginx] ************************************
TASK [Message post_tasks] ******************************************************
```

Les tâches du rôle passent entre `pre_tasks` et `tasks`. Le handler notifié par
le rôle ne part pas juste après le rôle : il attend la fin de `tasks`, et passe
avant `post_tasks`.

Vérifiez que nginx répond sur le port demandé :

```bash
curl http://web1.lab:8008/
```

```text
<h1>Hello from web1.lab</h1>
```

## 📚 Exercice 2 : un `when:` sur un rôle de `roles:`

On lit parfois qu'un rôle appelé par `roles:` ne peut pas être conditionnel.
Vérifiez-le. Ajoutez une ligne `when: false` sous `role:`, au même niveau que
`vars:` :

```yaml
  roles:
    - role: webserver
      vars:
        webserver_listen_port: 8008
      when: false
```

Retirez aussi les `pre_tasks`, `tasks` et `post_tasks`, pour ne garder que le
rôle. **À vous** : le playbook va-t-il être refusé, ignorer le rôle en entier,
ou passer chaque tâche du rôle ? Lancez-le pour le savoir.

```bash
ansible-playbook labs/roles/consommer-role/cours-ordre.yml
```

```text
web1.lab                   : ok=0    changed=0    unreachable=0    failed=0    skipped=6    rescued=0    ignored=0
```

Le `when:` est accepté. Il est recopié sur les 6 tâches du rôle, qui sont
chacune évaluées puis sautées : `skipped=6`. Le rôle a bien été chargé.

## 📚 Exercice 3 : `tasks_from` et `--list-tasks`

Un rôle peut avoir plusieurs fichiers de tâches. `tasks_from:` choisit lequel
lancer à la place de `main.yml`. Il prend le nom du fichier **sans** `.yml`.

Créez `labs/roles/consommer-role/cours-formes.yml` et complétez les `???` pour
que les deux appels lancent `tasks/stamp.yml` :

```yaml
---
- name: Deux formes
  hosts: web1.lab
  become: true
  gather_facts: false
  tasks:
    - name: Importer la trace
      ansible.builtin.import_role:
        name: webserver
        tasks_from: ???
      vars:
        webserver_invocation: cours-import

    - name: Inclure la trace
      ansible.builtin.include_role:
        name: webserver
        tasks_from: ???
      vars:
        webserver_invocation: cours-include
```

`--list-tasks` affiche les tâches que le playbook va jouer, sans rien lancer.
**À vous** : avant de lancer la commande, écrivez les deux lignes que vous
attendez sous `tasks:`.

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml --list-tasks
```

```text
    tasks:
      webserver : Tracer l'invocation du rôle	TAGS: []
      Inclure la trace	TAGS: []
```

L'import est déjà remplacé par la tâche du rôle : Ansible l'a lue en chargeant
le playbook. L'include n'est encore qu'une tâche : son contenu ne sera connu
qu'à l'exécution. Lancez maintenant le playbook, puis lisez les deux traces :

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml
ansible web1.lab -m ansible.builtin.command -a "cat /tmp/consommer-cours-import.txt /tmp/consommer-cours-include.txt"
```

```text
webserver consommé via cours-import
webserver consommé via cours-include
```

## 📚 Exercice 4 : les variables du rôle, après l'appel

Le rôle définit `webserver_listen_port: 80` dans `defaults/main.yml`. Ajoutez à
la fin de `cours-formes.yml` une tâche qui affiche cette variable vue depuis le
play :

```yaml
    - name: Port vu par le play
      ansible.builtin.debug:
        msg: "{{ webserver_listen_port | default('invisible') }}"
```

Le filtre `default('invisible')` affiche `invisible` quand la variable n'existe
pas pour le play.

**À vous** : prédisez le message dans deux cas. D'abord avec les deux appels,
puis en commentant la tâche « Importer la trace » (un `#` en début de
chacune de ses lignes) pour ne garder que l'include. Lancez le playbook après
chaque modification.

```text
Avec l'import :              "msg": 80
Avec l'include seul :        "msg": "invisible"
```

Un rôle importé expose ses variables par défaut au reste du play. Un rôle
inclus les garde pour lui. L'option `public: true` d'`include_role` change ce
comportement.

## 📚 Exercice 5 : ce que seul `include_role` permet

Créez `labs/roles/consommer-role/cours-absent.yml`. Il appelle un rôle qui
n'existe pas, sous une condition fausse :

```yaml
---
- name: Rôle absent
  hosts: web1.lab
  gather_facts: false
  tasks:
    - name: Message de départ
      ansible.builtin.debug:
        msg: "le play a démarré"

    - name: Inclure un rôle qui n'existe pas
      ansible.builtin.include_role:
        name: inexistant
      when: false
```

Lancez-le, puis remplacez `include_role` par `import_role` et relancez.
**À vous** : avant chaque lancement, dites si le message « le play a démarré »
va s'afficher.

```bash
ansible-playbook labs/roles/consommer-role/cours-absent.yml
```

Avec `include_role`, le message s'affiche et la tâche est sautée
(`ok=1 skipped=1`). Avec `import_role`, rien ne démarre :

```text
[ERROR]: The role 'inexistant' was not found in: …/labs/roles/consommer-role/roles:~/.ansible/roles:/usr/share/ansible/roles:/etc/ansible/roles:…
```

Le `when: false` n'empêche pas l'import : le rôle est cherché à la lecture du
playbook, avant toute condition. Pour un rôle qui n'est installé que sur
certaines machines de contrôle, ou qui ne doit être chargé que dans certains
cas, il faut `include_role`.

La boucle donne le même écart. Dans `cours-formes.yml`, ajoutez `loop:` sur
l'include :

```yaml
    - name: Inclure la trace pour chaque nom
      ansible.builtin.include_role:
        name: webserver
        tasks_from: stamp
      vars:
        webserver_invocation: "{{ item }}"
      loop:
        - boucle-a
        - boucle-b
```

Lancez : deux fichiers `/tmp/consommer-boucle-a.txt` et
`/tmp/consommer-boucle-b.txt` apparaissent. Remplacez ensuite `include_role`
par `import_role` dans cette tâche, et relancez :

```text
[ERROR]: You cannot use loops on 'import_role' statements. You should use 'include_role' instead.
```

## 📚 Exercice 6 : `tags:` sur un import et sur un include

Dans `cours-formes.yml`, supprimez la tâche de boucle et décommentez
« Importer la trace ». Ajoutez `tags: trace` sur « Importer la trace » et sur « Inclure
la trace », au même niveau que `vars:`.

**À vous** : avec `--tags trace`, Ansible ne joue que les tâches qui portent ce
tag. Les deux tâches `Tracer l'invocation du rôle` vont-elles tourner ?

```bash
ansible-playbook labs/roles/consommer-role/cours-formes.yml --tags trace
```

```text
TASK [webserver : Tracer l'invocation du rôle] *********************************
TASK [Inclure la trace] ********************************************************
included: webserver for web1.lab
```

Le tag de l'import a été recopié sur la tâche du rôle, qui tourne. Le tag de
l'include ne porte que sur l'include lui-même : le rôle est inclus, mais sa
tâche n'a pas le tag et ne tourne pas. Pour donner un tag aux tâches d'un rôle
inclus, `include_role` a l'option `apply:`.

## 🧹 Nettoyage

Retirez ce que le cours a posé sur web1. Le paquet `nginx` en installe deux
autres, `nginx-core`, qui porte le service, et `nginx-filesystem` : retirez
les trois.

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8008/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.builtin.shell -a "rm -f /tmp/consommer-cours-*.txt /tmp/consommer-boucle-*.txt"
rm labs/roles/consommer-role/cours-ordre.yml labs/roles/consommer-role/cours-formes.yml labs/roles/consommer-role/cours-absent.yml
git status --short
```

`git status --short` ne doit rien afficher.

## 🔍 À retenir

- **`roles:`** est la forme par défaut, pour un rôle que le play applique
  toujours. Un `when:` y est possible, recopié sur chaque tâche.
- **`import_role:`** place le rôle au milieu des tâches. Ses tags et ses
  conditions sont recopiés sur chaque tâche, et ses variables par défaut restent
  visibles dans le play.
- **`include_role:`** charge le rôle à l'exécution. C'est la forme qu'il faut
  pour une boucle, pour un rôle absent de certaines machines, ou pour ne pas
  charger le rôle quand la condition est fausse.

## 🤔 Questions de réflexion

1. Vous avez trois rôles, `webserver`, `database` et `cache`. Le play doit
   lancer celui que nomme la variable `app_role`. Quelle forme utiliser, et
   pourquoi pas `roles:` ?
2. Vous voulez pouvoir lancer seulement le rôle `firewall` avec
   `--tags firewall`. Avec quelle forme le tag atteint-il les tâches du rôle
   sans option supplémentaire ?
3. Ce play doit tourner sur des machines de contrôle où le rôle `monitoring`
   n'est pas toujours installé. Qu'arrive-t-il quand il est absent, et que
   faut-il changer ?

   ```yaml
   - name: Ajouter la supervision
     ansible.builtin.import_role:
       name: monitoring
     when: monitoring_enabled | bool
   ```

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`apply:`** sur `include_role` : donner des `tags:` ou un `become:` aux
  tâches du rôle inclus.
- **`public: true`** sur `include_role` : rendre les variables du rôle visibles
  dans le play après l'inclusion.
