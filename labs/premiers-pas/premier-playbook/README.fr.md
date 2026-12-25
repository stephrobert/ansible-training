# Premier playbook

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

🔗 [**Premier playbook Ansible : installer nginx, ouvrir le port 80, démarrer le service**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/premier-playbook/)

Un playbook est un fichier YAML qui décrit l'état voulu d'une ou plusieurs
machines. Il contient un ou plusieurs **plays** : chacun nomme les machines
visées (`hosts:`) et la liste des **tâches** à jouer dans l'ordre. Chaque tâche
appelle un **module**, qui fait une seule chose : installer un paquet, démarrer
un service, ouvrir un port.

```yaml
---
- name: <nom du play>            # texte libre, affiché pendant l'exécution
  hosts: <machines visées>       # un nom, un groupe de l'inventaire, all
  become: true                   # passer root par sudo
  gather_facts: false            # ne pas collecter les facts (plus rapide)
  tasks:
    - name: <ce que fait la tâche>
      ansible.builtin.<module>:
        <paramètre>: <valeur>
```

| Besoin | Module |
| --- | --- |
| Installer ou retirer un paquet | `ansible.builtin.dnf` |
| Démarrer un service, l'activer au démarrage | `ansible.builtin.systemd` |
| Ouvrir un service dans firewalld | `ansible.posix.firewalld` |
| Poser un fichier avec un contenu donné | `ansible.builtin.copy` |
| Supprimer un fichier | `ansible.builtin.file` |
| Lancer une commande | `ansible.builtin.command` |
| Garder un résultat, l'afficher | `register:` et `ansible.builtin.debug` |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Écrire un playbook et lire son `PLAY RECAP`.
2. Démarrer et activer un service, et reconnaître une tâche qui n'est pas
   idempotente.
3. Ouvrir un service firewalld maintenant et après un redémarrage, et le
   vérifier depuis une autre machine.
4. Poser un fichier avec un contenu exact.
5. Garder la sortie d'une tâche avec `register:` et l'afficher.
6. Écrire seul un playbook qui défait ce que vous avez posé.

## 🔧 Préparation

Les exercices se font sur **web2.lab**. Le challenge, lui, porte sur db1.lab :
vous n'y touchez pas pendant le cours.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/premier-playbook
mkdir essai
cd essai
```

Dans ce dossier, `ansible` et `ansible-playbook` utilisent la configuration du
dépôt : l'inventaire connaît les quatre machines. Cette configuration ajoute
une ligne de date sous chaque `TASK` et un récapitulatif des durées en fin de
playbook. Les sorties ci-dessous sont raccourcies : ni lignes de date, ni
récapitulatif, ni lignes vides.

## 📚 Exercice 1 : un playbook, un paquet

Créez `cours.yml` dans `essai/` :

```yaml
---
- name: Exercices du cours
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Installer vsftpd
      ansible.builtin.dnf:
        name: vsftpd
        state: present
```

Jouez-le :

```bash
ansible-playbook cours.yml
```

```text
PLAY [Exercices du cours] ******************************************************
TASK [Installer vsftpd] ********************************************************
changed: [web2.lab]
PLAY RECAP *********************************************************************
web2.lab                   : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Le `PLAY RECAP` compte les tâches de chaque machine :

| Colonne | Ce qu'elle compte |
| --- | --- |
| `ok` | les tâches qui ont abouti, qu'elles aient changé quelque chose ou non |
| `changed` | celles qui ont modifié la machine |
| `failed` | celles qui ont échoué ; le play s'arrête pour cette machine |
| `unreachable` | la machine n'a pas répondu en SSH |
| `skipped` | les tâches sautées par une condition |

**Avant de relancer la même commande**, prédisez la ligne de `web2.lab`.

<details><summary>Réponse</summary>

```text
web2.lab                   : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Le paquet est déjà là : `dnf` le constate et ne fait rien. Un playbook qu'on
peut rejouer sans rien changer est **idempotent**.

</details>

## 📚 Exercice 2 : démarrer et activer un service

Ajoutez cette tâche à la fin de `cours.yml`, en laissant une ligne vide
avant elle :

```yaml
    - name: Démarrer et activer vsftpd
      ansible.builtin.systemd:
        name: vsftpd
        state: started
        enabled: true
