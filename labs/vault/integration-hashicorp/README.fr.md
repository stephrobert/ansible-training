# Lab 82 : lire des secrets dans HashiCorp Vault ou OpenBao

> **Pré-requis** : Docker, et la chaîne Ansible du dépôt (`mise install` à la
> racine, qui installe aussi le module Python `hvac`).

## Rappel

[**HashiCorp Vault / OpenBao avec Ansible**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/secrets-vault/integration-hashicorp-vault/)

Ansible Vault chiffre un fichier avec un mot de passe. Qui détient ce mot de
passe lit tout, et rien ne dit qui a lu quoi ni quand. Un serveur de secrets
comme **HashiCorp Vault** garde les secrets chez lui, journalise chaque accès,
et ne donne à chaque client que les chemins que sa politique autorise.

**OpenBao** est un fork de Vault. Son API est la même pour ce que fait ce lab
(moteur KV v2, jeton, AppRole), donc un playbook écrit pour l'un marche avec
l'autre. Ils se distinguent par la licence : Vault est sous **BSL 1.1**, qui
autorise l'usage en production sauf pour proposer à des tiers une offre
concurrente des produits payants d'HashiCorp ; OpenBao est sous **MPL-2.0**.

Côté Ansible, la collection `community.hashi_vault` fournit la lookup
`vault_kv2_get`. Elle s'exécute sur le poste qui lance Ansible, et y importe
`hvac`.

## Objectifs

À la fin de ce lab, vous saurez :

1. Écrire un secret dans le moteur KV v2 et relire une ancienne version.
2. Lire ce secret depuis un playbook avec `vault_kv2_get`, sans aucune valeur
   dans le YAML.
3. Reconnaître l'erreur d'un chemin qui inclut le point de montage.
4. Remplacer le jeton root par AppRole, avec une politique qui ne donne qu'un
   chemin.

## Préparation

```bash
cd $ANSIBLE_TRAINING
mise install
ansible-galaxy collection install -r requirements.yml --no-deps
dsoxlab run vault-integration-hashicorp
```

`dsoxlab run` démarre le serveur déclaré dans le `lab.yaml` : Vault 2.2.3 en
mode développement, conteneur `dsoxlab-ansible-training-vault`, jeton root
`lab82-root`. Il y pose aussi le secret `secret/lab82`, que lira le challenge.

Le serveur répond sur **`http://127.0.0.1:8201`**. La leçon utilise 8200, le
port par défaut de Vault. Le lab en prend un autre pour ne pas tomber sur le
Vault d'une autre formation déjà lancé sur ce port.

Le mode développement garde tout en mémoire, sans TLS, déverrouillé, avec un
jeton root connu. Il ne sert qu'à apprendre.

Exportez l'adresse et le jeton : le client `vault`, comme la lookup Ansible,
les lisent dans l'environnement.

```bash
export VAULT_ADDR=http://127.0.0.1:8201
export VAULT_TOKEN=lab82-root
```

Pour taper moins, les commandes `vault` passent par un alias vers le
conteneur :

```bash
alias vault='docker exec -i dsoxlab-ansible-training-vault vault'
vault status
```

`vault status` doit afficher `Sealed  false` et `Version  2.2.3`.

Les exercices utilisent le secret `secret/cours/app`. Le challenge utilise
`secret/lab82`. Écrivez vos playbooks d'exercice dans
`labs/vault/integration-hashicorp/challenge/work/`.

## Exercice 1 : écrire un secret et relire une version

Écrivez un secret avec deux clés, `user` et `password` :

```bash
vault kv put secret/cours/app user=app_cours password=Cours-Vault-2026
```

La sortie affiche `secret/data/cours/app` et `version 1`. Le chemin que vous
tapez est `secret/cours/app`, mais l'API range les données sous
`secret/data/…` : c'est la marque du moteur KV v2.

Changez maintenant le mot de passe avec la même commande et une autre valeur.
Puis affichez le mot de passe actuel, et celui de la version 1, avec l'option
`-field=password` de `vault kv get`. Trouvez dans `vault kv get -help`
l'option qui choisit la version.

<details><summary>Réponse</summary>

```bash
vault kv get -field=password secret/cours/app
vault kv get -version=1 -field=password secret/cours/app
```

KV v2 garde les anciennes versions. `vault kv metadata get secret/cours/app`
affiche `current_version 2` et l'historique des deux versions.

</details>

## Exercice 2 : lire le secret depuis Ansible

Complétez ce playbook pour qu'il affiche l'utilisateur, la **longueur** du mot
de passe et le numéro de version, sans jamais afficher le mot de passe.

```yaml
---
- name: Lire un secret du cours dans Vault
  hosts: localhost
  connection: local
  gather_facts: false
  become: false
  vars:
    ansible_ssh_private_key_file: null
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', '???') }}"
  tasks:
    - name: Afficher ce qui n'est pas secret
      ansible.builtin.debug:
        msg:
          - "utilisateur : {{ ??? }}"
          - "longueur du mot de passe : {{ ??? }}"
          - "version : {{ app.metadata.version }}"
```

`ansible_ssh_private_key_file: null` neutralise la clé SSH de l'inventaire du
dépôt, que `localhost` ne sait pas résoudre. La lookup trouve l'adresse et le
jeton dans `VAULT_ADDR` et `VAULT_TOKEN`.

```bash
ansible-playbook labs/vault/integration-hashicorp/challenge/work/lire.yml
```

<details><summary>Une solution</summary>

```yaml
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', 'cours/app') }}"
  tasks:
    - name: Afficher ce qui n'est pas secret
      ansible.builtin.debug:
        msg:
          - "utilisateur : {{ app.secret.user }}"
          - "longueur du mot de passe : {{ app.secret.password | length }}"
          - "version : {{ app.metadata.version }}"
```

