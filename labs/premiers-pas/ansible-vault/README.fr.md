# Premiers pas avec `ansible-vault`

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

🔗 [**Premiers pas avec Ansible Vault**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/premiers-pas/premiers-pas-ansible-vault/)

Un playbook qui pose un mot de passe ou un jeton d'API doit trouver la valeur
quelque part. Si elle est écrite en clair dans le dépôt, elle part dans Git.
`ansible-vault` chiffre un fichier YAML en AES-256 avec un mot de passe vault.
Le fichier chiffré peut se commiter, à condition que le mot de passe vault
soit robuste et reste hors du dépôt. `ansible-playbook` le déchiffre au
moment où il lit les variables.

| Besoin | Commande |
| --- | --- |
| Chiffrer un fichier existant | `ansible-vault encrypt coffre.yml` |
| Lire sans modifier | `ansible-vault view coffre.yml` |
| Modifier | `ansible-vault edit coffre.yml` |
| Jouer un playbook qui le lit | `ansible-playbook play.yml --vault-password-file .vault_password` |

Chiffrer le fichier ne protège pas tout. La valeur déchiffrée finit dans le
fichier déposé sur la cible, et elle peut s'afficher dans la sortie
d'`ansible-playbook`. Ce lab vous fait voir ces deux endroits. Il en existe
un troisième, plus bref : `copy` avec `content:` écrit la valeur dans un
fichier temporaire du contrôleur (sous `~/.ansible/tmp`), qu'il supprime
après l'envoi.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Créer un fichier de mot de passe vault lisible par vous seul, et vérifier
   que Git l'ignore.
2. Chiffrer un fichier YAML, le lire et le modifier sans le laisser en clair.
3. Consommer un fichier chiffré avec `vars_files:`.
4. Repérer l'option qui affiche un secret dans la sortie, et le masquer avec
   `no_log: true`.

## 🔧 Préparation

Les exercices se font dans un dossier `essai/` du lab. Le challenge, lui, se
fait dans `challenge/`.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-vault
mkdir essai
cd essai
```

Dans ce dossier, `ansible` et `ansible-playbook` utilisent la configuration du
dépôt : l'inventaire connaît `db1.lab`. Cette configuration ajoute aussi une
ligne de date sous chaque `TASK` et un récapitulatif des durées en fin de
playbook. Les lignes de date sont retirées de toutes les sorties ci-dessous,
le récapitulatif de toutes sauf la première.

## 📚 Exercice 1 : un mot de passe lisible par vous seul

Créez le fichier de mot de passe, puis regardez ses droits :

```bash
echo "essai-du-cours" > .vault_password
ls -l .vault_password
```

`echo` laisse la valeur dans l'historique de votre shell. Pour un vrai mot
de passe, écrivez le fichier avec un éditeur.

Sortie raccourcie (la date est remplacée par `…`) :

```text
-rw-rw-r-- 1 vous vous 15 … .vault_password
```

Selon votre poste, vous pouvez aussi voir `-rw-r--r--`. Le fichier est lisible par tout le monde (`r` dans la dernière colonne). Un
autre compte de la machine pourrait lire le mot de passe et déchiffrer tous
vos fichiers. **Avant de lire la suite**, écrivez la commande qui le rend
lisible et modifiable par vous seul, et prédisez ce qu'affichera `ls -l`.

<details><summary>Réponse</summary>

```bash
chmod 600 .vault_password
ls -l .vault_password
```

Sortie raccourcie :

```text
-rw------- 1 vous vous 15 … .vault_password
```

`6` donne lecture et écriture au propriétaire, les deux `0` ne donnent rien au
groupe ni aux autres.

</details>

Ce fichier ne doit jamais partir dans Git. Vérifiez que le dépôt l'ignore :

```bash
git check-ignore -v .vault_password
```

```text
.gitignore:374:labs/premiers-pas/ansible-vault/essai/	.vault_password
```

La commande donne la règle qui l'ignore : ici, tout le dossier `essai/` est
ignoré. Si elle n'affichait rien et sortait en 1, le fichier serait
commitable.

## 📚 Exercice 2 : chiffrer, lire, modifier

Créez `coffre.yml` avec votre éditeur :

```yaml
---
smtp_password: "Mail-Essai-42"
webhook_token: "whk_essai_0099"
```

Chiffrez-le :

```bash
ansible-vault encrypt coffre.yml --vault-password-file .vault_password
```

```text
Encryption successful
```

**Prédisez** ce qu'affichent les deux premières lignes du fichier, puis
vérifiez avec `head -2 coffre.yml`.

<details><summary>Réponse</summary>

```text
$ANSIBLE_VAULT;1.1;AES256
37353235386664356432306331393237383364626262373465363666653162393861353530396334
```

Le fichier a été remplacé sur place. L'en-tête `$ANSIBLE_VAULT;1.1;AES256`
dit à Ansible que le contenu est chiffré, la suite est le contenu chiffré en
hexadécimal. Vos caractères seront différents : le chiffrement tire un sel
au hasard à chaque fois.

</details>

Lisez le contenu sans le modifier :

```bash
ansible-vault view coffre.yml --vault-password-file .vault_password
```

Le contenu en clair s'affiche dans le pager (`q` pour sortir). Relancez
`head -2 coffre.yml` : la deuxième ligne n'a pas bougé, `view` n'écrit rien.

Ajoutez maintenant une ligne `smtp_port: 2525` avec `edit` :

```bash
ansible-vault edit coffre.yml --vault-password-file .vault_password
```

L'éditeur de la variable `$EDITOR` s'ouvre sur le contenu en clair, `vi` si
elle n'est pas définie. Dans `vi` : `i` pour écrire, puis `Échap`, `:wq` et
`Entrée` pour enregistrer et quitter. Ajoutez la ligne, enregistrez,
quittez. **Prédisez** : la deuxième ligne de `head -2 coffre.yml` est-elle la
même qu'avant ?

<details><summary>Réponse</summary>

Non. `edit` déchiffre le contenu dans un fichier temporaire, sous
`~/.ansible/tmp/`, en `0600`. Il ouvre votre éditeur sur ce fichier, puis
rechiffre le résultat dans `coffre.yml` avec un nouveau sel, et supprime le
fichier temporaire. Le contenu en clair a donc existé sur votre disque pendant
l'édition, mais dans un fichier que vous seul pouviez lire.

</details>

Vérifiez avec `ansible-vault view` que `smtp_port: 2525` est bien là.

## 📚 Exercice 3 : un playbook qui lit le fichier chiffré

Créez `essai.yml` :

```yaml
---
- name: Déposer la configuration SMTP sur db1
  hosts: db1.lab
  become: true
  gather_facts: false
  vars_files:
    - coffre.yml

  tasks:
    - name: Écrire /tmp/essai-smtp.conf
      ansible.builtin.copy:
        dest: /tmp/essai-smtp.conf
        content: |
          smtp_password={{ smtp_password }}
          webhook_token={{ webhook_token }}
        owner: root
        group: root
        mode: "0600"