```

`state: started` démarre le service maintenant. `enabled: true` le démarre
à chaque démarrage de la machine. L'un ne garantit pas l'autre. Jouez le playbook,
puis vérifiez :

```bash
ansible-playbook cours.yml
ansible web2.lab -m ansible.builtin.command -a "systemctl is-active vsftpd"
```

```text
web2.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab | CHANGED | rc=0 >>
active
```

Faites maintenant une faute volontaire : remplacez `name: vsftpd` par
`name: vsftp` dans cette tâche, et rejouez. **Avant de lire la sortie**,
prédisez quelle tâche échoue, et ce que devient la colonne `ok`.

<details><summary>Réponse</summary>

```text
TASK [Démarrer et activer vsftpd] **********************************************
[ERROR]: Task failed: Module failed: Could not find the requested service vsftp: host
Origin: /home/.../essai/cours.yml:12:7
...
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "Could not find the requested service vsftp: host"}
PLAY RECAP *********************************************************************
web2.lab                   : ok=1    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

La ligne `Origin:` donne le fichier, la ligne et la colonne de la tâche en
faute. L'installation a abouti (`ok=1`), le démarrage a échoué (`failed=1`).

</details>

Corrigez le nom, puis remplacez `state: started` par `state: restarted`.
Jouez le playbook **deux fois** et comparez les deux `PLAY RECAP`.

<details><summary>Réponse</summary>

Les deux passages affichent `changed=1` :

```text
web2.lab                   : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`restarted` est une action : le service redémarre à chaque passage, la tâche
change donc toujours quelque chose. `started` est un état : une fois atteint,
il n'y a plus rien à faire.

</details>

Remettez `state: started` avant de continuer : le passage suivant affiche
`changed=0`.

## 📚 Exercice 3 : ouvrir un service dans firewalld

Ajoutez cette tâche à la fin de `cours.yml`, puis jouez le playbook :

```yaml
    - name: Ouvrir le service ftp
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        state: enabled
```

La tâche affiche `changed`. Testez le port 21 de web2 **depuis une autre
machine**, control-node.lab. Le module `wait_for` attend qu'un port réponde :

```bash
ansible control-node.lab -m ansible.builtin.wait_for -a "host=web2.lab port=21 timeout=5"
```

```text
control-node.lab | FAILED! => {
    "changed": false,
    "elapsed": 5,
    "msg": "Timeout when waiting for web2.lab:21"
}
```

La sortie est raccourcie : la ligne `[ERROR]` et le rappel de la tâche ont été
retirés. Comparez la configuration active de firewalld et sa configuration
enregistrée :

```bash
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --query-service=ftp"
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --permanent --query-service=ftp"
```

La première rend `no` (et la commande sort en erreur), la seconde `yes`.
Corrigez la tâche pour que le service soit ouvert **tout de suite**, sans
attendre un redémarrage, puis rejouez le playbook et le test.

<details><summary>Réponse</summary>

Ajoutez `immediate: true` :

```yaml
    - name: Ouvrir le service ftp
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        immediate: true
        state: enabled
```

La tâche affiche `changed` : la règle était enregistrée, elle est maintenant
active. Le test répond :

```text
control-node.lab | SUCCESS => {
    "changed": false,
    "elapsed": 0,
    ...
    "port": 21,
    "search_regex": null,
    "state": "started"
}
```

`permanent: true` écrit la règle pour les prochains démarrages. `immediate:
true` l'applique maintenant. Il faut les deux.

</details>

## 📚 Exercice 4 : poser un fichier avec un contenu exact

Ajoutez une tâche qui pose le fichier `/tmp/premier-playbook.txt` sur web2,
avec le mode `0644` et ce contenu exact, suivi d'un retour à la ligne :

```text
Ce fichier vient de mon premier playbook.
```

Le module est `ansible.builtin.copy`. Ses paramètres `dest`, `content` et
`mode` suffisent. Jouez le playbook, puis lisez le fichier :

```bash
ansible web2.lab -m ansible.builtin.command -a "cat /tmp/premier-playbook.txt"
```

<details><summary>Réponse</summary>

```yaml
    - name: Poser une note
      ansible.builtin.copy:
        dest: /tmp/premier-playbook.txt
        content: "Ce fichier vient de mon premier playbook.\n"
        mode: "0644"
```

Le `\n` entre guillemets doubles est le retour à la ligne. Le mode s'écrit
entre guillemets : sans eux, YAML lirait un nombre.

</details>

Ajoutez une ligne au fichier à la main :

```bash
ansible web2.lab -b -m ansible.builtin.lineinfile -a "path=/tmp/premier-playbook.txt line=ajout"
```

**Prédisez** ce que fait votre tâche au prochain passage, puis vérifiez avec
`--diff`, qui montre ce qu'une tâche modifie :

```bash
ansible-playbook cours.yml --diff
```

<details><summary>Réponse</summary>

```text
TASK [Poser une note] **********************************************************
--- before: /tmp/premier-playbook.txt
+++ after: /tmp/premier-playbook.txt
@@ -1,2 +1 @@
 Ce fichier vient de mon premier playbook.
