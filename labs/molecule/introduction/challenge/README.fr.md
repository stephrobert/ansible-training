# « ça marche chez moi » n'est pas un rapport de test

## La situation

Le rôle `webserver` passe sur votre poste et casse sur celui de votre collègue.
Chaque revue se termine pareil : quelqu'un affirme que le rôle est bon, personne
ne peut le prouver, et la seule façon de vérifier consiste à brûler une VM pour
regarder le résultat à l'œil. Avant d'automatiser quoi que ce soit, l'équipe a
besoin d'un harnais de test lisible et fiable, et d'un vocabulaire commun sur ce
que « testé » veut dire.

Votre mission, depuis le répertoire du projet :

1. Ouvrir le scénario livré dans `molecule/default/` et rendre compte de chacun
   de ses trois fichiers : qui crée l'instance, qui applique le rôle, qui juge
   le résultat.
2. Identifier le **driver** (sur quoi tourne l'instance), les **plateformes**
   (quelles instances sont créées) et le **verifier** (qui prononce le verdict).
3. Dérouler le cycle complet, de la création à la destruction, et situer l'étape
   d'**idempotence** : ce qu'elle rejoue, et ce qu'un échec à ce stade signifie.
4. Confirmer que le scénario est conforme au standard, et pas juste présent.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tdd-molecule-introduction/

## 🎯 Challenge : écrire votre premier scénario Molecule

### ✅ Mission

Le rôle `webserver` est livré complet dans `roles/`. Il installe nginx, pose
sa configuration et ouvre le port dans firewalld. Le scénario Molecule est
livré dans `molecule/default/`, avec deux fichiers à écrire :

- `converge.yml` et `verify.yml` ont un play dont la liste `tasks` est vide :
  c'est à vous de les compléter ;
- `molecule.yml`, `create.yml`, `destroy.yml` et `prepare.yml` sont fournis.
  C'est le banc de test, pas l'exercice. `prepare.yml` installe et démarre
  firewalld, dont le rôle a besoin et que l'image n'a pas.

Votre scénario doit :

| Fichier | Attente |
| --- | --- |
| `converge.yml` | appliquer le rôle `webserver` avec `become: true` |
| `verify.yml` | au moins deux `ansible.builtin.assert` qui prouvent l'état : le paquet nginx est installé, et `/etc/nginx/nginx.conf` existe |
| le tout | passer `molecule test` de bout en bout, idempotence comprise |

### 🧩 Bloqué ?

```bash
dsoxlab hint molecule-introduction
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

Depuis `labs/molecule/introduction/`, jouez d'abord le cycle complet :

```bash
molecule test
```

Puis faites valider le lab :

```bash
dsoxlab check molecule-introduction
```

La validation lit vos fichiers sans créer d'instance. Elle contrôle que
`converge.yml` applique `webserver` avec `become: true`, que `verify.yml` porte
au moins deux assertions dont une parle de nginx et d'un paquet, d'un service
ou d'un fichier, puis elle lance `molecule syntax`. C'est `molecule test` qui
prouve que le rôle fonctionne vraiment dans l'instance.

### 🧹 Reset

```bash
dsoxlab clean molecule-introduction
```

### 💡 Pour aller plus loin

- Le lab molecule/installation-config enrichit le scénario : `prepare.yml`,
  dépendances, séquence de test.
- Le lab molecule/tdd-cycle développe un rôle en écrivant les tests d'abord.
- Le lab molecule/scenarios-multi-distro teste un rôle sur plusieurs
  distributions.
