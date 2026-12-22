# Mission : servir une page sur les deux serveurs web

## La situation

L'équipe web vous confie deux serveurs neufs, web1.lab et web2.lab. Elle veut
une page d'accueil qui indique quelle machine a répondu, pour repérer d'un coup
d'œil le serveur qui sert une requête. Deux comptes doivent aussi y exister. Un
troisième compte figure dans la liste, mais il est désactivé.

Tout doit passer par un playbook que l'équipe pourra rejouer sans crainte.

## Ce qui vous est fourni

Tout est dans `labs/epreuve/converger-un-serveur-web/` :

- `fourni/hosts.yml` : l'inventaire des machines du lab. Il ne déclare pas de
  groupe `webservers`.
- `fourni/comptes.yml` : la liste des comptes, avec pour chacun un nom, un
  commentaire et un champ `actif`.

Ne modifiez pas les fichiers de `fourni/`. Les deux serveurs n'ont aucun
serveur web, et le service http est fermé dans leur pare-feu.

Avant de commencer, vérifiez que les machines répondent :

```bash
cd $ANSIBLE_TRAINING
ansible all -m ansible.builtin.ping
```

## Ce que vous livrez

Deux fichiers, dans le dossier de l'épreuve :

1. `inventory/hosts.yml` : une copie de `fourni/hosts.yml`, complétée d'un
   groupe `webservers` qui contient web1.lab et web2.lab.
2. `challenge/solution.yml` : un playbook qui vise le groupe `webservers` et
   lit `fourni/comptes.yml`.

Le playbook se lance depuis le dossier de l'épreuve :

```bash
cd $ANSIBLE_TRAINING/labs/epreuve/converger-un-serveur-web
ansible-playbook -i inventory/ challenge/solution.yml
```

## L'état attendu

Sur web1.lab et sur web2.lab :

- nginx est installé, démarré, et démarre au boot ;
- le service `http` est ouvert dans firewalld, maintenant et après un
  rechargement du pare-feu ;
- la page servie à la racine du site contient le nom court de la machine
  (`web1` ou `web2`), et seulement le sien ;
- les comptes dont `actif` vaut `true` existent ; le compte désactivé n'existe
  pas.

Et pour le playbook :

- un second passage affiche `changed=0` sur les deux serveurs ;
- si une machine injoignable s'ajoute au groupe `webservers`, web1.lab et
  web2.lab vont quand même au bout du play.

## Vérifier votre travail

```bash
dsoxlab check
```

Le résultat donne un verdict par contrôle, sans détail. Pour repartir de l'état
de départ :

```bash
dsoxlab reset
```
