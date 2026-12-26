# « chez moi ça marche »

## La situation

Un collègue vous passe un playbook qui tourne très bien sur son portable et
meurt sur le vôtre avec un laconique « couldn't resolve module/action ». Deux
heures plus tard, le coupable apparaît : une collection manquante. Personne
n'avait jamais écrit ce qu'un poste doit réellement embarquer pour mériter le
nom de control node, alors chacun le redécouvre à ses dépens. Vous allez coder
cette vérification une fois pour toutes.

Tout se passe sur **votre propre control node**, aucun managed node impliqué.

Votre mission :

1. Refuser toute version antérieure à **ansible-core 2.18**.
2. Vérifier la présence des **8 binaires standard** dans le `PATH` : un control
   node sans `ansible-vault` ne sait pas gérer le moindre secret.
3. Vérifier qu'une vraie bibliothèque de modules est accessible (**au moins
   100 modules** via `ansible-doc`) et que les **3 collections** utilisées par
   ce dépôt sont installées.
4. Le rendre exploitable en CI : **exit 0** si le poste est conforme, **exit 1**
   avec un message qui nomme ce qui manque.

Le cours du lab fait pratiquer chaque commande dont le script a besoin.
Le guide compagnon explique les méthodes d'installation :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/decouvrir/installation-ansible/

## 🎯 Challenge — Script de vérification d'installation

### ✅ Objectif

Écrire un script Bash `solution.sh` dans **ce répertoire**
(`labs/decouvrir/installation-ansible/challenge/solution.sh`), exécutable, qui :

| Étape | Ce que le script vérifie | Commande du cours |
| --- | --- | --- |
| 1 | `ansible-core` est en version **2.18 ou plus** | `ansible --version` |
| 2 | les **8 commandes** sont dans le `PATH` : `ansible`, `ansible-playbook`, `ansible-doc`, `ansible-galaxy`, `ansible-vault`, `ansible-inventory`, `ansible-config`, `ansible-console` | `command -v` |
| 3 | au moins **100 modules** sont disponibles | `ansible-doc -l` |
| 4 | les **3 collections** `ansible.posix`, `community.general` et `community.libvirt` sont installées | `ansible-galaxy collection list` |

Le script s'arrête au premier échec, avec **exit 1** et un message qui nomme ce
qui manque. Si tout est conforme, il sort en **exit 0**. Il commence par
`set -euo pipefail`, pour qu'une commande en échec ne passe pas inaperçue.

Deux pièges vus dans le cours :

- `command -v` ne dit rien pour une commande absente : c'est son code retour
  qui compte.
- `ansible-galaxy collection list <nom>` sort en code 0 même quand la
  collection n'est pas installée : c'est sa sortie qu'il faut lire.

### 🧪 Validation

`tests/test_functional.py` lance votre `solution.sh` sur votre poste et
attend **exit 0**. Il le relance ensuite trois fois en simulant un défaut :
un `ansible --version` qui annonce 2.15, un `ansible-doc -l` qui ne liste
que 50 modules, puis un `ansible-galaxy collection list` qui ne montre
aucune collection tout en sortant en 0. À chaque fois, il attend **exit 1**
et un message qui nomme ce qui manque. La liste des 8 commandes, elle, se
vérifie en lisant le script :

```bash
dsoxlab check decouvrir-installation-ansible
```

### 🚀 Pour aller plus loin

- Ajoutez un check de la **version Python** (≥ 3.12 attendu).
- Affichez la **méthode d'installation détectée** (pipx vs dnf vs mise) en
  parsant `ansible --version`.

### 🧹 Reset

Pour rejouer le challenge dans un état neutre :

```bash
dsoxlab clean decouvrir-installation-ansible
```

Votre script reste en place : supprimez `challenge/solution.sh` vous-même si
vous voulez repartir de zéro.
