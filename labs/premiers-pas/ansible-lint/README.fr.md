# ansible-lint : corriger un playbook avant de le lancer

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

🔗 [**ansible-lint dès le premier playbook : prendre le bon réflexe**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/ansible-lint/)

`ansible-lint` lit un playbook sans le jouer et signale ce qui risque de mal
tourner. Chaque remarque donne le nom d'une **règle**, le fichier, une ligne et
la tâche concernée. Le code de retour dit si le contrôle est passé : `0` sans
remarque bloquante, `2` dès qu'il en reste une.

| Ce que vous tapez | Ce que ça fait |
| --- | --- |
| `ansible-lint avis.yml` | contrôle le fichier et liste les remarques |
| `ansible-lint --fix avis.yml` | corrige dans le fichier ce qu'il sait corriger seul |
| un fichier `.ansible-lint` à côté | règle le contrôle : profil, règles activées, ce qui bloque |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Lire une remarque et trouver la ligne réellement en faute.
2. Séparer ce que `--fix` corrige de ce qu'il vous laisse.
3. Écrire les droits d'un fichier et d'un dossier dans la forme attendue.
4. Déclarer une commande qui ne fait que lire, et nommer une tâche.
5. Écrire un `.ansible-lint` qui arrête la commande sur un argument mal écrit.
6. Dire ce qu'ansible-lint ne voit pas.

## 🔧 Préparation

Les exercices portent sur **web1.lab** et **web2.lab**, le groupe
`webservers`. Le challenge porte sur db1.lab : vous n'y touchez pas pendant le
cours.