La lookup rend un dictionnaire : les clés du secret sont sous `secret`, les
informations de version sous `metadata`. Le playbook affiche `version : 2` et
la longueur du mot de passe que vous avez posé en dernier.

</details>

Le chemin `cours/app` ne contient pas `secret/`. L'option
`engine_mount_point` dit où est monté le moteur, et elle vaut `secret` par
défaut. L'écrire quand même rend le playbook lisible, et devient obligatoire
quand le moteur est monté ailleurs, ce qui est courant en production.

## Exercice 3 : la panne du chemin complet

Un collègue a écrit la lookup avec le chemin qu'il tape dans le terminal :

```yaml
    app: "{{ lookup('community.hashi_vault.vault_kv2_get', 'secret/cours/app') }}"
```

Avant de lancer, notez l'URL que la lookup va interroger. Modifiez votre
playbook, lancez-le, et comparez avec l'URL qui termine le message d'erreur.

<details><summary>Réponse</summary>

```text
Invalid or missing path ['secret/cours/app'] with secret version 'latest'.
Check the path or secret version: None, on get
http://127.0.0.1:8201/v1/secret/data/secret/cours/app
```

La lookup ajoute elle-même le point de montage et `data/`. Le chemin donné
doit partir **du point de montage**, pas de la racine. Remettez `cours/app`.

</details>

## Exercice 4 : remplacer le jeton root par AppRole

Le jeton root peut tout lire et tout modifier. Un pipeline n'a besoin que de
lire un chemin. **AppRole** donne à une machine deux identifiants :

- le `role_id` désigne le rôle, comme un nom d'utilisateur. Seul, il ne permet
  pas de se connecter ;
- le `secret_id` tient lieu de mot de passe. Il est sensible, et ici il expire
  au bout de 15 minutes.

Vault les échange contre un jeton limité par une **politique**.

Créez le fichier `ansible-readonly.hcl` dans `challenge/work/`. La politique
doit donner le seul droit `read` sur les données de `secret/cours/app`. Pensez
au `data/` vu à l'exercice 1.

<details><summary>Une solution</summary>

```hcl
path "secret/data/cours/app" {
  capabilities = ["read"]
}
```

</details>

Chargez la politique, activez AppRole et créez le rôle. Le `-` dit à `vault`
de lire la politique sur son entrée standard, d'où le `-i` de l'alias :

```bash
cd labs/vault/integration-hashicorp/challenge/work
vault policy write ansible-readonly - < ansible-readonly.hcl
vault auth enable approle
vault write auth/approle/role/ansible-app \
  token_policies=ansible-readonly secret_id_ttl=15m token_ttl=1h
```

Placez les deux identifiants dans les variables que lit la collection, sans
les afficher :

```bash
export ANSIBLE_HASHI_VAULT_ROLE_ID=$(vault read -field=role_id auth/approle/role/ansible-app/role-id)
export ANSIBLE_HASHI_VAULT_SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/ansible-app/secret-id)
```

Dans votre playbook de l'exercice 2, ajoutez `auth_method='approle'` à la
lookup, puis relancez-le depuis ce répertoire avec
`ansible-playbook lire.yml`. Il doit afficher les mêmes valeurs.

Changez ensuite le chemin pour `lab82`, le secret du challenge. Avant de
lancer, prédisez le résultat.

<details><summary>Réponse</summary>

```text
Forbidden: Permission Denied to path ['lab82']: 1 error occurred:
	* permission denied
, on get http://127.0.0.1:8201/v1/secret/data/lab82
```

Le jeton obtenu par AppRole ne porte que la politique `ansible-readonly`.
`VAULT_TOKEN` contient toujours le jeton root, mais `auth_method='approle'`
fait passer la lookup par AppRole. En intégration continue, le pipeline
fournit ces deux variables masquées, et ne les passe jamais avec `-e`, qui les
rendrait visibles dans la liste des processus.

</details>

Remettez `cours/app` dans votre playbook.

## Nettoyage

```bash
unset ANSIBLE_HASHI_VAULT_ROLE_ID ANSIBLE_HASHI_VAULT_SECRET_ID
unalias vault
cd $ANSIBLE_TRAINING
```

Le serveur garde tout en mémoire : `dsoxlab clean vault-integration-hashicorp`
l'arrête, et le prochain `dsoxlab run` repart d'un serveur vide où seul
`secret/lab82` est reposé. Gardez-le démarré pour le challenge.

## Questions de réflexion

1. Qu'apporte Vault par rapport à un fichier chiffré par Ansible Vault, quand
   une personne qui avait accès quitte l'équipe ?
2. Pourquoi le `secret_id` doit-il expirer vite, alors que le `role_id` peut
   rester le même ?
3. Que perd-on si le jeton root d'un vrai serveur fuite ? Et un `secret_id`
   de 15 minutes ?

## Challenge final

Le challenge ([`challenge/README.fr.md`](challenge/README.fr.md)) fait lire
`secret/lab82` par un playbook qui n'écrit que la longueur des deux secrets
dans un fichier protégé. Les tests relisent les secrets dans Vault, comparent
les longueurs, cherchent une valeur laissée en clair et rejouent le playbook
sans `VAULT_ADDR` ni `VAULT_TOKEN`.

```bash
dsoxlab challenge vault-integration-hashicorp
dsoxlab check vault-integration-hashicorp
```

## Pour aller plus loin

- **OpenBao** : la leçon montre le même serveur lancé avec l'image OpenBao.
  Le playbook du challenge marche sans changement.
- **Journal d'audit** : `vault audit enable file file_path=…` trace chaque
  lecture. C'est lui qui répond à « qui a lu ce secret ».
- **Lab 83** : Passbolt, un gestionnaire de mots de passe d'équipe.
