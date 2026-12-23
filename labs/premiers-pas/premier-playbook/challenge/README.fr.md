# Une page d'état sur db1

## La situation

L'équipe supervision veut une page HTTP sur **db1.lab**, servie par Apache httpd, et
lisible depuis les autres machines du lab. Vous l'écrivez depuis votre poste,
dans un playbook : personne ne se connecte sur db1 pour bricoler à la main.

## ✅ Ce qui est attendu

Écrivez `labs/premiers-pas/premier-playbook/challenge/solution.yml`. Une fois
joué, db1.lab est dans cet état :

| Élément | État attendu |
| --- | --- |
| Paquet `httpd` | installé |
| Service `httpd` | démarré, et activé au démarrage de la machine |
| HTTP (port 80) dans firewalld | ouvert maintenant, et toujours ouvert après un redémarrage |
| Page d'accueil d'httpd (`/var/www/html/index.html`) | contient le texte `Hello from db1.lab, Ansible RHCE 2026` |
| `http://db1.lab/` | répond `200` depuis **control-node.lab**, avec ce texte |
| Second passage du playbook | `changed=0` |

Le texte doit être recopié à l'identique.

Le playbook se joue depuis la racine du dépôt :

```bash
cd $ANSIBLE_TRAINING
ansible-playbook labs/premiers-pas/premier-playbook/challenge/solution.yml
```

Vérifiez vous-même depuis une autre machine que db1, avant le contrôle :

```bash
ansible control-node.lab -m ansible.builtin.uri -a "url=http://db1.lab/ return_content=true"
```

## 🧪 Validation

```bash
dsoxlab check premiers-pas-premier-playbook
```

Jouez votre playbook avant le contrôle : `check` lit l'état de db1.lab,
puis rejoue le playbook une fois pour vérifier `changed=0`. Il vérifie que :

- httpd est installé, démarré et activé ;
- HTTP est ouvert dans la configuration active **et** dans la configuration
  enregistrée de firewalld ;
- `http://db1.lab/` répond `200` depuis control-node.lab ;
- la page contient le texte attendu ;
- un second passage ne change rien.

## 🧹 Reset

```bash
dsoxlab clean premiers-pas-premier-playbook
```

db1 repart sans httpd, avec HTTP fermé. Le nettoyage retire aussi ce que le
cours a posé sur web2.
