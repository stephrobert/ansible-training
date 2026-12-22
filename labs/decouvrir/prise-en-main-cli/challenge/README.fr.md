# Challenge : chiffrer un secret avec ansible-vault

## La situation

L'équipe doit livrer la clé d'API et le mot de passe de base d'une application.
Les deux valeurs vont dans un fichier de variables, qui partira dans le dépôt
Git. Il doit donc être chiffré, et l'automatisation doit pouvoir le relire sans
que personne tape de mot de passe.

## ✅ Mission

Tout se passe dans `labs/decouvrir/prise-en-main-cli/challenge/work/`. Ce
dossier est créé par `dsoxlab run decouvrir-prise-en-main-cli`, qui vous y
place, et Git l'ignore.

1. **`.vault-pass`** contient un mot de passe de votre choix. Ses droits sont
   `0600` : lecture et écriture pour vous seul.
2. **`vault-secret.yml`** est chiffré par `ansible-vault` avec ce fichier de
   mot de passe. Une fois déchiffré, il contient exactement ces deux clés :

   ```yaml
   api_key: cle-api-7f3a
   db_password: base-prod-42
   ```

3. **Aucune copie en clair** de ces valeurs ne reste dans `work/` : ni
   brouillon, ni sauvegarde.

Il n'y a pas de script à écrire. Les gestes sont ceux des exercices 6 et 7 du
cours.

## 🧩 Bloqué ?

```bash
dsoxlab hint decouvrir-prise-en-main-cli
```

Chaque indice coûte des points sur la note finale.

## 🧪 Validation

```bash
dsoxlab check decouvrir-prise-en-main-cli
```

Les tests vérifient quatre choses : les droits `0600` de `.vault-pass`, l'en-tête
Vault de `vault-secret.yml` sans aucune valeur lisible, le contenu obtenu par
`ansible-vault view --vault-password-file .vault-pass vault-secret.yml`, et
l'absence de toute copie en clair dans `work/`.

Lancez `check` dans la session ouverte par `run`, ou après en être sorti par
`exit` : `exit` ferme la session sans toucher à `work/`, et vos deux fichiers
restent en place.

## 🧹 Repartir de zéro

```bash
dsoxlab clean decouvrir-prise-en-main-cli
dsoxlab run decouvrir-prise-en-main-cli
```

`clean` supprime le dossier `work/`, donc `.vault-pass` et `vault-secret.yml`.
`run` le recrée vide.

## 🚀 Pour aller plus loin

- Changez le mot de passe du fichier avec `ansible-vault rekey`, puis vérifiez
  que l'ancien mot de passe ne l'ouvre plus.
- Chiffrez une copie avec une étiquette (`--vault-id`) et comparez la première
  ligne des deux fichiers.
