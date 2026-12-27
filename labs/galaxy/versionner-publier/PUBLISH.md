# Versionner et publier un rôle Ansible

## Préparer la release

```bash
# 1. Tester le rôle
molecule test
ansible-lint --profile=production roles/webserver/

# 2. Ajouter la nouvelle version en tête de CHANGELOG.md

# 3. Commiter, puis poser un tag annoté vMAJEUR.MINEUR.CORRECTIF
git add CHANGELOG.md
git commit -m "release: v1.2.0"
git tag -a v1.2.0 -m "Release v1.2.0 - Multi-distro support"

# 4. Pousser le commit et le tag
git push origin main
git push origin v1.2.0
```

Pour une collection, `version:` dans `galaxy.yml` doit être la version du
tag, puis on construit l'archive :

```bash
ansible-galaxy collection build chemin/vers/collection --output-path dist
```

## Publier sur Galaxy

Il faut un compte sur https://galaxy.ansible.com et une clé d'API, à
récupérer sur https://galaxy.ansible.com/ui/token. En CI, la clé vient d'un
secret, jamais du dépôt.

Une collection :

```bash
ansible-galaxy collection publish dist/acme-webstack-1.2.0.tar.gz --token "$GALAXY_TOKEN"
```

Un rôle, importé depuis son dépôt GitHub :

```bash
ansible-galaxy role import --token "$GALAXY_TOKEN" <compte_github> <depot>
```

## Épingler chez le consommateur

```yaml
roles:
  # Un rôle s'épingle par une référence exacte : tag, branche ou commit.
  # Les plages ne sont pas acceptées pour les rôles.
  - name: webserver
    src: https://github.com/<compte>/ansible-role-webserver.git
    version: v1.2.0

collections:
  # Une collection installée depuis Galaxy accepte une plage.
  - name: acme.webstack
    version: ">=1.2.0,<2.0.0"
```

## Choisir le numéro

- **Majeur** (1.4.2 → 2.0.0) : l'utilisateur doit modifier son code
  (variable renommée ou supprimée, plateforme retirée).
- **Mineur** (1.4.2 → 1.5.0) : ajout compatible.
- **Correctif** (1.4.2 → 1.4.3) : correction sans changement de ce que le
  rôle accepte.
