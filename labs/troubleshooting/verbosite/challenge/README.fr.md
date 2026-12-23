# Un jeton dans les journaux de la CI

## La situation

Le playbook `challenge/depart.yml` pose le jeton de l'API sur **db1.lab**,
puis le relit pour le vérifier. Il a deux défauts. Il échoue avant d'écrire le
jeton. Et, une fois réparé, il affiche le jeton en clair, alors que la CI de
l'équipe publie la sortie de chaque passage dans un journal que tout le monde
peut lire.

## ✅ Ce qui est attendu

Copiez `challenge/depart.yml` en `challenge/solution.yml`, puis corrigez la
copie. Une fois joué, db1.lab est dans cet état :

| Élément | État attendu |
| --- | --- |
| Dossier `/etc/verbosite` | appartient à `root:root`, mode `0700` |
| Fichier `/etc/verbosite/jeton` | appartient à `root:root`, mode `0600`, contient la valeur de `jeton_api` |
| Sortie du playbook joué en `--diff -vvv` | ne montre jamais la valeur du jeton |
| Second passage du playbook | `changed=0` |

Gardez les quatre tâches : le jeton se relit et se vérifie toujours. Ne changez
pas la valeur de `jeton_api`.

Le playbook se joue depuis la racine du dépôt :

```bash
cd $ANSIBLE_TRAINING
cp labs/troubleshooting/verbosite/challenge/depart.yml labs/troubleshooting/verbosite/challenge/solution.yml
ansible-playbook labs/troubleshooting/verbosite/challenge/solution.yml
```

## 🧪 Validation

```bash
dsoxlab check troubleshooting-verbosite
```

Jouez votre playbook avant le contrôle. `check` lit l'état de db1.lab, puis
retire le fichier du jeton et rejoue votre playbook en `--diff -vvv` : le
fichier doit revenir, et la valeur du jeton ne doit apparaître nulle part dans
la sortie. Il rejoue enfin le playbook une fois pour vérifier `changed=0`.

## 🧩 Bloqué ?

```bash
dsoxlab hint troubleshooting-verbosite
```

Les indices sont progressifs et **coûtent des points** : le premier oriente, le
dernier débloque.

## 🧹 Reset

```bash
dsoxlab clean troubleshooting-verbosite
```

db1 repart sans `/etc/verbosite`. Le nettoyage retire aussi le dossier `essai/`
du cours.
