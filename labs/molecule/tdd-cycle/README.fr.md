# Molecule : écrire le test avant le rôle

> 💡 Pré-requis : Molecule et Podman installés, et le lab
> [Molecule : premier scénario](../introduction/) fait.

## 🧠 Rappel

🔗 [**Cycle TDD avec Molecule**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/molecule-tdd-cycle/)

Le TDD (Test-Driven Development) inverse l'ordre habituel. On écrit
d'abord le test, on le voit échouer, puis on écrit le code minimum qui le
fait passer. Avec Molecule, le test est `verify.yml` et le code est le rôle :

```text
1. verify.yml           → molecule verify échoue        (rouge)
2. tasks/main.yml       → molecule verify passe         (vert)
3. on nettoie le rôle   → molecule test reste vert      (refactor)
```

Un test qu'on n'a jamais vu échouer ne prouve rien : il passe peut-être
quoi que fasse le rôle.

## 🎯 Objectifs

À la fin de ce cours, vous saurez :

1. Écrire les assertions d'un rôle avant ses tâches, et les voir échouer.
2. Déclarer dans `meta/argument_specs.yml` les variables que le rôle accepte,
   et lire le refus d'un appel mal formé.
3. Écrire le minimum de tâches qui fait passer les tests.
4. Casser le rôle exprès pour vérifier qu'un test le détecte.
5. Nettoyer le rôle en gardant `molecule test` vert, idempotence comprise.

## 🔧 Préparation

Les exercices construisent un petit rôle `dossiers`, qui crée des
répertoires avec un mode donné. Il est distinct du rôle `users` du
challenge. Tout se passe dans un dossier `essai/`, depuis le dossier du lab :

```bash
cd labs/molecule/tdd-cycle
mkdir -p essai/roles/dossiers/tasks essai/roles/dossiers/defaults
mkdir -p essai/roles/dossiers/meta essai/molecule/default
cp molecule/default/molecule.yml essai/molecule/default/
cp molecule/default/create.yml essai/molecule/default/
cp molecule/default/destroy.yml essai/molecule/default/
cp molecule/default/requirements.yml essai/molecule/default/
cd essai
```

Le scénario copié monte une instance `instance-alma10`, un conteneur
AlmaLinux 10 avec systemd.

Créez `roles/dossiers/tasks/main.yml` vide, avec seulement :

```yaml
---
[]
```

Créez `roles/dossiers/defaults/main.yml` :

```yaml
---
dossiers_a_creer: []
dossiers_mode_defaut: "0755"
```

Créez `molecule/default/converge.yml`. Ce sont les données d'entrée : deux
répertoires, dont un sans mode.

```yaml
---
- name: Converge
  hosts: all
  become: true
  vars:
    dossiers_a_creer:
      - path: /srv/depot
        mode: "0750"
      - path: /srv/journaux
  roles:
    - role: dossiers
```

## 📚 Exercice 1 : le test d'abord (rouge)

On décrit ce que le rôle doit produire, avant d'écrire une seule tâche.
Commencez `molecule/default/verify.yml` ainsi :

```yaml
---
- name: Verify
  hosts: all
  gather_facts: false
  tasks:
    - name: Relever /srv/depot
      ansible.builtin.stat:
        path: /srv/depot
      register: depot

    - name: Assertion /srv/depot est un répertoire
      ansible.builtin.assert:
        that:
          - depot.stat.isdir is defined and depot.stat.isdir
        fail_msg: "/srv/depot n'est pas un répertoire"
```

**À vous :** ajoutez deux assertions.

- `/srv/depot` a le mode `0750`. Le champ à comparer est `depot.stat.mode`,
  une chaîne comme `'0750'`.
- `/srv/journaux` existe et a le mode `0755`, le mode par défaut. Il faut
  d'abord un second `stat`.

Chaque assertion porte un `fail_msg` qui dit ce qui manque.

Lancez le rôle, puis les tests :

```bash
molecule converge
molecule verify
```

Le converge passe : le rôle n'a aucune tâche, il ne fait rien.

```text
instance-alma10            : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Le verify échoue sur la première assertion, avec votre message :

```text
fatal: [instance-alma10]: FAILED! =>
    assertion: depot.stat.isdir is defined and depot.stat.isdir
    changed: false
    evaluated_to: false
    msg: /srv/depot n'est pas un répertoire
```

C'est le point de départ voulu. Le test décrit un résultat que le rôle ne
produit pas encore.

## 📚 Exercice 2 : déclarer les variables acceptées

Le fichier `meta/argument_specs.yml` déclare les variables du rôle, leur
type et celles qui sont obligatoires. Ansible les contrôle avant la
première tâche du rôle. On l'écrit maintenant, parce qu'il fixe la forme
des données que les tâches vont lire.

Commencez `roles/dossiers/meta/argument_specs.yml` :

```yaml
---
argument_specs:
  main:
    short_description: Créer des répertoires
    options:
      dossiers_a_creer:
        type: list
        elements: dict
        default: []
        description: Répertoires à créer
