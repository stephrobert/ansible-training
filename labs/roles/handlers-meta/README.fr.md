# Lab 60 : rôles, `handlers/` et `meta/`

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

🔗 [**Rôles Ansible : handlers et meta**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/handlers-meta/)

La leçon pose la règle : la configuration change, `reloaded` ; le binaire
change, `restarted`. Elle montre aussi qu'un handler ne part que si une tâche
qui le nomme rend `changed`. Ce cours vous fait observer ces règles sur un vrai
rôle, puis reproduire deux cas que la leçon décrit :

- un handler qui réussit alors que le service n'a pas pris la nouvelle
  configuration ;
- une trace horodatée qui fabrique un changement à chaque passage.

Le lab fournit un rôle complet, `roles/webserver`, et un `playbook.yml` qui
l'applique sur **web1.lab**. Le cours travaille sur web1. Le challenge, lui,
porte sur **db1.lab** : n'y touchez pas pendant le cours.

## 🔧 Préparation

Lancez le lab. La session s'ouvre sur votre poste, à la racine du dépôt :

```bash
dsoxlab run roles-handlers-meta
```

Vérifiez que web1 répond :

```bash
ansible web1.lab -m ansible.builtin.ping
```

## 📚 Exercice 1 : qui notifie quoi

Repérez les `notify:` du rôle :

```bash
grep -n -B6 'notify' labs/roles/handlers-meta/roles/webserver/tasks/main.yml
```

Puis ouvrez `labs/roles/handlers-meta/roles/webserver/handlers/main.yml`. Il
définit trois handlers : `Restart nginx`, `Reload nginx` et `Notify deployment`.

**À vous** : pour chaque tâche qui porte un `notify:`, notez le handler qu'elle
déclenche, puis vérifiez qu'il suit la règle de la leçon.

| Tâche | Handler notifié | Ce qui change |
| --- | --- | --- |
| Installer le paquet nginx | ? | ? |
| Supprimer la conf par défaut conflictuelle | ? | ? |
| Déployer nginx.conf depuis le template | ? | ? |
| Tracer le déploiement | ? | ? |

Deux remarques sur ce que vous venez de lire :

- `Notify deployment` n'est pas un service : c'est une tâche `copy` qui écrit
  `/var/log/deploy-notification.log`. Un handler peut être n'importe quelle
  tâche ;
- « Déployer la page d'accueil » ne notifie rien : nginx sert la nouvelle page
  sans être rechargé.

## 📚 Exercice 2 : prédire les handlers, puis lancer

nginx n'est pas installé sur web1. **À vous** : avant de lancer le playbook,
prédisez combien de bandeaux `RUNNING HANDLER` vont s'afficher. Puis lancez :

```bash
ansible-playbook labs/roles/handlers-meta/playbook.yml
```

Extrait de la sortie :

```text
RUNNING HANDLER [webserver : Restart nginx] ************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Reload nginx] *************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Notify deployment] ********************************
changed: [web1.lab]

PLAY RECAP *********************************************************************
web1.lab                   : ok=10   changed=9    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Les trois handlers passent **une fois chacun**, à la fin des tâches du rôle.
`Reload nginx` est notifié par deux tâches, mais ne tourne qu'une fois.

Vérifiez que la page est servie :

```bash
curl http://web1.lab/
```

```text
<h1>Hello from web1.lab</h1>
```

**À vous** : prédisez la ligne `PLAY RECAP` d'un second passage sans rien
changer, puis relancez le même playbook. Vous devez obtenir `changed=0` et
aucun bandeau `RUNNING HANDLER` : aucune tâche ne change, donc rien ne notifie
les handlers.

## 📚 Exercice 3 : un handler qui réussit, un service qui refuse

Changez le port d'écoute pour ce passage seulement, avec `-e`. **À vous** :
prédisez quels handlers vont partir, puis lancez :

```bash
ansible-playbook labs/roles/handlers-meta/playbook.yml -e webserver_listen_port=8081
```

```text
RUNNING HANDLER [webserver : Reload nginx] *************************************
changed: [web1.lab]

RUNNING HANDLER [webserver : Notify deployment] ********************************
changed: [web1.lab]
```

Le template et la trace portent le port : ils changent, donc `Reload nginx` et
`Notify deployment` partent. Le paquet n'a pas changé : `Restart nginx` ne part
pas. Tout est vert. Testez pourtant le nouveau port :

```bash
curl http://web1.lab:8081/
```

`curl` n'obtient aucune réponse. **À vous** : diagnostiquez avec ces trois
commandes. Que dit la trace, sur quel port nginx écoute-t-il vraiment, et
pourquoi ?

```bash
ansible web1.lab -b -m ansible.builtin.command -a "cat /var/log/deploy-notification.log"
ansible web1.lab -b -m ansible.builtin.command -a "ss -tlnp"
ansible web1.lab -b -m ansible.builtin.command -a "tail -1 /var/log/nginx/error.log"
```

```text
Deployment completed
Host: web1.lab
Webserver port: 8081

