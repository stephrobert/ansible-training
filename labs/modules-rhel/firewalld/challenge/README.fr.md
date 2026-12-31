# Ouvrir la stack web sans laisser la porte ouverte au reboot

## La situation

L'application passe en production sur **web1.lab** ce soir : le site public en
HTTP et HTTPS, plus deux ports dont l'équipe de dev a encore besoin pour son
instance de staging. La mise en service précédente explique très bien pourquoi
plus personne ne fait confiance aux commandes de pare-feu tapées à la main. Les
règles avaient été appliquées à la console, avaient fonctionné tout l'après-midi,
et avaient disparu au reboot de maintenance : le site était injoignable à 6 h et
personne ne comprenait pourquoi. Vous refaites tout depuis **control-node.lab**.

Votre mission :

1. Vous assurer que firewalld est **installé, démarré et activé au boot** sur
   **web1.lab**, avant d'écrire la moindre règle dans le vide.
2. Autoriser les deux **services web prédéfinis** dans la zone publique, par
   leur nom de service plutôt que par des numéros de ports bruts.
3. Ouvrir les deux **ports custom du staging** dans la même zone.
4. Chaque règle doit être **active tout de suite et survivre au reboot** :
   n'obtenir que l'un des deux, c'est exactement le piège qui a fait tomber le
   site.

La méthode complète est dans le guide compagnon :
https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/modules/systeme/module-firewalld/

## Le challenge

### Objectif

Sur **web1.lab**, avec un playbook écrit dans
`labs/modules-rhel/firewalld/challenge/solution.yml` :

- firewalld est installé, démarré et activé au démarrage ;
- les services prédéfinis `http` et `https` sont autorisés dans la zone
  `public` ;
- les ports `8080/tcp` et `8443/tcp` sont ouverts dans la même zone ;
- chaque règle est active tout de suite et toujours là après un redémarrage ;
- un second passage du playbook ne change rien.

### Point de départ

```yaml
---
- name: Challenge - firewalld web stack
  hosts: web1.lab
  become: true
  tasks:
    - name: Installer firewalld
      # à compléter

    - name: Démarrer et activer firewalld
      # à compléter

    - name: Autoriser les services web
      # à compléter

    - name: Ouvrir les ports du staging
      # à compléter
```

Les modules et les options sont ceux du cours. Relisez les exercices 3 et 4 si
vous hésitez sur ce qui survit à un redémarrage.

### Lancement

```bash
ansible-playbook labs/modules-rhel/firewalld/challenge/solution.yml
ansible web1.lab -m ansible.builtin.command -a "firewall-cmd --list-all"
ansible web1.lab -m ansible.builtin.command -a "firewall-cmd --permanent --list-all"
```

Les deux listes doivent montrer les mêmes services et les mêmes ports.

### Validation automatisée

Un test **redémarre web1** (environ 90 s). Il est marqué `slow`. Il est là
exprès : seul un redémarrage prouve qu'une règle survit, lire la
configuration permanente n'en prouve rien. Pendant vos essais, vous pouvez
l'écarter :

```bash
pytest -m 'not slow' labs/modules-rhel/firewalld/challenge/tests/
```

Lancez la suite complète au moins une fois avant de considérer le challenge
terminé :

```bash
dsoxlab check modules-rhel-firewalld
```

### Remise à zéro

```bash
dsoxlab clean modules-rhel-firewalld
```

### Pour aller plus loin

- Une zone se crée avec `ansible.posix.firewalld`, `zone:` et `state: present`,
  en permanent seulement, puis un rechargement. `ansible.posix.firewalld_info`
  ne fait que lire l'état des zones.
- `rich_rule:` filtre par adresse source ou limite le débit.
- `source:` range un sous-réseau dans une zone (`source: 192.0.2.0/24`). Une
  source rattachée à une zone sans `ssh` ne peut plus ouvrir de connexion SSH.
- Lint :

  ```bash
  ansible-lint labs/modules-rhel/firewalld/challenge/solution.yml
  ```
