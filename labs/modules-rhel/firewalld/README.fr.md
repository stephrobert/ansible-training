# Lab : le module `firewalld` (gérer le pare-feu RHEL)

> **Lab autonome.** Pré-requis : les VM du lab répondent au ping Ansible, et la
> collection `ansible.posix` est installée
> (`ansible-galaxy collection install -r requirements.yml --no-deps` depuis la
> racine du dépôt).
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping
> ```

## Rappel

[**Module firewalld Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-firewalld/)

`ansible.posix.firewalld` pilote firewalld, le pare-feu par défaut d'AlmaLinux,
Rocky Linux et RHEL. Il autorise un service prédéfini (`service:`), ouvre un
port (`port:`), crée une zone ou range une règle dans une zone (`zone:`).

firewalld tient deux configurations. Le **runtime** est ce qui filtre en ce
moment ; il disparaît au rechargement et au redémarrage. La configuration
**permanente** est écrite dans `/etc/firewalld/` ; elle est relue au
rechargement et au démarrage. Les options `permanent:` et `immediate:` disent
laquelle des deux la tâche modifie.

## Objectifs

À la fin de ce lab, vous saurez :

1. Lire l'état du pare-feu d'une machine.
2. Autoriser un service prédéfini et vérifier son effet depuis le réseau.
3. Prévoir ce que font `permanent:` et `immediate:`, seuls ou ensemble.
4. Recharger firewalld depuis Ansible, et savoir quand c'est nécessaire.
5. Créer une zone et y ranger une règle.
6. Retirer une règle, et savoir ce que le module peut faire quand firewalld est
   arrêté.

## Préparation

Le cours travaille sur **web2.lab** ; le challenge, lui, porte sur web1.lab.
`dsoxlab run modules-rhel-firewalld` remet le pare-feu des deux machines dans
son état de départ. Écrivez vos playbooks dans
`labs/modules-rhel/firewalld/lab.yml`, et lancez-les depuis la racine du dépôt :

```bash
ansible-playbook labs/modules-rhel/firewalld/lab.yml
```

## Exercice 1 : lire l'état du pare-feu

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --list-all"
```

La sortie commence par `public (active)` : `public` est la zone par défaut, et
elle s'applique à l'interface `eth0`. La ligne `services:` donne ce qui est
autorisé : `cockpit dhcpv6-client ssh`. Tout le reste est refusé.

`firewall-cmd --list-all` lit le runtime. Ajoutez `--permanent` pour lire la
configuration permanente. Les deux sont identiques pour l'instant.

## Exercice 2 : Apache derrière le pare-feu

Ce playbook installe Apache sur web2 et le démarre :

```yaml
---
- name: Servir une page sur web2
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Installer Apache
      ansible.builtin.dnf:
        name: httpd
        state: present

    - name: Poser une page
      ansible.builtin.copy:
        dest: /var/www/html/index.html
        content: "Apache sur web2\n"
        mode: "0644"

    - name: Démarrer Apache
      ansible.builtin.systemd_service:
        name: httpd
        state: started
        enabled: true
```

Jouez-le. Apache tourne. Avant de lancer la commande suivante depuis votre poste,
notez ce qu'elle va afficher :

```bash
curl -m 5 http://web2.lab/
```

<details><summary>Réponse</summary>

```text
curl: (7) Failed to connect to web2.lab port 80 after 0 ms: Could not connect to server
```

Apache écoute, mais firewalld refuse la connexion : le service `http` n'est pas
autorisé dans la zone `public`.

</details>

Ajoutez une tâche qui autorise le service prédéfini `http`, dans le runtime et
dans la configuration permanente :

```yaml
    - name: Autoriser HTTP
      ansible.posix.firewalld:
        service: ???
        state: enabled
        permanent: ???
        immediate: ???
```

Jouez le playbook, puis relancez `curl` : il affiche `Apache sur web2`. Rejouez
le playbook : la tâche répond `ok`.

<details><summary>Une solution</summary>

```yaml
        service: http
        state: enabled
        permanent: true
        immediate: true
```

</details>