`dsoxlab run` a posé le dossier `essai/` et son playbook, `avis.yml` :

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-lint/essai
```

Ce dossier porte son propre dépôt git, vide. ansible-lint s'arrête au premier
dossier qui contient un `.git` : il ne lit donc pas le `.ansible-lint` de la
racine du catalogue, et vous partez d'un contrôle sans réglage.
`ansible-playbook`, lui, trouve toujours l'inventaire du catalogue.

La configuration du dépôt ajoute une ligne de date sous chaque `TASK` et des
récapitulatifs de durée en fin de playbook. Les sorties ci-dessous sont
raccourcies : ni lignes de date, ni récapitulatifs de durée, ni lignes vides.

## 📚 Exercice 1 : il tourne, regardez de plus près

Ouvrez `avis.yml` : il crée un dossier d'avis, y dépose l'avis du soir, puis
demande au serveur depuis quand il tourne. Jouez-le **deux fois** :

```bash
ansible-playbook avis.yml
ansible-playbook avis.yml
```

Le second passage se termine ainsi :

```text
TASK [creer le dossier des avis] ***********************************************
ok: [web1.lab]
ok: [web2.lab]
TASK [Deposer l'avis du soir] **************************************************
ok: [web1.lab]
ok: [web2.lab]
TASK [command] *****************************************************************
changed: [web1.lab]
changed: [web2.lab]
TASK [Afficher la reponse du serveur] ******************************************
ok: [web1.lab] => {
    "marche.stdout": " 20:22:07 up 4 min,  0 users,  load average: 0.20, 0.28, 0.14"
}
...
PLAY RECAP *********************************************************************
web1.lab                   : ok=4    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Aucune erreur. Regardez maintenant les droits du dossier créé :

```bash
ansible webservers -m ansible.builtin.command -a "ls -ld /srv/avis"
```

```text
web2.lab | CHANGED | rc=0 >>
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
web1.lab | CHANGED | rc=0 >>
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
```

Le playbook demandait `mode: 755`. **Avant d'ouvrir la réponse**, lisez ces
droits : qui peut écrire dans ce dossier ? Est-ce ce que vous attendiez de
`755` ?

<details><summary>Réponse</summary>

Après le `d` du dossier, les lettres vont trois par trois : `-wx` pour root,
`rw-` pour le groupe, `-wt` pour les autres comptes. Le `w` de ce dernier
groupe veut dire que **tous les autres comptes peuvent écrire** dans le
dossier. Le `t` est un droit spécial que personne n'a demandé. On est loin de
`drwxr-xr-x`, ce que `chmod 755` aurait donné.

Écrit sans zéro devant ni guillemets, `755` est lu comme un nombre ordinaire,
en base dix. Converti dans la base huit des droits, il vaut `1363`. Le
playbook tourne, et il pose des droits faux.

Le second passage annonce aussi `changed=1` alors que rien n'a bougé : la
tâche `command` se déclare toujours modifiée.

</details>

## 📚 Exercice 2 : lire une remarque

```bash
ansible-lint avis.yml
```

```text
WARNING  Listing 8 violation(s) that are fatal
Read documentation for instructions on how to ignore specific rule violations.
# Rule Violation Summary
  1 name profile:basic tags:idiom
  1 name profile:basic tags:idiom
  1 risky-file-permissions profile:basic tags:unpredictability
  1 risky-octal profile:basic tags:formatting
  1 no-changed-when profile:basic tags:command-shell,idempotency
  3 fqcn profile:basic tags:formatting
Failed: 8 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
name[casing]: All names should start with an uppercase letter.
avis.yml:6:13 Task/Handler: creer le dossier des avis
risky-octal: `mode: 755` should have a string value with leading zero `mode: "01363"` or use symbolic mode.
avis.yml:6 Task/Handler: creer le dossier des avis
fqcn[action-core]: Use FQCN for builtin module actions (file).
avis.yml:7:7 Use `ansible.builtin.file` or `ansible.legacy.file` instead.
risky-file-permissions: File permissions unset or incorrect.
avis.yml:14 Task/Handler: Deposer l'avis du soir
fqcn[action-core]: Use FQCN for builtin module actions (copy).
avis.yml:15:7 Use `ansible.builtin.copy` or `ansible.legacy.copy` instead.
fqcn[action-core]: Use FQCN for builtin module actions (command).
avis.yml:21:7 Use `ansible.builtin.command` or `ansible.legacy.command` instead.
name[missing]: All tasks should be named.
avis.yml:21 Task/Handler: command uptime
no-changed-when: Commands should not change things if nothing needs doing.
avis.yml:21 Task/Handler: command uptime
```

Le code de retour vaut `2` (`echo $?` pour le lire). Prenez la remarque sur
les droits du dossier et répondez :

1. Quelle règle la porte ?
2. Quelle tâche vise-t-elle ?
3. À quelle ligne du fichier est vraiment la faute ?

<details><summary>Réponse</summary>

1. `risky-octal`, la première ligne de la remarque.
2. `creer le dossier des avis`, après `Task/Handler:`.
3. La remarque indique `avis.yml:6`, la ligne où **commence** la tâche, son
   `- name:`. La faute est six lignes plus bas, ligne 12 : `mode: 755`.

Les remarques `fqcn` portent un numéro de colonne (`7:7`) et visent le mot
fautif lui-même. `risky-octal`, `risky-file-permissions`, `name[missing]` et
`no-changed-when` désignent la tâche entière : la faute est quelque part
dedans.

</details>

## 📚 Exercice 3 : prédire `--fix`

L'option `--fix` corrige dans le fichier ce qu'ansible-lint sait corriger
seul. **Avant de la lancer**, rangez les huit remarques en deux colonnes :
celles qu'elle corrigera, celles qu'elle vous laissera.

Lancez ensuite ansible-lint avec cette option sur `avis.yml`, puis comparez
avec votre rangement.

<details><summary>Réponse</summary>

```text
ERROR    Rule specific fix not applied for: name[missing]/task avis.yml:21[/]
WARNING  Listing 4 violation(s) that are fatal
...
Modified 1 file.
...
Failed: 4 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'min'.
risky-octal: `mode: 755` should have a string value with leading zero `mode: "01363"` or use symbolic mode.
avis.yml:6 Task/Handler: creer le dossier des avis
risky-file-permissions: File permissions unset or incorrect.
avis.yml:14 Task/Handler: Deposer l'avis du soir
name[missing]: All tasks should be named.
avis.yml:21 Task/Handler: command uptime
no-changed-when: Commands should not change things if nothing needs doing.
avis.yml:21 Task/Handler: command uptime
```

| Corrigé par `--fix` | Laissé à vous |
| --- | --- |
| `name[casing]` : `creer` devient `Creer` | `risky-octal` |
| les trois `fqcn` : `file`, `copy` et `command` prennent leur nom complet `ansible.builtin.` | `risky-file-permissions` |
| | `name[missing]` |
| | `no-changed-when` |

La ligne `ERROR` le dit pour `name[missing]` : ansible-lint ne sait pas
inventer le nom d'une tâche.

Ce que `--fix` corrige ne changeait rien sur les serveurs : une majuscule, un
nom de module plus long. Ce qu'il laisse demande une décision que vous seul
pouvez prendre : quels droits, est-ce que cette commande modifie la machine,
comment s'appelle cette tâche. Deux d'entre elles portent sur des droits
posés sur les serveurs.

</details>

## 📚 Exercice 4 : corriger des droits

La remarque `risky-octal` propose une valeur : `mode: "01363"`. Remplacez
`mode: 755` par cette valeur, puis contrôlez, jouez le playbook et relisez les
droits avec la commande `ls -ld` de l'exercice 1. Que constatez-vous ?

<details><summary>Réponse</summary>

La remarque `risky-octal` disparaît. Le playbook répond `ok` sur la tâche du
dossier, sans changement, et les droits restent :

```text
d-wxrw--wt. 2 root root 25 Dec 30 20:22 /srv/avis
```

`"01363"` est la valeur que `755` posait déjà. ansible-lint a écrit le même
nombre dans la forme qu'il attend : la remarque se tait, la faute reste.

</details>

Écrivez maintenant la bonne valeur. L'effet voulu : root lit, écrit et entre
dans le dossier ; tous les autres comptes y entrent et lisent son contenu,
sans rien y écrire.

Pour passer des mots aux chiffres : lire vaut 4, écrire 2, entrer ou exécuter
1. On additionne pour root, puis pour le groupe, puis pour les autres. La
leçon [lire les permissions Linux](https://www.stephane-robert.info/docs/admin-serveurs/linux/fondamentaux/utilisateurs-droits-processus/permissions-linux/)
détaille ce calcul.

<details><summary>Réponse</summary>

```yaml
        mode: "0755"
```

Le zéro devant dit « base huit », les guillemets empêchent YAML d'en faire un
nombre. Au passage suivant, la tâche du dossier annonce `changed`, puis :

```text
web1.lab | CHANGED | rc=0 >>
drwxr-xr-x. 2 root root 25 Dec 30 20:22 /srv/avis
```

</details>

## 📚 Exercice 5 : donner des droits à un fichier qui n'en a pas

La remarque `risky-file-permissions` vise la copie de l'avis du soir : elle ne
dit pas quels droits poser. Ajoutez la ligne qui manque. L'effet voulu : root
lit et écrit le fichier, tous les autres le lisent. L'argument porte le même
nom qu'à l'exercice 4. Jouez le playbook, puis lisez les droits du fichier :

```bash
ansible webservers -m ansible.builtin.command -a "ls -l /srv/avis"
```

<details><summary>Réponse</summary>

```yaml
    - name: Deposer l'avis du soir
      ansible.builtin.copy:
        content: "Maintenance ce soir\n"
        dest: /srv/avis/ce-soir.txt
        owner: root
        group: root
        mode: "0644"
```

Le contrôle n'affiche plus que deux remarques, toutes deux sur la commande
`uptime`. Le playbook répond `ok` sur la copie : le fichier avait déjà ces
droits.

```text
-rw-r--r--. 1 root root 20 Dec 30 20:22 ce-soir.txt
```

Sans `mode:`, les droits dépendent du réglage par défaut de la machine
cible. La ligne ajoutée ne change rien ici, mais elle garantit le même
résultat sur toutes les machines.

</details>

## 📚 Exercice 6 : la commande qui ne fait que lire

`uptime` lit l'état du serveur et ne modifie rien. Pourtant la tâche annonce
`changed` à chaque passage. Ajoutez à cette tâche le mot-clé qui la déclare
sans effet, celui que la leçon emploie, puis relancez le playbook jusqu'à
obtenir `changed=0`.

<details><summary>Réponse</summary>

```yaml
    - ansible.builtin.command: uptime
      register: marche
      changed_when: false
```

```text
web1.lab                   : ok=4    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

La remarque `no-changed-when` disparaît.

</details>

Pourquoi ce même mot-clé serait-il faux sur une commande qui écrit, par
exemple une commande qui crée un compte ?

<details><summary>Réponse</summary>

Ansible annoncerait `ok` alors que la machine a changé. Le `PLAY RECAP`
mentirait, et rien de ce qui dépend d'un changement ne se déclencherait : un
handler qui redémarre un service, par exemple. `changed_when: false` se
réserve aux commandes qui ne font que lire.

</details>

## 📚 Exercice 7 : nommer une tâche

Il reste une remarque, que `--fix` n'a pas su corriger. Corrigez-la.

<details><summary>Réponse</summary>

```yaml
    - name: Demander depuis quand le serveur tourne
      ansible.builtin.command: uptime
      register: marche
      changed_when: false
```

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'.
```

Le nom apparaît aussi dans la sortie du playbook, à la place de
`TASK [ansible.builtin.command]`.

</details>

## 📚 Exercice 8 : rendre l'arrêt automatique

Ajoutez cette tâche à la fin de `avis.yml`, en laissant une ligne vide avant
elle. Elle contient une faute de frappe : `pth:` au lieu de `path:`. Laissez-la.

```yaml
    - name: Indiquer le contact d'astreinte
      ansible.builtin.lineinfile:
        pth: /srv/avis/contact.txt
        line: "Astreinte : poste 30"
        create: true
        mode: "0644"
```

Enchaînez le contrôle et le lancement : le `&&` ne lance le playbook que si
ansible-lint sort en `0`.

```bash
ansible-lint avis.yml && ansible-playbook avis.yml
```

```text
WARNING  Listing 1 violation(s) that are fatal
...
Passed: 0 failure(s), 1 warning(s) in 1 files processed of 1 encountered. Last profile that met the validation criteria was 'production'. Rating: 5/5 star
args[module]: missing required arguments: path (warning)
avis.yml:31 Task/Handler: Indiquer le contact d'astreinte
PLAY [Annoncer une maintenance] ************************************************
...
TASK [Indiquer le contact d'astreinte] *****************************************
[ERROR]: Task failed: Module failed: missing required arguments: path
...
fatal: [web2.lab]: FAILED! => {"changed": false, "msg": "missing required arguments: path"}
fatal: [web1.lab]: FAILED! => {"changed": false, "msg": "missing required arguments: path"}
PLAY RECAP *********************************************************************
web1.lab                   : ok=4    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=4    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

ansible-lint a vu la faute, mais en **avertissement** (`warning`) : il sort en
`0`, et le playbook part puis échoue sur les deux serveurs. Ne vous fiez pas
aux mots `fatal`, `Passed` ou `Failed` de la sortie : `(warning)` et le code de
retour disent si la commande s'arrête.

Créez un fichier `.ansible-lint` dans `essai/`, à côté du playbook. Il commence
par la ligne `---`. Ajoutez-y **un réglage à la fois**, et après chacun
relancez la commande enchaînée. Les valeurs se trouvent dans la leçon.

1. Le profil le plus exigeant d'ansible-lint (clé `profile`).
2. L'activation de la règle `args`, celle qui vérifie les arguments des
   modules (clé `enable_list`, une liste).
3. Plus aucune règle en simple avertissement (clé `warn_list`, une liste
   vide).

> ⚠️ Une clé sans valeur fait refuser le fichier. Avec `enable_list:` sans rien
> dessous, ansible-lint sort en `3` : `$.enable_list None is not of type 'array'`.

À chaque étape, notez ce que rend ansible-lint et si le playbook part. Pour
lire le code d'ansible-lint, lancez `ansible-lint avis.yml` seul, puis
`echo $?`. Après la commande enchaînée, `echo $?` rend le code de la dernière
commande lancée : `2` quand le playbook part et échoue.

<details><summary>Réponse</summary>

| Réglage | Ce que rend ansible-lint | Code d'ansible-lint seul | Le playbook part ? |
| --- | --- | --- | --- |
| aucun fichier | `args[module]: missing required arguments: path (warning)` | `0` | oui, et il échoue |
| `profile: production` seul | rien : la remarque disparaît | `0` | oui, et il échoue |
| avec `enable_list` et `args` | le même avertissement | `0` | oui, et il échoue |
| avec `warn_list: []` en plus | `args[module]: missing required arguments: path` | `2` | **non** |

Avec `warn_list: []`, la sortie se termine par :

```text
Failed: 1 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed. Rating: 5/5 star
args[module]: missing required arguments: path
avis.yml:31 Task/Handler: Indiquer le contact d'astreinte
```

Aucune ligne `PLAY` : le playbook n'est pas parti. La règle `args` est
classée expérimentale : par défaut elle reste en avertissement, et le profil
`production` seul ne l'active pas.

</details>

Corrigez `pth:` en `path:`, puis relancez la commande enchaînée et jouez le
playbook une seconde fois.

<details><summary>Réponse</summary>

Le contrôle passe, le playbook crée le fichier sur les deux serveurs
(`changed=1`), puis le second passage répond `changed=0`. Au premier passage
de `lineinfile`, Ansible peut afficher un `[WARNING]` sur la création de son
dossier temporaire `/root/.ansible/tmp` : il n'a pas d'effet ici.

La tâche écrit dans un fichier à part, `contact.txt`. Dans `ce-soir.txt`, la
copie et l'ajout de ligne se déferaient l'un l'autre à chaque passage, et
`changed=0` ne viendrait jamais.

</details>

## 📚 Exercice 9 : ce qui passe encore

Ajoutez cette dernière tâche à la fin de `avis.yml`. `mesage:` est mal écrit :
le bon argument est `msg:`.

```yaml
    - name: Rappeler l'heure de fin
      ansible.builtin.debug:
        mesage: "Fin prevue a 23 h"
```

**Avant de lancer quoi que ce soit**, prédisez : avec votre `.ansible-lint`,
le contrôle bloque-t-il ? Lancez ensuite la commande enchaînée, puis
corrigez.

<details><summary>Réponse</summary>

Le contrôle passe, et le playbook part :

```text
Passed: 0 failure(s), 0 warning(s) in 1 files processed of 1 encountered. Profile 'production' was required, and it passed.
...
TASK [Rappeler l'heure de fin] *************************************************
[ERROR]: Task failed: Unsupported parameters for (ansible_collections.ansible.builtin.plugins.action.debug) module: mesage. Supported parameters include: msg, var, verbosity.
...
web1.lab                   : ok=5    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
web2.lab                   : ok=5    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

La règle `args` ne voit pas tous les modules. Elle a signalé `lineinfile`,
elle ne dit rien pour `debug`, ni pour `copy` avec `destination:` au lieu de
`dest:`. Un contrôle réussi ne remplace pas un essai.

Avec `msg:`, le playbook affiche le message et finit à `changed=0`.

</details>

## 🚀 Challenge final

Le challenge vous attend dans [`challenge/README.fr.md`](challenge/README.fr.md).

## 🧹 Nettoyage

Retirez le dossier des avis des deux serveurs :

```bash
ansible webservers -b -m ansible.builtin.file -a "path=/srv/avis state=absent"
```

Le cours ne laisse rien sur db1.lab : à ce stade, `dsoxlab check
premiers-pas-ansible-lint` rend `0 / 100`. `dsoxlab clean
premiers-pas-ansible-lint` retire aussi `essai/` et le travail du challenge.
