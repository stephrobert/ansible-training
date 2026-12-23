# Trois nœuds à remettre d'aplomb

Sur **web1.lab**, **web2.lab** et **db1.lab**, quelqu'un a arrêté chronyd et
firewalld, et la ligne qui nomme le control node a disparu de `/etc/hosts`.
Les horloges vont dériver, plus rien n'est filtré, et les scripts qui
appellent `control-node.lab` par son nom dépendent du DNS du réseau de lab.
Vous écrivez le playbook qui remet ces trois nœuds dans un état connu, et qui
peut se rejouer sans rien casser.

## 🎯 Ce qui est attendu

Depuis votre poste, dans le dépôt de formation, écrivez
`labs/bootstrap/prepare-managed-nodes/challenge/solution.yml`. Il cible le
groupe `rhce_lab` de l'inventaire du dépôt (web1, web2 et db1).

| Élément | État attendu sur chaque managed node |
| --- | --- |
| chronyd | démarré, et activé au démarrage |
| firewalld | démarré, et activé au démarrage |
| SSH dans firewalld | autorisé tout de suite **et** après un rechargement ou un redémarrage |
| `/etc/hosts` | **une seule** ligne pour `control-node.lab`, avec son adresse réelle |
| Second passage | `changed=0` sur les trois nœuds |

L'adresse réelle de control-node.lab se lit dans ses facts :

```bash
ansible control-node.lab -m ansible.builtin.setup -a "filter=ansible_default_ipv4"
```

Jouez votre playbook depuis la racine du dépôt :

```bash
ansible-playbook labs/bootstrap/prepare-managed-nodes/challenge/solution.yml
```

Votre playbook se joue sans `-e` : `dsoxlab check` le rejoue tel quel.
Écrivez l'adresse dans la tâche, ou lisez-la dans les facts de
control-node.lab comme le fait la leçon.

SELinux est déjà en enforcing dans l'image, et le cours le vérifie avec vous.
Le challenge ne le note pas.

La version complète du bootstrap, celle que joue `mise run provision`, est à la
racine du dépôt : `bootstrap/prepare-managed-nodes.yml`. Elle fait plus que ce
challenge (paquets, SELinux, fuseau horaire, tous les nœuds dans `/etc/hosts`).
Lisez-la après avoir écrit la vôtre.

## 🧩 Bloqué ?

```bash
dsoxlab hint bootstrap-prepare-managed-nodes
```

## ✅ Vérification

```bash
dsoxlab check bootstrap-prepare-managed-nodes
```

Les tests vérifient, sur web1, web2 et db1 :

- chronyd démarré et activé ;
- firewalld démarré et activé, et SSH autorisé dans la configuration active
  comme dans la configuration permanente (un seul test pour les trois) ;
- une seule ligne de `/etc/hosts` pour `control-node.lab`, avec l'adresse que
  porte la machine ;
- un second passage de votre playbook à `changed=0`.

## 🧹 Remise à zéro

```bash
dsoxlab clean bootstrap-prepare-managed-nodes
```

Le nettoyage remet chronyd, firewalld et la ligne de `control-node.lab` sur les
trois nœuds, et retire ce que les exercices du cours ont posé sur
control-node.lab.
