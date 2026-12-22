# Trois comptes demandés, un déjà révoqué

## La situation

Les RH ont envoyé la liste : trois comptes à créer sur **db1.lab**, chacun
avec son shell. Entre la demande et aujourd'hui, l'un d'eux a été révoqué : la
personne n'a jamais rejoint l'entreprise. La liste porte toujours les trois,
avec un drapeau qui dit lesquels sont actifs, parce que cette liste est la
source de vérité et que personne n'a le droit de la tailler à la main. Votre
playbook doit lire le drapeau, pas la longueur.

Vous écrivez `challenge/solution.yml` dans le dépôt, sur votre poste. Le
playbook vise **db1.lab**, et les tests le lancent depuis la racine du dépôt.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/controle-flux/boucles-loop/

## ✅ Mission

Écrivez `challenge/solution.yml`. Il vise **db1.lab** et porte cette liste
dans ses variables, sans la modifier :

```yaml
challenge_users:
  - { name: chal_alice, shell: /bin/bash, enabled: true }
  - { name: chal_bob, shell: /bin/zsh, enabled: false }
  - { name: chal_charlie, shell: /bin/sh, enabled: true }
```

Après son passage, db1.lab est dans cet état :

1. **`chal_alice` et `chal_charlie` existent**, chacun avec le shell que sa
   ligne réclame : `/bin/bash` pour l'une, `/bin/sh` pour l'autre.
2. **`chal_bob` n'existe pas.** Son compte est présent au départ, laissé par un
   passage antérieur à la révocation. Votre playbook le retire.
3. **`/tmp/loop-result.txt` contient `chal_alice,chal_charlie`** : les comptes
   actifs, par ordre alphabétique, séparés par une virgule.
4. **Un second passage du playbook ne change rien** : le `PLAY RECAP` affiche
   `changed=0`.

Deux bonnes pratiques ne sont pas notées par les tests, mais un relecteur
les attend : le texte du fichier est tiré de la liste par des filtres, pas
ressaisi, et chaque itération s'affiche sous le nom du compte, pas sous le
dict entier.

Les gestes sont ceux des exercices 2 à 4 du cours. Le module change :
`ansible.builtin.user` au lieu de `ansible.builtin.group`. L'exercice 3 vous a
fait trouver l'option qui retire aussi le répertoire personnel.

## 🚀 Lancement

Depuis la racine du dépôt :

```bash
ansible-playbook labs/ecrire-code/boucles-loop/challenge/solution.yml
```

Vérifiez les comptes et leur shell, le dernier champ de chaque ligne :

```bash
ansible db1.lab -m ansible.builtin.command -a "getent passwd chal_alice chal_charlie"
```

```text
db1.lab | CHANGED | rc=0 >>
chal_alice:x:1003:1003::/home/chal_alice:/bin/bash
chal_charlie:x:1004:1004::/home/chal_charlie:/bin/sh
```

Les numéros d'utilisateur peuvent différer chez vous. La même commande sur
`chal_bob` doit échouer avec `rc=2` : `getent` ne trouve pas le compte.

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/loop-result.txt"
```

## 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-boucles-loop
```

Chaque indice coûte des points sur la note finale.

## 🧪 Validation

```bash
dsoxlab check ecrire-code-boucles-loop
```

Les tests vérifient l'existence de `chal_alice` et `chal_charlie`, le shell de
chacun, l'absence de `chal_bob`, le contenu de `/tmp/loop-result.txt`, et
qu'un second passage de votre playbook ne change rien.

## 🧹 Repartir de zéro

```bash
dsoxlab clean ecrire-code-boucles-loop
```

Supprime les trois comptes, le fichier récapitulatif, et ce que les exercices
du cours ont créé (`/tmp/loop-*.txt`, groupes `atelier_*`).

## 💡 Pour aller plus loin

- **`with_items`** : ancienne syntaxe, toujours valide. La documentation
  d'Ansible recommande `loop:` dans la plupart des cas. Le lab « Boucles
  legacy with_* : migrer vers loop » montre la migration.
- **`loop_control: pause: 2`** : ajoute un délai entre chaque itération,
  utile pour ne pas surcharger une API tierce.
- **`loop_control: extended: true`** : expose `ansible_loop.index`,
  `ansible_loop.first` et `ansible_loop.last` (compteur, premier, dernier).
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/boucles-loop/challenge/solution.yml
   ```
