# Molecule + testinfra : des assertions Python sur un rôle

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Ce lab tourne sur votre poste, sans les VM du dépôt. Il demande Podman,
> Molecule et la collection `containers.podman`, installés comme dans le lab
> [molecule/introduction](../../molecule/introduction/). Vérifiez :
>
> ```bash
> cd $ANSIBLE_TRAINING
> molecule --version
> podman --version
> ```
>
> Molecule et Podman doivent répondre. Sinon, lancez `mise install` à la
> racine du dépôt et reprenez le [README racine](../../../README.fr.md#installation).

## 🧠 Rappel

🔗 [**Tests Molecule avec testinfra**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/tests-testinfra/)

Après `molecule converge`, Molecule lance un **vérificateur** pour contrôler
l'instance. Par défaut, c'est le playbook `verify.yml`, écrit en YAML. Le
vérificateur **testinfra** le remplace par des tests Python, rangés dans
`molecule/default/tests/`.

Un test testinfra est une fonction dont le nom commence par `test_`. Elle
reçoit un argument `host`, qui représente la machine testée, et contrôle son
état avec `assert` :

```python
def test_sshd_installe(host):
    assert host.package("openssh-server").is_installed
```

Vous n'écrivez rien pour créer `host` : le paquet `pytest-testinfra` le
fournit. pytest appelle ce genre d'argument une **fixture**. Molecule lance
pytest en lui désignant l'instance du scénario, et chaque contrôle part dans
le conteneur.

Un scénario n'a qu'un vérificateur : avec testinfra, `verify.yml` n'est plus
joué.

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. **Installer** pytest et testinfra pour que Molecule les trouve.
2. **Déclarer** testinfra comme vérificateur d'un scénario.
3. **Écrire** des tests avec `host.package`, `host.service`, `host.socket`
   et `host.run`, puis lire un échec.
4. **Rejouer** un même test sur plusieurs valeurs avec
   `@pytest.mark.parametrize`.
5. **Reconnaître** un test lancé sur votre poste au lieu de l'instance.

## 🔧 Préparation

Molecule lance la commande `pytest` qu'il trouve dans votre `PATH`. Il faut
donc une commande `pytest` qui contient le plugin testinfra. Regardez d'abord
si vous en avez une :

```bash
pytest --version
```

Si la commande est introuvable, installez pytest avec testinfra dans son
environnement :

```bash
uv tool install pytest==9.2.0 --with pytest-testinfra==11.0.0
```

Avec pipx, les deux commandes équivalentes sont
`pipx install pytest==9.2.0` puis `pipx inject pytest pytest-testinfra==11.0.0`.

Si vous aviez déjà un `pytest`, vérifiez qu'il voit testinfra. Lancez
`uv tool list --show-with` ou `pipx list --include-injected` : `pytest-testinfra` doit
apparaître avec `pytest`.

Tous les fichiers des exercices vont dans `labs/tests/testinfra/essai/`. Ce
dossier est ignoré par Git, et la section Nettoyage le retire.

## 📚 Exercice 1 : un banc d'essai avec testinfra

Le cours teste un petit rôle `cache`, qui installe Redis. Le challenge, lui,
porte sur le rôle `webserver` du lab.

Placez-vous dans le dossier du lab, créez l'arborescence et copiez le banc
de test du lab, c'est-à-dire les playbooks qui créent et détruisent
l'instance :

```bash
cd $ANSIBLE_TRAINING/labs/tests/testinfra
mkdir -p essai/roles/cache/tasks essai/molecule/default/tests
cp molecule/default/create.yml molecule/default/destroy.yml essai/molecule/default/
cp molecule/default/molecule.yml molecule/default/requirements.yml essai/molecule/default/
```

**À vous** : écrivez `essai/roles/cache/tasks/main.yml` avec deux tâches.

1. `ansible.builtin.dnf` installe le paquet `redis` ;
2. `ansible.builtin.systemd_service` démarre le service `redis` et l'active
   au démarrage.

Puis `essai/molecule/default/converge.yml` : un play sur `hosts: all`, avec
`become: true`, qui applique le rôle `cache`.

Ouvrez enfin `essai/molecule/default/molecule.yml`. À la fin, le bloc
`verifier:` porte un `???`. Remplacez-le par testinfra, avec l'option qui
affiche chaque test sur sa ligne :

```yaml
verifier:
  name: testinfra
  options:
    v: true
```

Créez l'instance et appliquez le rôle :

```bash
cd essai
molecule converge
```

<details><summary>Ce que vous devez lire</summary>

```text
TASK [cache : Installer redis] *************************************************
changed: [instance]

TASK [cache : Démarrer redis et l'activer au boot] *****************************
changed: [instance]

PLAY RECAP *********************************************************************
instance                   : ok=3    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Les noms des tâches sont les vôtres. Le premier lancement télécharge
l'image : comptez une minute de plus.

</details>

## 📚 Exercice 2 : un premier test, et un échec à lire

Créez `essai/molecule/default/tests/test_cache.py` avec ce premier test :

```python
"""Tests testinfra du rôle cache."""


def test_redis_installe(host):
    assert host.package("redis").is_installed
```

**À vous** : ajoutez une fonction `test_redis_demarre_et_active(host)`.
Elle récupère le service avec `host.service("redis")` et vérifie deux
attributs : `is_running` et `is_enabled`.

Lancez les tests, toujours depuis `essai/` :

```bash
molecule verify
```

<details><summary>Ce que vous devez lire</summary>

```text
plugins: testinfra-11.0.0
collecting ... collected 2 items

tests/test_cache.py::test_redis_installe[ansible://instance] PASSED      [ 50%]
tests/test_cache.py::test_redis_demarre_et_active[ansible://instance] PASSED [100%]

============================== 2 passed in 14.12s ==============================
```

`[ansible://instance]` dit où le test s'est exécuté : sur l'instance
`instance`, jointe par Ansible.

</details>

Faites maintenant échouer un test pour apprendre à lire le rapport. Dans
`test_redis_installe`, remplacez `"redis"` par `"redis-server"`, le nom du
paquet sur Debian. Relancez `molecule verify`.

<details><summary>Ce que vous devez lire</summary>

```text
tests/test_cache.py::test_redis_installe[ansible://instance] FAILED      [ 50%]
[...]
E       AssertionError: assert False
E        +  where False = <package redis-server>.is_installed
[...]
FAILED tests/test_cache.py::test_redis_installe[ansible://instance] - Asserti...
========================= 1 failed, 1 passed in 15.20s =========================
CRITICAL Verifier tests failed
```

La ligne `FAILED` nomme le test. Les lignes `E` donnent la cause : le paquet
`redis-server` n'est pas installé. La commande rend le code retour 1.

</details>

Remettez `"redis"` avant de continuer.

## 📚 Exercice 3 : un port en écoute, et ce qu'il faut dans l'instance

Redis écoute sur le port 6379 de l'adresse `127.0.0.1`.

**À vous** : ajoutez un test `test_redis_ecoute_sur_6379(host)` qui
vérifie `host.socket("tcp://127.0.0.1:6379").is_listening`. Lancez
`molecule verify`.

Le test échoue, mais pas parce que Redis n'écoute pas :

```text
E           RuntimeError: could not use the Socket module, either "ss" or "netstat" utility is required in $PATH
```

`host.socket` lance la commande `ss` **dans l'instance** pour lister les
ports. L'image du lab n'a ni `ss` ni `netstat`. C'est un manque de
l'environnement de test, pas du rôle : il se corrige dans `prepare.yml`, le
playbook que Molecule joue avant le rôle.

**À vous** : écrivez `essai/molecule/default/prepare.yml`. Un play sur
`hosts: all`, sans collecte des facts (`gather_facts: false`), avec une
tâche `ansible.builtin.dnf` qui installe le paquet `iproute`, celui qui
fournit `ss`. Puis :

```bash
molecule converge
molecule verify
```

Le `converge` joue votre `prepare.yml` avant le rôle : l'instance n'avait
encore jamais été préparée. Les trois tests passent.

## 📚 Exercice 4 : lancer une commande, et un test pour plusieurs valeurs

`host.run` lance une commande dans l'instance et rend son code retour
(`rc`) et sa sortie (`stdout`). La commande `redis-cli ping` répond `PONG`
quand Redis fonctionne.

**À vous** : ajoutez `test_redis_repond(host)`. Il lance
`redis-cli ping` et vérifie que `rc` vaut 0 et que la sortie, sans le saut
de ligne final, vaut `PONG`.

<details><summary>Réponse</summary>

```python
def test_redis_repond(host):
    reponse = host.run("redis-cli ping")
    assert reponse.rc == 0
    assert reponse.stdout.strip() == "PONG"
```

</details>

Vérifier trois paquets ne demande pas trois fonctions. Le décorateur
`@pytest.mark.parametrize` rejoue un test avec chaque valeur d'une liste.
Créez `essai/molecule/default/tests/test_paquets.py` :

```python
"""Un test, plusieurs paquets."""
import pytest


@pytest.mark.parametrize("paquet", ["redis", "iproute", "nmap"])
def test_paquet_installe(host, paquet):
    assert host.package(paquet).is_installed
```

**Avant de lancer**, dites quel cas va échouer. Puis lancez
`molecule verify`.

<details><summary>Ce que vous devez lire</summary>

```text
tests/test_paquets.py::test_paquet_installe[ansible://instance-redis] PASSED [ 71%]
tests/test_paquets.py::test_paquet_installe[ansible://instance-iproute] PASSED [ 85%]
tests/test_paquets.py::test_paquet_installe[ansible://instance-nmap] FAILED [100%]
[...]
========================= 1 failed, 6 passed in 25.39s =========================
```

Chaque valeur devient un test à part, avec son nom entre crochets. L'échec
désigne directement `nmap`, que personne n'a installé.

</details>

Retirez `"nmap"` de la liste et relancez : les six tests passent.

## 📚 Exercice 5 : un test lancé au mauvais endroit

Lancez pytest vous-même, sans passer par Molecule, toujours depuis
`essai/` :

```bash
pytest -v molecule/default/tests/test_cache.py
```

Lisez les crochets : `[local]` remplace `[ansible://instance]`. Sans
machine désignée, testinfra teste **votre poste**. Ici les tests échouent,
parce que Redis n'y est pas installé. Sur un poste où Redis tournerait, ils
passeraient sans avoir touché l'instance.

Retenez le réflexe : avant de croire un résultat vert, lisez entre les
crochets la machine qui a été testée.

## 🧹 Nettoyage

Détruisez l'instance, puis retirez le dossier d'essai :

```bash
molecule destroy
cd $ANSIBLE_TRAINING/labs/tests/testinfra
rm -r essai
```

`podman ps -a` ne doit plus lister de conteneur `instance`.

## 🔍 Observations à noter

- Molecule appelle la commande `pytest` du `PATH`. Elle doit contenir le
  plugin testinfra, sinon `molecule verify` échoue sur
  `No such file or directory: 'pytest'` ou sur `fixture 'host' not found`.
- `verifier: name: testinfra` remplace `verify.yml` : un scénario n'a qu'un
  vérificateur.
- `host.socket` a besoin de `ss` ou de `netstat` dans l'instance. Ce qui
  manque à l'image se pose dans `prepare.yml`, pas dans le rôle.
- `parametrize` fait un test par valeur, et l'échec nomme la valeur.
- `[local]` dans le nom d'un test signifie que votre poste a été testé.

## 🤔 Questions de réflexion

1. Votre rôle installe nginx et le fait écouter sur 8080. Un collègue écrit
   ce test, qui passe. Que prouve-t-il vraiment ?

   ```python
   def test_conf_presente(host):
       assert host.file("/etc/nginx/nginx.conf").exists
   ```

   <details><summary>Réponse</summary>

   Que le fichier existe. Pas qu'il est valide, ni que nginx tourne, ni
   qu'il écoute sur 8080. `host.run("nginx -t").rc == 0`,
   `host.service("nginx").is_running` et un test de socket prouvent l'effet,
   pas la présence d'un fichier.

   </details>

2. Votre équipe n'écrit que du YAML. Faut-il passer ses scénarios à
   testinfra ?

   <details><summary>Réponse</summary>

   Pas pour des contrôles simples : `verify.yml` garde les tests dans le
   langage du rôle, sans Python à maintenir. testinfra devient intéressant
   quand les contrôles ont des conditions ou se répètent sur beaucoup de
   valeurs.

   </details>

## 🚀 Challenge final

Voir [`challenge/README.fr.md`](challenge/README.fr.md).
