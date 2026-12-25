# « j'ai changé la valeur et il ne se passe rien »

## La situation

Deux heures perdues hier. Un collègue a posé la valeur dans le fichier de
vars, lancé le playbook sur **db1.lab**, et récupéré l'ancienne. Il l'a posée
à nouveau, dans un autre fichier : même résultat. Il a fini par modifier le
play lui-même, exactement ce que personne ne veut voir dans le dépôt. Ansible
résout un même nom de variable à travers **vingt-deux niveaux**, et il n'y a
là rien de mystérieux : soit vous connaissez l'ordre, soit vous y passez vos
après-midi. Vous tranchez expérimentalement, depuis **control-node.lab**.

Votre mission :

1. Déclarer les **mêmes variables** dans les `vars:` du play et dans un
   fichier chargé par `vars_files:`.
2. Lancer en surchargeant une seule d'entre elles avec **`--extra-vars`**, et
   enregistrer les valeurs résolues sur db1.
3. Expliquer chaque valeur obtenue par le niveau de sa source, plutôt que de
   l'apprendre par cœur.
4. Dire pourquoi `--extra-vars` est le bon outil d'une surcharge ponctuelle,
   et le mauvais d'un réglage permanent.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/precedence-variables/

## 🎯 Challenge : deux duels à trancher

### ✅ Objectif

Deux variables, `winner` et `duel`, sont déclarées **aux deux endroits**,
avec ces valeurs :

| Variable | Dans les `vars:` du play | Dans `challenge/vars/loader.yml` |
| --- | --- | --- |
| `winner` | `play_vars` | `vars_files` |
| `duel` | `play_vars` | `vars_files` |

Vous créez **deux fichiers** :

1. `challenge/vars/loader.yml`, qui porte les deux variables.
2. `challenge/solution.yml`, un play qui vise **db1.lab** avec `become: true`,
   déclare les deux variables dans ses `vars:`, charge `vars/loader.yml` par
   `vars_files:`, et écrit le fichier `/tmp/precedence-result.txt` avec deux
   lignes au format `nom=valeur` : `winner=…` puis `duel=…`. Le fichier a le
   mode `"0644"`.

Le playbook se lance avec `--extra-vars` sur **`winner` seulement**. Personne
ne passe `duel` en ligne de commande : ce duel-là se joue seul, entre le play
et le fichier.

### 🚀 Lancement

**Avant de lancer**, écrivez les deux valeurs que vous attendez, avec le
niveau qui les justifie.

```bash
ansible-playbook labs/ecrire-code/precedence-variables/challenge/solution.yml \
    --extra-vars "winner=extra_vars_wins"
```

Lisez le résultat :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/precedence-result.txt"
```

Comparez avec votre prédiction. Si une valeur vous surprend, retrouvez son
niveau dans la table du cours avant de lancer les tests.

> 💡 **Pièges** :
>
> - **Déclarez chaque variable aux deux endroits.** Une variable écrite dans
>   un seul fichier ne prouve rien : elle n'a pas de concurrente. Les tests
>   relisent vos deux fichiers et le refusent.
> - **L'ordre d'écriture dans le play ne compte pas.** Placer `vars_files:`
>   avant ou après `vars:` ne change pas le résultat.

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-precedence-variables
```

Les tests jouent votre `solution.yml` avec `--extra-vars
"winner=extra_vars_wins"`, puis relisent `/tmp/precedence-result.txt` sur
db1.lab, vos deux fichiers, et l'idempotence du playbook.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-precedence-variables
```

### 💡 Pour aller plus loin

- **Sans `--extra-vars`** : relancez sans l'option et prédisez la nouvelle
  valeur de `winner` avant de lire le fichier.
- **Faire gagner une valeur posée dans le play** : quel niveau, au-dessus de
  `vars_files:`, une tâche du play peut-elle utiliser ? Le cours en mesure un.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/precedence-variables/challenge/solution.yml
   ```