-ajout
changed: [web2.lab]
```

`copy` impose le contenu entier du fichier : la ligne ajoutée disparaît. Au
passage suivant, la tâche rend `ok`.

</details>

## 📚 Exercice 5 : garder un résultat et l'afficher

Ajoutez deux tâches :

1. une tâche `ansible.builtin.command` qui lance `systemctl is-active vsftpd`
   et garde son résultat dans la variable `etat_vsftpd` ;
2. une tâche `ansible.builtin.debug` qui affiche `vsftpd est active`, en
   prenant le mot `active` dans `etat_vsftpd.stdout`.

<details><summary>Réponse</summary>

```yaml
    - name: Lire l'état de vsftpd
      ansible.builtin.command: systemctl is-active vsftpd
      register: etat_vsftpd

    - name: Afficher l'état
      ansible.builtin.debug:
        msg: "vsftpd est {{ etat_vsftpd.stdout }}"
```

```text
TASK [Lire l'état de vsftpd] ***************************************************
changed: [web2.lab]
TASK [Afficher l'état] *********************************************************
ok: [web2.lab] => {
    "msg": "vsftpd est active"
}
PLAY RECAP *********************************************************************
web2.lab                   : ok=6    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

</details>

Rejouez le playbook. Toutes les tâches de configuration rendent `ok`, mais le
`PLAY RECAP` affiche toujours `changed=1`. **Laquelle**, et pourquoi ?

<details><summary>Réponse</summary>

La tâche `command`. Ansible ne sait pas ce que fait une commande : il la
compte comme un changement à chaque passage, même quand elle ne fait que lire.
Ce n'est pas un défaut de votre playbook. L'option `changed_when`, vue plus
loin dans la formation, sert à le dire à Ansible.

</details>

## 📚 Exercice 6 : défaire ce que vous avez posé

Écrivez `nettoyage.yml`, un playbook qui remet web2 dans son état de départ :

- vsftpd n'est plus installé ;
- le service `ftp` est fermé dans firewalld, maintenant et après un
  redémarrage ;
- `/tmp/premier-playbook.txt` n'existe plus.

Les valeurs que prend `state` dans chaque module se lisent avec `ansible-doc`,
par exemple `ansible-doc ansible.posix.firewalld`.

Jouez-le **deux fois**. Le second passage doit afficher `changed=0`, sans
erreur. Vérifiez ensuite :

```bash
ansible web2.lab -b -m ansible.builtin.command -a "firewall-cmd --list-services"
```

La réponse attendue est `cockpit dhcpv6-client ssh` : `ftp` n'y figure plus. Si vous avez suivi la leçon du site avant ce lab, `http` y est aussi : la leçon l'ouvre sur web1 et web2, et ce nettoyage ne retire que ce que vous avez posé ici.

<details><summary>Réponse</summary>

```yaml
---
- name: Remettre web2 dans son état de départ
  hosts: web2.lab
  become: true
  gather_facts: false
  tasks:
    - name: Retirer vsftpd
      ansible.builtin.dnf:
        name: vsftpd
        state: absent

    - name: Fermer le service ftp
      ansible.posix.firewalld:
        service: ftp
        permanent: true
        immediate: true
        state: disabled

    - name: Retirer la note
      ansible.builtin.file:
        path: /tmp/premier-playbook.txt
        state: absent
```

Le premier passage affiche `changed=3`, le second `changed=0`.

Si vous avez commencé par une tâche `systemd` qui arrête vsftpd, le premier
passage réussit, mais le second échoue :

```text
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "Could not find the requested service vsftpd: host"}
```

Au second passage, le paquet n'est plus là, donc le service non plus. Retirer
le paquet suffit : sa désinstallation arrête et désactive vsftpd.

</details>

## 🚀 Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) vous demande
de servir une page sur **db1.lab**, et de la rendre joignable depuis une autre
machine. Il ne vous donne que l'état attendu : à vous de choisir les tâches.

## 💡 Pour aller plus loin

- `ansible-playbook cours.yml --check` simule un passage sans rien modifier.
- Les handlers redémarrent un service seulement quand sa configuration change.
- Les variables évitent de répéter `vsftpd` dans chaque tâche.

## 🔍 Linter avec `ansible-lint`

Avant de lancer le contrôle, faites relire votre solution par `ansible-lint` :

```bash
cd $ANSIBLE_TRAINING
ansible-lint labs/premiers-pas/premier-playbook/challenge/solution.yml
```

Sur une solution propre, la dernière ligne est :

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
```

La configuration du dépôt demande le profil `production`, le plus strict :
noms complets des modules, chaque tâche nommée, modes de fichier entre
guillemets.

## 🧹 Nettoyage

`dsoxlab clean premiers-pas-premier-playbook` retire ce que posent le cours et
le challenge : vsftpd et `ftp` sur web2, httpd et `http` sur db1, et le
dossier `essai/`.
