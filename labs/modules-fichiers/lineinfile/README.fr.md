# Lab — Module `lineinfile:` (modifier une ligne dans un fichier)

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Chaque lab de ce dépôt est **autonome**. Pré-requis unique : les 4 VMs du
> lab doivent répondre au ping Ansible.
>
> ```bash
> cd $ANSIBLE_TRAINING
> ansible all -m ansible.builtin.ping   # → 4 "pong" attendus
> ```

## 🧠 Rappel

🔗 [**Module lineinfile Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/fichiers/module-lineinfile/)

`ansible.builtin.lineinfile:` modifie **une seule ligne** dans un fichier
existant : ajouter si absente, remplacer une ligne identifiée par regexp,
ou supprimer. C'est l'outil de base pour **éditer un fichier de
configuration** dont on contrôle juste quelques paramètres — `sshd_config`,
`sudoers`, `/etc/hosts`, `/etc/sysctl.conf`.

**Différence clé avec `blockinfile:`** : `lineinfile:` = 1 ligne, `blockinfile:` = bloc multi-lignes avec markers automatiques.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Ajouter** une ligne si absente, ne rien faire si présente (idempotent).
2. **Remplacer** une ligne identifiée par regexp.
3. **Supprimer** une ligne par `state: absent`.
4. **Valider** la syntaxe avant écriture (`validate: "sshd -t -f %s"`).
5. **Préserver** une partie de la ligne via `backrefs: true`.

## 🔧 Préparation

```bash
cd $ANSIBLE_TRAINING
ansible db1.lab -m ansible.builtin.ping
ansible db1.lab -b -m ansible.builtin.command -a "grep -nE 'LoginGraceTime|MaxSessions' /etc/ssh/sshd_config"
```

Les deux directives sont commentées : sshd applique leur valeur par défaut.

```text
39:#LoginGraceTime 2m
43:#MaxSessions 10
```

Tous les exercices vont dans le même fichier, `labs/modules-fichiers/lineinfile/lab.yml`.
Partez de ce squelette. Le handler redémarre sshd quand une tâche le notifie :

```yaml
---
- name: Exercices lineinfile
  hosts: db1.lab
  become: true
  tasks:
    # vos tâches ici

  handlers:
    - name: Restart sshd
      ansible.builtin.systemd_service:
        name: sshd
        state: restarted
```

## 📚 Exercice 1 — Ajouter une ligne idempotente

Ajoutez une tâche `ansible.builtin.lineinfile` qui écrit la ligne
`net.ipv4.ip_forward=1` dans `/etc/sysctl.conf`. Les paramètres utiles sont
`path:`, `line:` et `state: present`.

Lancez le playbook deux fois :

```bash
ansible-playbook labs/modules-fichiers/lineinfile/lab.yml
ansible-playbook labs/modules-fichiers/lineinfile/lab.yml
```

Au premier passage la tâche est `changed`, au second elle est `ok` : la ligne
est déjà là, le module ne l'ajoute pas une deuxième fois.

## 📚 Exercice 2 — Remplacer une ligne par regexp, avec `validate`

Passez `LoginGraceTime` à `1m`. La ligne de départ est `#LoginGraceTime 2m` :
votre regexp doit reconnaître la ligne, commentée ou non. Ajoutez une tâche
`lineinfile` avec :

- `regexp: '^#?LoginGraceTime\s'` : `#?` accepte un `#` facultatif en début
  de ligne ;
- `line: "LoginGraceTime 1m"` : la ligne qui remplace celle reconnue ;
- `validate: "sshd -t -f %s"` : sshd contrôle le fichier avant qu'il soit
  écrit ;
- `notify: Restart sshd`.

Lancez, puis vérifiez la valeur que sshd a chargée :

```bash
ansible db1.lab -b -m ansible.builtin.shell -a "sshd -T | grep -i logingracetime"
```

sshd répond `logingracetime 60`, en secondes.

**À tester 1** : remplacez `1m` par `deux-minutes` dans `line:` et relancez.
`validate` refuse le fichier, et le disque n'est pas touché :

```text
failed to validate: rc:255 error:... invalid time value.
```

Remettez `1m`.

**À tester 2** : dans une deuxième tâche, mettez `regexp: '^LoginGraceTime\s+2m'`
et `line: "LoginGraceTime 90s"`. La ligne contient maintenant `1m`, donc la
regexp ne reconnaît rien : `lineinfile` **ajoute** la ligne en fin de fichier.
Regardez le résultat :

```bash
ansible db1.lab -b -m ansible.builtin.command -a "grep -n LoginGraceTime /etc/ssh/sshd_config"
ansible db1.lab -b -m ansible.builtin.shell -a "sshd -T | grep -i logingracetime"
```

