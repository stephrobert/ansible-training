# Le dossier du support sur db1

## La situation

C'est une situation d'exercice. Un collègue vous laisse `support.yml`, un
playbook qui prépare sur **db1.lab** le dossier du support. Il dit qu'il
« marche presque ». Avant de le lancer, vous le passez à ansible-lint, et
vous posez un réglage qui empêchera la prochaine faute de partir en
production.

`dsoxlab run` a posé le playbook dans `challenge/`. Travaillez depuis ce
dossier : il porte son propre dépôt git, et ansible-lint lancé d'ailleurs
prendrait un autre réglage.

```bash
cd $ANSIBLE_TRAINING/labs/premiers-pas/ansible-lint/challenge
ansible-lint support.yml
```

## ✅ Ce qui est attendu

1. **`support.yml` corrigé** : ansible-lint ne fait plus aucune remarque, même
   avec le profil le plus exigeant et la vérification des arguments des
   modules. Le playbook garde ses cinq tâches, dans le même ordre : vous les
   corrigez, vous n'en retirez ni n'en remplacez aucune.
2. **Un `.ansible-lint` écrit par vous**, à côté de `support.yml` : le profil
   le plus exigeant, et un argument de module mal écrit doit **arrêter** la
   commande, pas seulement l'avertir, et un playbook correct doit passer.
   Aucune règle n'y est désactivée : le contrôle essaie aussi un module en
   nom court et un nom de tâche en minuscule.
3. **Aucune remarque réduite au silence** : ni règle ignorée ou désactivée, ni
   commentaire `noqa`, ni fichier d'exclusion.
4. **Sur db1.lab, une fois le playbook joué** :

   | Élément | Propriétaire | Droits voulus |
   | --- | --- | --- |
   | `/srv/support` | root, groupe root | root lit, écrit et entre ; personne d'autre n'y a accès |
   | `/srv/support/contacts.txt` | root, groupe root | root lit et modifie ; personne d'autre ne le lit |
   | `/srv/support/archives` | root, groupe root | root lit, écrit et entre ; personne d'autre n'y a accès |

   Le contenu de `contacts.txt` ne change pas.
5. **Un second passage du playbook finit à `changed=0`**, sans échec.

Jouez le playbook vous-même, depuis `challenge/`, une fois le contrôle passé :

```bash
ansible-playbook support.yml
```

## 🧪 Validation

```bash
dsoxlab check premiers-pas-ansible-lint
```

Six contrôles :

1. `support.yml` passe ansible-lint avec le réglage du contrôle (profil le
   plus exigeant, arguments vérifiés, aucun avertissement toléré), et garde
   ses cinq tâches ;
2. votre `.ansible-lint` bloque : avec lui, un petit playbook qui écrit
   `pth:` sort en `2`, un playbook aux droits mal écrits aussi, et un playbook
   propre passe. Un module en nom court et un nom de tâche en minuscule
   doivent aussi sortir en `2` ;
3. à 5. les droits réellement posés sur db1.lab ;
6. un nouveau passage de `support.yml` finit à `changed=0` et `failed=0`.

Jouez votre playbook avant le contrôle : les contrôles 3 à 5 lisent db1.lab,
puis le contrôle 6 rejoue le playbook une fois.

## 🧹 Reset

```bash
dsoxlab clean premiers-pas-ansible-lint
```

db1 repart sans `/srv/support`. `support.yml` et votre `.ansible-lint` sont
retirés : `dsoxlab run` repose le playbook de départ.