```

`vars_files:` charge `coffre.yml` comme n'importe quel fichier de variables.
Son chemin est relatif au dossier du playbook, pas au dossier d'où vous
lancez la commande.
Ansible reconnaît l'en-tête `$ANSIBLE_VAULT` et déchiffre le contenu en
mémoire. **Prédisez** ce qui se passe si vous lancez le playbook sans donner
le mot de passe, puis lancez-le :

```bash
ansible-playbook essai.yml
```

<details><summary>Réponse</summary>

Première ligne de la sortie, chemin raccourci :

```text
[ERROR]: Invalid vars_files file '…/essai/coffre.yml': Attempting to decrypt but no vault secrets found.
```

Le code de sortie vaut 1 et aucune tâche ne tourne. Sans mot de passe, Ansible
refuse de jouer plutôt que de continuer avec des variables manquantes.

</details>

Relancez le playbook en lui donnant le fichier de mot de passe. L'option est
dans le tableau du rappel.

<details><summary>Réponse</summary>

```bash
ansible-playbook essai.yml --vault-password-file .vault_password
```

</details>

Sortie :

```text
PLAY [Déposer la configuration SMTP sur db1] ***********************************

TASK [Écrire /tmp/essai-smtp.conf] *********************************************
changed: [db1.lab]

PLAY RECAP *********************************************************************
db1.lab                    : ok=1    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0

TASKS RECAP ********************************************************************
===============================================================================
Écrire /tmp/essai-smtp.conf --------------------------------------------- 1.32s

PLAYBOOK RECAP *****************************************************************
Playbook run took 0 days, 0 hours, 0 minutes, 1 seconds
```

Regardez ce qui est arrivé sur db1 :

```bash
ansible db1.lab -m ansible.builtin.command -a "ls -l /tmp/essai-smtp.conf"
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/essai-smtp.conf"
```

Sortie raccourcie (sans la ligne `db1.lab | CHANGED | rc=0 >>`) :

```text
-rw-------. 1 root root 57 … /tmp/essai-smtp.conf
```

```text
smtp_password=Mail-Essai-42
webhook_token=whk_essai_0099
```

Sur la cible, le secret est en clair. C'est normal : l'application qui lira ce
fichier a besoin de la valeur. Vault protège le fichier du dépôt, pas le
fichier déposé. Ce sont `owner`, `group` et `mode: "0600"` qui protègent ce
dernier.

## 📚 Exercice 4 : la sortie qui montre le secret

Supprimez le fichier sur db1, puis rejouez en `-v` :

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/essai-smtp.conf state=absent"
ansible-playbook essai.yml --vault-password-file .vault_password -v
```