Le fichier porte deux lignes actives, et sshd charge toujours `60` : pour cette
directive, il garde la **première** valeur lue. Une regexp qui ne reconnaît pas
la ligne visée ne remplace rien, elle crée un doublon. Gardez cette tâche pour
l'exercice 4.

## 📚 Exercice 3 — Garder une partie de la ligne avec `backrefs`

Passez `MaxSessions` à `4` en gardant le début de la ligne tel quel. Une
regexp peut **capturer** un morceau de ligne entre parenthèses, et `line:` le
rend avec `\g<1>`. Il faut pour cela `backrefs: true`.

Écrivez la tâche avec :

- `regexp: '^#?(MaxSessions\s+).*$'` : le groupe 1 capture le nom de la
  directive et les espaces qui le suivent ;
- `line: '\g<1>4'`, entre apostrophes ;
- `backrefs: true`, `validate:` et `notify:` comme à l'exercice 2.

Après le passage, la ligne 43 vaut `MaxSessions 4`. Si la ligne de départ
avait été indentée, l'indentation capturée par le groupe serait restée.

**À tester** : copiez la tâche en remplaçant `MaxSessions` par `MaxStartupz`,
une directive qui n'existe pas dans le fichier. La tâche est `ok` et rien n'est
ajouté : avec `backrefs: true`, une regexp qui ne reconnaît rien ne crée
**pas** de ligne. Sans `backrefs`, `lineinfile` l'aurait ajoutée en fin de
fichier.

## 📚 Exercice 4 — Supprimer une ligne avec `state: absent`

Retirez ce que les exercices précédents ont laissé de trop :

- la ligne `LoginGraceTime 90s` de l'exercice 2 ;
- la ligne `net.ipv4.ip_forward=1` de l'exercice 1.

Changez les deux tâches concernées : gardez `path:`, remplacez `line:` par
`regexp:` (`'^LoginGraceTime 90s$'`, puis `'^net\.ipv4\.ip_forward=1$'`) et
mettez `state: absent`. Supprimez les tâches « À tester » restantes, puis
relancez deux fois. Le second passage doit afficher `changed=0`.

`state: absent` retire **toutes** les lignes que la regexp reconnaît, pas
seulement la dernière.

## 🔍 Observations à noter

- **Idempotence** : au second passage, chaque tâche `lineinfile` est `ok`.
  Une tâche qui reste `changed` a une regexp qui ne reconnaît pas la ligne
  qu'elle vient d'écrire.
- **Une seule ligne remplacée** : avec `state: present`, seule la dernière
  ligne reconnue par la regexp est remplacée. Avec `state: absent`, elles
  sont toutes retirées.
- **`validate:`** : le fichier est contrôlé avant d'être écrit. Une
  configuration refusée n'arrive jamais sur le disque, et sshd n'est pas
  redémarré dessus.
- **`sshd -T`** montre la configuration réellement chargée. Le fichier seul
  ne dit pas quelle ligne gagne.

## 🤔 Questions de réflexion

1. Quand préférer `ansible.builtin.replace` (toutes les occurrences d'un
   motif) ou `ansible.builtin.template` (fichier entier généré) à
   `lineinfile` ? Donnez un cas pour chacun.
2. Pourquoi l'exercice 2 utilise-t-il `#?` dans sa regexp ? Que se passe-t-il
   au premier passage sans lui ?
3. À l'exercice 2, que gagne-t-on à mettre `validate:` sur une tâche qui touche
   à `sshd_config`, sur une machine qu'on n'atteint qu'en SSH ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md). La validation se fait
par pytest :

```bash
pytest -v labs/modules-fichiers/lineinfile/challenge/tests/
```

## 💡 Pour aller plus loin

- **`backup: true`** garde une copie horodatée du fichier avant chaque
  modification.
- **`--check --diff`** montre ce que le playbook changerait, sans rien
  appliquer.
- Au-delà de quelques lignes à gérer dans un même fichier, un `template:`
  qui génère le fichier entier est souvent plus lisible.

## 🧹 Nettoyage

```bash
rm labs/modules-fichiers/lineinfile/lab.yml
dsoxlab clean modules-fichiers-lineinfile
```

`dsoxlab clean` remet `LoginGraceTime`, `MaxSessions` et les directives du
challenge à leur valeur commentée, retire `AllowUsers` et la ligne sysctl, puis
redémarre sshd.

## 🔍 Linter avec `ansible-lint`

Avant de lancer pytest, validez la qualité de votre `lab.yml` et de votre
`challenge/solution.yml` avec **`ansible-lint`** :

```bash
ansible-lint labs/modules-fichiers/lineinfile/lab.yml
ansible-lint labs/modules-fichiers/lineinfile/challenge/solution.yml
ansible-lint --profile production labs/modules-fichiers/lineinfile/challenge/solution.yml
```

Si `ansible-lint` retourne `Passed: 0 failure(s), 0 warning(s)`, votre code
est conforme aux bonnes pratiques RHCE 2026.