LISTEN 0      511          0.0.0.0:80        0.0.0.0:*    users:(("nginx",...

[emerg] 7268#7268: bind() to 0.0.0.0:8081 failed (13: Permission denied)
```

La trace annonce 8081, mais nginx écoute toujours sur 80. Un `reloaded` envoie
un signal à nginx et rend la main. nginx lit alors la nouvelle configuration,
n'arrive pas à ouvrir le port 8081, et garde l'ancienne. Le refus vient de
SELinux : sur AlmaLinux, un serveur web n'a le droit d'écouter que sur certains
ports. Listez-les, puis cherchez dans la sortie les lignes `http_port_t` et
`http_cache_port_t` :

```bash
ansible web1.lab -b -m ansible.builtin.command -a "semanage port -l"
```

```text
http_cache_port_t              tcp      8080, 8118, 8123, 10001-10010
http_port_t                    tcp      80, 81, 443, 488, 8008, 8009, 8443, 9000
```

Un handler `changed` dit qu'Ansible a envoyé l'ordre, pas que le service l'a
appliqué. Seul un test sur le service lui-même le prouve. C'est pour cela que
la leçon place un test après un `meta: flush_handlers`.

**À vous** : relancez le playbook avec un port autorisé, `8008`, puis vérifiez
avec `curl http://web1.lab:8008/` que la page répond.

## 📚 Exercice 4 : un faux changement

La tâche « Tracer le déploiement » écrit un contenu stable : l'hôte et le port.
C'est ce qui la rend idempotente. Voici ce qui se passe avec un horodatage.
Lancez deux fois la même commande, qui écrit l'heure courante dans un fichier :

```bash
ansible web1.lab -m ansible.builtin.copy -a "dest=/tmp/trace-horodatee.txt content={{ now() }}"
ansible web1.lab -m ansible.builtin.copy -a "dest=/tmp/trace-horodatee.txt content={{ now() }}"
```

**À vous** : notez l'état rendu par le second passage. Les deux rendent
`CHANGED` : le contenu diffère à chaque fois, donc `copy` écrit à chaque fois.
Dans un rôle, une telle tâche notifierait son handler à chaque exécution, même
quand rien n'a bougé. C'est la plainte de la prod dans le scénario du
challenge.

## 📚 Exercice 5 : la carte d'identité du rôle

Ouvrez `labs/roles/handlers-meta/roles/webserver/meta/main.yml`. **À vous** :
retrouvez la version minimale d'Ansible demandée, les plateformes déclarées et
la liste des dépendances.

Lancez ensuite `ansible-lint` sur le rôle :

```bash
ansible-lint labs/roles/handlers-meta/roles/webserver
```

```text
Passed: 0 failure(s), 0 warning(s) in 7 files processed of 7 encountered. Profile 'production' was required, and it passed.
```

Le dépôt demande le profil `production`, le plus strict, dans sa
configuration d'`ansible-lint` : le rôle le passe.

**À vous** : supprimez la ligne `min_ansible_version` de `meta/main.yml`,
prédisez la réponse d'`ansible-lint`, puis relancez-le.

```text
schema[meta]: $.galaxy_info 'min_ansible_version' is a required property.
...
Failed: 1 failure(s), 0 warning(s) in 7 files processed of 7 encountered. Profile 'production' was required, but 'min' profile passed.
```

Remettez ensuite le fichier dans son état d'origine : le challenge utilise ce
même rôle.

```bash
git restore labs/roles/handlers-meta/roles/webserver/meta/main.yml
```

## 🧹 Nettoyage

Retirez ce que le cours a posé sur web1. Le paquet `nginx` en installe deux
autres, `nginx-core`, qui porte le service, et `nginx-filesystem` : retirez
les trois.

```bash
ansible web1.lab -b -m ansible.builtin.dnf -a "name=nginx,nginx-core,nginx-filesystem state=absent"
ansible web1.lab -b -m ansible.builtin.file -a "path=/etc/nginx state=absent"
ansible web1.lab -b -m ansible.builtin.shell -a "rm -f /var/log/webserver-deploy.log /var/log/deploy-notification.log /tmp/trace-horodatee.txt"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=80/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8081/tcp permanent=true immediate=true state=disabled"
ansible web1.lab -b -m ansible.posix.firewalld -a "port=8008/tcp permanent=true immediate=true state=disabled"
```

Le cours n'a pas touché db1. Le challenge est donc intact :

```bash
dsoxlab check roles-handlers-meta
```

Le score est de 0 : c'est le résultat attendu.

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`listen:`** sur un handler : plusieurs handlers écoutent un même nom de
  notification.
- **`force_handlers: true`** au niveau du play : les handlers en attente
  tournent même si une tâche échoue ensuite.
- **`dependencies:`** dans `meta/main.yml` : d'autres rôles à exécuter
  **avant** le vôtre. Couvert au lab sur les dépendances.