```

**À vous :**

- sous `dossiers_a_creer`, ajoutez un bloc `options:` qui déclare deux
  champs pour chaque élément : `path`, de type `path` et obligatoire
  (`required: true`), et `mode`, de type `str` ;
- déclarez aussi `dossiers_mode_defaut`, de type `str`, avec `"0755"` par
  défaut.

Vérifiez que le contrôle marche. Dans `converge.yml`, remplacez
`path: /srv/journaux` par `chemin: /srv/journaux`, puis :

```bash
molecule converge
```

Le rôle s'arrête sur la tâche de validation, avant toute création :

```text
TASK [dossiers : Validating arguments against arg spec 'main' - Créer des répertoires] ***
[ERROR]: Task failed: Action failed: Validation of arguments failed:
missing required arguments: path found in dossiers_a_creer
dossiers_a_creer.chemin. Supported parameters include: mode, path.
```

Le message nomme le champ manquant et le champ inconnu. Remettez
`path: /srv/journaux` dans `converge.yml`.

## 📚 Exercice 3 : le minimum qui fait passer (vert)

**À vous :** écrivez dans `roles/dossiers/tasks/main.yml` une seule tâche :

- le module `ansible.builtin.file` avec `state: directory` ;
- une boucle `loop:` sur `dossiers_a_creer` ;
- `path` pris dans `item.path` ;
- `mode` pris dans `item.mode`, ou dans `dossiers_mode_defaut` quand
  l'élément n'en donne pas. Le filtre `default()` fait ce choix.

Pas de nom de répertoire écrit en dur : le rôle crée ce qu'on lui demande.

```bash
molecule converge
molecule verify
```

La boucle traite les deux éléments :

```text
changed: [instance-alma10] => (item={'path': '/srv/depot', 'mode': '0750'})
changed: [instance-alma10] => (item={'path': '/srv/journaux'})
```

Le verify passe, chaque assertion répond `All assertions passed`, et le
récapitulatif finit en `failed=0`.

## 📚 Exercice 4 : casser le rôle pour éprouver le test

Un test vert ne dit pas encore qu'il sait voir une erreur. On casse le
rôle exprès. Dans `tasks/main.yml`, remplacez la ligne du mode par :

```yaml
    mode: "{{ dossiers_mode_defaut }}"
```

Le rôle ignore maintenant le mode demandé.

```bash
molecule converge
molecule verify
```

Le converge passe et modifie `/srv/depot` :

```text
changed: [instance-alma10] => (item={'path': '/srv/depot', 'mode': '0750'})
ok: [instance-alma10] => (item={'path': '/srv/journaux'})
```

Le verify le détecte :

```text
fatal: [instance-alma10]: FAILED! =>
    ...
    msg: /srv/depot n'a pas le mode 0750
```

Si votre verify restait vert ici, il manquerait une assertion sur le mode.

**À vous :** remettez la ligne de l'exercice 3, puis relancez
`molecule converge` et `molecule verify` jusqu'au vert.

## 📚 Exercice 5 : nettoyer en gardant le vert

La sortie de la boucle affiche tout le dictionnaire de chaque élément.
**À vous :** ajoutez à la tâche un `loop_control` avec
`label: "{{ item.path }}"`, puis :

```bash
molecule converge
```

La sortie ne montre plus que le chemin. Rien ne change sur l'instance :

```text
ok: [instance-alma10] => (item=/srv/depot)
ok: [instance-alma10] => (item=/srv/journaux)
```

Jouez maintenant le cycle complet, sur une instance neuve :

```bash
molecule test
```

Il détruit l'instance, la recrée, applique le rôle, le rejoue pour
l'idempotence, puis lance verify. L'étape idempotence n'est pas facultative :
un deuxième passage doit finir en `changed=0`, sinon `molecule test` échoue.
Le cycle se termine ainsi :

```text
INFO     [default > idempotence] Executed: Successful
INFO     [default > verify] Executed: Successful
INFO     [default > destroy] Executed: Successful
```

## 🧹 Nettoyage

`molecule test` a déjà détruit l'instance. Si vous vous êtes arrêté avant,
lancez `molecule destroy`. Puis retirez le dossier d'essai :

```bash
cd ..
rm -r essai
```

## 🔍 Observations à noter

- Le rouge de l'exercice 1 compte autant que le vert : il montre que le test
  regarde vraiment l'instance.
- `argument_specs.yml` refuse un appel mal formé avant la première tâche,
  avec un message qui nomme le champ en cause.
- `molecule converge` puis `molecule verify` gardent l'instance entre deux
  essais. `molecule test` repart d'une instance neuve et ajoute
  l'idempotence.
- Casser le rôle exprès est le moyen de savoir si une assertion manque.

## 🤔 Questions

1. À l'exercice 4, le converge a fini sans erreur. Qu'est-ce qui a permis de
   voir que le rôle ne faisait plus ce qu'on attendait ?
2. Vous ajoutez à `converge.yml` un troisième répertoire, `/srv/sauvegardes`
   en mode `0700`. Que modifiez-vous en premier, et que doit afficher
   `molecule verify` juste après ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md).

## 💡 Pour aller plus loin

- `molecule test --destroy=never` garde l'instance à la fin du cycle, pour
  l'inspecter avec `molecule login`.
- `ansible-doc ansible.builtin.validate_argument_spec` décrit le module que
  Ansible appelle pour contrôler `argument_specs.yml`.