**Avant de regarder**, prédisez si `Mail-Essai-42` apparaît dans la sortie.

<details><summary>Réponse</summary>

Non. `-v` affiche le résultat du module `copy` : somme de contrôle, taille,
droits, et le chemin du fichier temporaire par lequel le contenu est passé
sur db1. Pas le contenu.

Sortie raccourcie (`…` remplace une partie du résultat) :

```text
changed: [db1.lab] => {"changed": true, "checksum": "f98fc7ab22e3ee642af5ef93233f18a57b72f6e0", "dest": "/tmp/essai-smtp.conf", … "size": 57, "src": "/home/ansible/.ansible/tmp/ansible-tmp-…/.source.conf", "state": "file", "uid": 0}
```

</details>

L'option qui montre le contenu est `--diff` : elle affiche ce qu'une tâche
change dans un fichier. Lancez :

```bash
ansible-playbook essai.yml --vault-password-file .vault_password --diff
```

**Avant de lancer**, prédisez si `Mail-Essai-42` apparaît cette fois.

<details><summary>Réponse</summary>

Non. Le résultat est `ok`, sans diff : le fichier sur db1 est déjà le bon, il
n'y a rien à changer, donc rien à montrer.

</details>

Pour forcer un changement sans toucher à
db1, jouez en `--check` (rien n'est modifié) et remplacez la valeur avec `-e`,
qui passe au-dessus de `vars_files:` :

```bash
ansible-playbook essai.yml --vault-password-file .vault_password --check --diff -e smtp_password=autre-valeur
```

```text
TASK [Écrire /tmp/essai-smtp.conf] *********************************************
--- before: /tmp/essai-smtp.conf
+++ after: /tmp/essai-smtp.conf
@@ -1,2 +1,2 @@
-smtp_password=Mail-Essai-42
+smtp_password=autre-valeur
 webhook_token=whk_essai_0099

changed: [db1.lab]
```

Les deux secrets sont à l'écran : l'ancien mot de passe et le jeton. Dans un
job de CI, cette sortie est conservée dans les journaux.

Ajoutez `no_log: true` à la tâche, au même niveau que `ansible.builtin.copy:`
et non à l'intérieur : c'est un mot-clé de la tâche, pas un paramètre du
module. **Prédisez** ce qu'affiche la même commande, puis relancez-la.

<details><summary>Réponse</summary>

```text
TASK [Écrire /tmp/essai-smtp.conf] *********************************************
changed: [db1.lab]
```

Plus de diff. En `-v`, le résultat est remplacé par
`"censored": "the output has been hidden due to the fact that 'no_log: true' was specified for this result"`.
Le test du challenge fait exactement ce contrôle, avec une valeur d'essai pour
`app_db_password`.

</details>

## 📚 Exercice 5 : nettoyer

Retirez le fichier de db1 et le dossier d'essai :

```bash
ansible db1.lab -m ansible.builtin.file -a "path=/tmp/essai-smtp.conf state=absent"
cd ..
rm -r essai
ansible db1.lab -m ansible.builtin.stat -a "path=/tmp/essai-smtp.conf"
```

La dernière commande sort en 0 et affiche `"exists": false`.

## 🤔 Questions de réflexion

1. Votre `.vault_password` a fuité. Que faites-vous, et dans quel ordre ?
   Pensez aux fichiers déjà commités avec l'ancien mot de passe.
2. Un collègue propose de mettre `no_log: true` sur toutes les tâches du
   playbook. Que perdez-vous le jour où une tâche échoue ?
3. Le fichier déposé sur la cible est en clair. Qu'est-ce qui empêche un autre
   compte de db1 de le lire ?

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).

## 💡 Pour aller plus loin

- **`ANSIBLE_VAULT_PASSWORD_FILE`** : variable d'environnement qui évite de
  répéter `--vault-password-file` à chaque commande.
- Lab `vault-chiffrer-fichier-variable` : chiffrer une seule variable avec
  `!vault` au lieu d'un fichier entier.
- Lab `vault-id-multiples` : un mot de passe par environnement.
- Lab `vault-dans-roles` : des secrets chiffrés dans un rôle.
- Labs `vault-integration-hashicorp` et `vault-integration-passbolt` : lire
  les secrets dans un gestionnaire externe.