Un service prédéfini regroupe des ports sous un nom : `http`, c'est `80/tcp`.
`firewall-cmd --get-services` les liste tous. Un nom de service se relit plus
facilement qu'un numéro de port.

## Exercice 3 : `permanent` seul, puis le rechargement

Remplacez les tâches du playbook par celle-ci, qui ouvre le port `8008/tcp` :

```yaml
    - name: Ouvrir 8008 en permanent seulement
      ansible.posix.firewalld:
        port: 8008/tcp
        state: enabled
        permanent: true
```

Avant de la jouer, notez où le port apparaîtra : dans le runtime, dans la
configuration permanente, ou dans les deux. Jouez-la, puis vérifiez :

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --list-ports"
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --permanent --list-ports"
```

<details><summary>Réponse</summary>

Le runtime ne contient rien, la configuration permanente contient `8008/tcp`.
Le port n'est donc pas ouvert : il le sera après un rechargement ou un
redémarrage.

</details>

Rechargez firewalld depuis le playbook. Le module `systemd_service` le fait avec
l'état `reloaded`, qui relit la configuration permanente sans couper les
connexions en cours :

```yaml
    - name: Recharger firewalld
      ansible.builtin.systemd_service:
        name: firewalld
        state: ???
```

Relancez les deux commandes : `8008/tcp` est maintenant dans les deux.

<details><summary>Une solution</summary>

```yaml
        state: reloaded
```

La tâche répond `changed` à chaque passage : un rechargement s'exécute toujours.
Dans un vrai playbook, on la place dans un handler, notifié seulement quand une
règle permanente a changé.

</details>

## Exercice 4 : `immediate` seul

Ajoutez une tâche qui ouvre `8009/tcp` avec `immediate: true` et sans
`permanent:`, puis jouez le playbook.

Avant de relire les deux listes de ports, notez où apparaît `8009/tcp`.

Placez ensuite la tâche de rechargement de l'exercice 3 après cette tâche,
rejouez le playbook, puis relisez les deux listes. Notez où est `8009/tcp`
avant de les relire.

<details><summary>Réponse</summary>

Après la tâche, `8009/tcp` est dans le runtime seulement. Le rechargement relit
la configuration permanente et remplace le runtime : `8009/tcp` disparaît. Un
redémarrage aurait le même effet. Une tâche sans `permanent:` ni `immediate:`
se comporte comme celle-ci : le module répond
`Non-permanent operation, Changed port ... to enabled`.

C'est le piège qui fait perdre des règles au redémarrage : tout marche jusqu'à
la maintenance suivante. Pour une règle qui doit durer, écrivez
`permanent: true` et `immediate: true`.

</details>

## Exercice 5 : créer une zone

Une zone regroupe des règles qui s'appliquent à des interfaces ou à des
adresses sources. Le module crée une zone avec `zone:` et `state: present` :

```yaml
    - name: Créer la zone atelier
      ansible.posix.firewalld:
        zone: atelier
        state: present
        permanent: true
```

Ajoutez à la suite une tâche qui autorise `http` dans cette zone, avec
`zone: atelier`, `permanent: true` et `immediate: true`. Avant de jouer le
playbook, notez ce que répondra cette seconde tâche.

<details><summary>Réponse</summary>

Elle échoue :

```text
ERROR: Exception caught: org.fedoraproject.FirewallD1.Exception: INVALID_ZONE: atelier
```

La zone n'existe que dans la configuration permanente. `immediate: true`
demande de modifier le runtime, où elle n'existe pas encore. Une zone ne se crée
qu'en permanent : avec `immediate: true` sur la tâche de création, le module
refuse avec `Zone operations must be permanent`.

</details>

Placez la tâche de rechargement entre la création de la zone et la règle, puis
rejouez. Vérifiez :

```bash
ansible web2.lab -m ansible.builtin.command -a "firewall-cmd --zone=atelier --list-all"
```

La ligne `services:` affiche `http`. La zone n'a encore ni interface ni source :
elle ne filtre aucun trafic. L'option `source:` du module lui en donne une, par
exemple `source: 192.0.2.0/24`.

Attention au choix de la source : une adresse rattachée à une zone qui
n'autorise pas `ssh` ne peut plus ouvrir de nouvelle connexion SSH vers la
machine. Les sessions déjà ouvertes tiennent, ce qui cache la coupure jusqu'à
la connexion suivante. Ne rattachez jamais l'adresse du control node, ni le
réseau du lab (`10.10.20.0/24`), à une telle zone.

Ne changez pas la zone par défaut d'une machine distante sans plan de retour :
la zone par défaut s'applique aux interfaces qui ne sont rangées nulle part, et
la connexion SSH d'Ansible en dépend.

## Exercice 6 : retirer une règle

Le module n'a pas d'état `absent` pour une règle : on la retire avec
`state: disabled`. Écrivez une tâche qui ferme `8008/tcp` dans le runtime et
dans la configuration permanente, jouez-la, puis vérifiez les deux listes de
ports.

<details><summary>Une solution</summary>

```yaml
    - name: Fermer 8008
      ansible.posix.firewalld:
        port: 8008/tcp
        state: disabled
        permanent: true
        immediate: true
