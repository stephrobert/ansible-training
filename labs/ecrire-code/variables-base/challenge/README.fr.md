# La valeur par défaut qui est partie en production

## La situation

Le playbook de `db1.lab` porte ses valeurs dans le fichier : nom du service,
port, moteur de base, limite de connexions. Vendredi dernier, quelqu'un a
modifié ce fichier pour pointer un run vers la production, l'a lancé, et a
oublié de revenir en arrière. Le collègue suivant a récupéré le dépôt et a
poussé des réglages de production sur un hôte de test. Les valeurs ne sont pas
le problème : les figer à un seul endroit, et **modifier cet endroit pour
changer un run**, si. Vous restructurez ça depuis la racine du dépôt, sur
votre poste.

Votre mission :

1. Séparer les sources : garder l'identité du service dans les **`vars:`** du
   play, déplacer les réglages de base dans un fichier externe chargé par
   **`vars_files:`**.
2. Lancer une fois sans rien passer en ligne de commande : chaque variable doit
   prendre la valeur venant de sa propre source.
3. En surcharger deux au runtime avec **`--extra-vars`**, sans toucher au
   moindre fichier.
4. Écrire les valeurs résolues sur `db1.lab` et les relire : seules les deux
   surchargées ont bougé. Puis dire pourquoi, si les deux sources portaient la
   même variable, c'est `vars_files:` (niveau 14) qui l'emporterait sur les
   `vars:` du play (niveau 12), et non l'inverse.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/variables-base/

## 🎯 Challenge : variables et surcharge par `--extra-vars`

### ✅ Objectif

Vous créez **deux fichiers** :

1. `challenge/vars/db.yml`, le fichier de variables externe.
2. `challenge/solution.yml`, le playbook qui vise **db1.lab** et charge ce
   fichier par `vars_files:`.

Les quatre variables et leur valeur de départ :

| Variable | Valeur de départ | Où la déclarer |
| --- | --- | --- |
| `service_name` | `default-service` | `vars:` du play |
| `service_port` | `8000` | `vars:` du play |
| `db_engine` | `postgresql` | `challenge/vars/db.yml` |
| `db_max_connections` | `100` | `challenge/vars/db.yml` |

Le playbook écrit sur db1.lab le fichier `/tmp/challenge-vars.txt`, une ligne
par variable, au format `nom=valeur`, dans l'ordre du tableau.

### 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-variables-base
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🚀 Lancement

#### Premier run, sans `--extra-vars`

```bash
ansible-playbook labs/ecrire-code/variables-base/challenge/solution.yml
```

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/challenge-vars.txt"
```

Vous devez lire les quatre valeurs de départ du tableau.

#### Second run, avec `--extra-vars`

```bash
ansible-playbook labs/ecrire-code/variables-base/challenge/solution.yml \
    --extra-vars "service_name=production-api db_max_connections=500"
```

Le fichier doit contenir :

```text
service_name=production-api
service_port=8000
db_engine=postgresql
db_max_connections=500
```

Les deux valeurs passées en ligne de commande ont remplacé celles du play et du
fichier. Les deux autres n'ont pas bougé.

> 💡 **Pièges** :
>
> - **Format `--extra-vars "k1=v1 k2=v2"`** : les guillemets autour de
>   l'ensemble sont nécessaires, sinon le shell découpe la ligne. Une valeur
>   passée ainsi arrive toujours comme du texte. Pour un nombre, une liste ou
>   un dict, passez du JSON : `--extra-vars '{"service_port": 9090}'`.
> - **Le chemin de `vars_files:`** part du dossier du playbook,
>   `challenge/`. Un fichier introuvable ne provoque aucune erreur au
>   chargement : c'est la tâche qui lit la variable qui échoue, sur
>   `is undefined`.
> - **`vars_files:` (14)** est au-dessus des **`vars:` du play (12)**. Ici
>   les deux sources ne portent pas les mêmes variables, donc la question ne
>   se pose pas. Le lab `precedence-variables` met ce cas en scène.

### 🧪 Validation automatisée

```bash
dsoxlab check ecrire-code-variables-base
```

Les tests relisent `/tmp/challenge-vars.txt` sur db1.lab après un run avec
`--extra-vars "service_name=production-api db_max_connections=500"`. Ils
vérifient aussi que les réglages de base sont bien dans `challenge/vars/db.yml`,
chargé par `vars_files:`, et que le playbook est idempotent.

### 🧹 Reset

```bash
dsoxlab clean ecrire-code-variables-base
```

### 💡 Pour aller plus loin

- **Une valeur pour un groupe entier** : `group_vars/` donne une valeur à tous
  les hôtes d'un groupe. Elle est sous les `vars:` du play (niveau 12) : le
  lab `precedence-variables` le mesure.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/variables-base/challenge/solution.yml
   ```
