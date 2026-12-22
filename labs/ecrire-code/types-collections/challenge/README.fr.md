# La staging qui fuit dans la config de production

## La situation

Le catalogue de services tient dans une seule liste : nom, port, tier. Cinq
entrées aujourd'hui, quarante au prochain trimestre. Le fichier qui alimente
la supervision de production est maintenu à la main depuis cette liste, et la
dernière mise à jour y a glissé un port de staging. Personne ne l'a vu jusqu'à
ce que la supervision réveille quelqu'un à 3 heures du matin pour un service
qui n'était pas en production. Le catalogue est juste : c'est la recopie à la
main qui échoue. Vous générez donc la vue production depuis le catalogue
lui-même.

Vous écrivez `challenge/solution.yml` dans le dépôt, sur votre poste. Le
playbook vise **db1.lab**, et les tests le lancent depuis la racine du dépôt.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/ecrire-code/variables-facts/types-collections/

## ✅ Mission

Écrivez `challenge/solution.yml`. Il vise **db1.lab** et porte ce catalogue
dans ses variables, sans le modifier :

```yaml
services:
  - { name: gateway, port: 8443, tier: production }
  - { name: search, port: 9200, tier: staging }
  - { name: billing, port: 8081, tier: production }
  - { name: metrics, port: 9090, tier: dev }
  - { name: queue, port: 5672, tier: production }
```

Après son passage, db1.lab est dans cet état :

1. **`/tmp/services-production.txt` existe** et ne contient que les services
   du tier `production`, une ligne `<nom>:<port>` par service, dans l'ordre du
   catalogue, et rien d'autre.
2. **Les services `search` et `metrics` n'y figurent pas.** Le filtre se fait
   sur le champ `tier` de la liste, pas en retirant des lignes à la main : si
   le catalogue change, le fichier suit.
3. **Un second passage du playbook ne change rien** : le `PLAY RECAP` affiche
   `changed=0`.

Les gestes sont ceux des exercices 4 et 5 du cours : un filtre sur un champ,
puis une boucle `{% for %}` dans le `content:` d'une tâche `copy`.

## 🚀 Lancement

Depuis la racine du dépôt :

```bash
ansible-playbook labs/ecrire-code/types-collections/challenge/solution.yml
```

Lisez le fichier produit :

```bash
ansible db1.lab -m ansible.builtin.command -a "cat /tmp/services-production.txt"
```

```text
db1.lab | CHANGED | rc=0 >>
gateway:8443
billing:8081
queue:5672
```

## 🧩 Bloqué ?

```bash
dsoxlab hint ecrire-code-types-collections
```

Chaque indice coûte des points sur la note finale.

## 🧪 Validation

```bash
dsoxlab check ecrire-code-types-collections
```

Les tests vérifient que le fichier existe, qu'il ne contient ni `search` ni
`metrics`, que ses lignes sont exactement les trois attendues dans cet ordre,
et qu'un second passage de votre playbook ne change rien. Un test rejoue aussi
votre playbook avec un autre catalogue, passé en `-e` : le fichier doit suivre,
puis il est remis dans l'état de l'énoncé.

## 🧹 Repartir de zéro

```bash
dsoxlab clean ecrire-code-types-collections
```

Supprime `/tmp/services-production.txt` et le fichier de l'exercice 5 du
cours (`/tmp/tc-comptes.txt`).

## 💡 Pour aller plus loin

- **Sans `selectattr`** : la boucle Jinja2 accepte une condition. Sur la
  liste `comptes` du cours : `{% for c in comptes if c.shell == '/bin/bash' %}`.
  Pratique quand le filtre combine plusieurs champs.
- **Tri** : ajoutez `| sort(attribute='port')` après le filtre pour ranger les
  services par port. Attention, les tests de ce challenge attendent l'ordre du
  catalogue.
- **Filtre `dict2items`** : pour boucler sur un dict de dicts plutôt que sur
  une liste de dicts.
- **Lint** :

   ```bash
   ansible-lint labs/ecrire-code/types-collections/challenge/solution.yml
   ```