```

</details>

## Exercice 7 : firewalld arrêté

Arrêtez firewalld sur web2 :

```bash
ansible web2.lab -m ansible.builtin.systemd_service -a "name=firewalld state=stopped"
```

Jouez une tâche qui ouvre `7000/tcp` avec `permanent: true` et
`immediate: true`. Elle échoue :

```text
firewall is not currently running, unable to perform immediate actions without a running firewall daemon
```

Retirez `immediate: true` et rejouez. Avant, notez ce que la tâche va répondre.

<details><summary>Réponse</summary>

Elle répond `changed`, avec `(offline operation)` dans son message : le module
écrit la configuration permanente sans firewalld. Redémarrez firewalld :

```bash
ansible web2.lab -m ansible.builtin.systemd_service -a "name=firewalld state=started enabled=true"
```

`firewall-cmd --list-ports` affiche `7000/tcp` : au démarrage, firewalld a lu
la configuration permanente.

</details>

Dans un playbook, démarrez et activez firewalld avant la première règle, avec
`ansible.builtin.systemd_service` et `state: started`, `enabled: true`.

## Nettoyage

```bash
dsoxlab clean modules-rhel-firewalld
```

La commande retire Apache, la zone `atelier` et les ports ouverts par le cours
sur web2, et remet web1 dans son état de départ.

## À retenir

- `permanent: true` écrit la configuration relue au démarrage ; `immediate: true`
  modifie le runtime. Pour une règle qui doit durer : les deux.
- Une règle du runtime seul disparaît au rechargement et au redémarrage.
- `systemd_service` avec `state: reloaded` relit la configuration permanente.
- Une zone se crée en permanent seulement, et n'existe dans le runtime qu'après
  un rechargement.
- On retire une règle avec `state: disabled`.
- firewalld arrêté : `immediate: true` échoue, `permanent: true` seul passe.

## Questions de réflexion

1. Un collègue a ouvert un port avec `permanent: true` seulement. Le service est
   injoignable, mais le port apparaît dans `--permanent --list-ports`. Que
   s'est-il passé, et quelles sont les deux façons de corriger ?
2. Votre playbook crée une zone puis y ajoute une règle. Où placez-vous le
   rechargement, et pourquoi pas dans un handler ?
3. Pourquoi un test qui lit `--permanent` ne prouve-t-il pas qu'une règle
   survivra au redémarrage, alors qu'un redémarrage suivi de `--list-ports` le
   prouve ?

## Challenge final

L'énoncé est dans [`challenge/README.fr.md`](challenge/README.fr.md).

## Pour aller plus loin

- `rich_rule:` écrit des règles détaillées : adresse source, limite de débit,
  journalisation.
- `ansible.posix.firewalld_info` lit l'état des zones sans rien modifier. Il
  sert à vérifier, pas à créer.
- Un service personnalisé se déclare dans
  `/etc/firewalld/services/<nom>.xml`, puis s'autorise avec `service:`.

## Linter avec `ansible-lint`

```bash
ansible-lint labs/modules-rhel/firewalld/lab.yml
ansible-lint labs/modules-rhel/firewalld/challenge/solution.yml
```
