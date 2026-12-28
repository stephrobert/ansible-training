# ansible-galaxy : fiche de commandes

Toutes ces commandes travaillent sur le disque, sans serveur Galaxy. Le serveur
public a subi un incident de sécurité en décembre 2026, et rien ne garantit le
contenu qu'il sert : n'installez rien par son nom.

## Créer

```bash
# Squelette d'un rôle, dans roles/
ansible-galaxy role init nginx --init-path roles

# Squelette d'une collection, dans collections/<namespace>/<nom>/
ansible-galaxy collection init monorg.outils --init-path collections
```

## Construire

```bash
# Archive <namespace>-<nom>-<version>.tar.gz dans dist/
ansible-galaxy collection build collections/monorg/outils --output-path dist
```

## Installer sans serveur

```bash
# Une collection depuis son archive
ansible-galaxy collection install dist/monorg-outils-1.0.0.tar.gz -p installees --no-deps

# Rôles et collections depuis Git, au commit (voir collections/requirements
# et galaxy/installer-roles)
ansible-galaxy role install -r requirements.yml -p roles --no-deps
ansible-galaxy collection install -r requirements.yml -p collections --no-deps
```

## Lister et retirer

```bash
ansible-galaxy role list
ansible-galaxy collection list -p installees
ansible-galaxy role remove nginx
```

## Vérifier

```bash
# Les fichiers installés correspondent-ils à leur manifeste ?
ansible-galaxy collection verify --offline monorg.outils -p installees
```
