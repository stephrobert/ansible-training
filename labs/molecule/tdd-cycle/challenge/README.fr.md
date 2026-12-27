# Des tests écrits après le code sont toujours d'accord avec le code

## La situation

Les rôles de l'équipe sont tous testés, et les tests n'attrapent jamais rien.
L'historique Git dit pourquoi : les tâches sont écrites d'abord, les assertions
ensuite, et elles finissent par décrire ce que le code fait plutôt que ce qu'on
avait demandé. Vous démarrez un nouveau rôle `users`, et cette fois l'ordre est
inversé : on n'écrit rien tant qu'un test ne le réclame pas.

Votre mission, depuis le répertoire du projet :

1. Écrire les **assertions d'abord**, sur un rôle dont les tâches n'existent pas
   encore, et lancer le cycle pour les voir échouer. Un test qui n'a jamais
   échoué ne prouve rien.
2. Déclarer le contrat d'entrée du rôle avant son code : la forme et le type de
   la liste d'utilisateurs à créer, pour qu'un appel fautif soit rejeté d'entrée.
3. Écrire alors le **minimum** de tâches qui font passer les assertions au vert,
   en bouclant sur les utilisateurs demandés plutôt qu'en figeant le moindre nom.
4. Refactorer une fois au vert, en utilisant la suite comme filet : elle doit
   rester verte pendant la réécriture, sinon elle ne vous protégeait pas.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-tdd-cycle/

## 🎯 Challenge : un vrai cycle TDD avec Molecule

### ✅ Mission

Le rôle `users` est livré avec son contrat (`meta/argument_specs.yml`,
`defaults/main.yml`) et ses données d'entrée : `converge.yml` crée alice avec
`/bin/zsh` et le groupe `wheel`, bob avec `/bin/bash`, et carol sans shell
précisé. Deux fichiers sont vides, et vous les écrivez dans cet ordre :

1. **Les tests d'abord** : `molecule/default/verify.yml`. Au moins quatre
   tâches `ansible.builtin.assert`, chacune avec `that:` et `fail_msg:`, qui
   couvrent le shell et le groupe d'alice, bob et carol. Lancez
   `molecule converge` puis `molecule verify` : verify doit échouer, puisque
   le rôle ne fait encore rien.
2. **Le rôle ensuite** : `roles/users/tasks/main.yml`. Une boucle sur
   `users_to_create` avec `ansible.builtin.user`. Le shell vient de l'élément,
   sinon de `users_default_shell`. Les groupes s'ajoutent sans retirer ceux
   que l'utilisateur a déjà (`append: true`). Relancez `molecule converge`
   et `molecule verify` jusqu'au vert.
3. **Le nettoyage** : un `loop_control` avec un `label`, par exemple, en
   gardant `molecule test` vert, idempotence comprise.

Ne modifiez ni `converge.yml` ni `meta/argument_specs.yml` : ce sont les
données et le contrat que vos tests décrivent.

### 🧩 Bloqué ?

```bash
dsoxlab hint molecule-tdd-cycle
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

### 🧪 Validation

Depuis `labs/molecule/tdd-cycle/`, jouez d'abord le cycle complet :

```bash
molecule test
```

Puis faites valider le lab :

```bash
dsoxlab check molecule-tdd-cycle
```

La validation contrôle que `verify.yml` porte au moins quatre assertions qui
citent alice, bob, carol, `/bin/zsh` et `wheel`, que la tâche du rôle boucle
sur `users_to_create` avec le repli sur `users_default_shell` et
`append: true`, et que `converge.yml` n'a pas été affaibli. Elle lance ensuite
`molecule syntax`, puis `molecule test` dans une instance neuve.

### 🧹 Reset

```bash
dsoxlab clean molecule-tdd-cycle
```

### 💡 Pour aller plus loin

- Ajoutez un utilisateur `dave` dans `converge.yml`. Quel test écrivez-vous
  d'abord, et que doit afficher `molecule verify` avant que le rôle change ?
- Le lab tests/testinfra écrit les mêmes vérifications en Python avec
  testinfra.
