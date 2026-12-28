# Lab 75 — Auditer un rôle Ansible avant adoption

> 💡 **Vous arrivez directement à ce lab sans avoir fait les précédents ?**
> Pré-requis : Ansible installé. Pas besoin des VMs (lab purement local + lecture).

## 🧠 Rappel

🔗 [**Auditer un rôle Ansible tiers**](https://www.stephane-robert.info/docs/infra-as-code/gestion-de-configuration/ansible/roles/auditer-role-existant/)

Avant d'adopter un rôle tiers dans votre projet (et donc de
**l'exécuter avec `become: true`** sur vos serveurs production), passez-le
au crible d'une **checklist d'audit**. Les rôles tiers sont du **code
arbitraire** qui tournera root sur vos machines.

| Risque | Si pas audité |
| --- | --- |
| Maintenance | Rôle abandonné depuis 3 ans, breaking change Ansible 2.18 |
| Sécurité | Téléchargement HTTP non chiffré, secret hardcodé |
| Qualité | Pas d'idempotence, casse au 2e run |
| Compat | Targets RHEL 7 only, votre prod est RHEL 10 |

## 🎯 Objectifs

À la fin de ce lab, vous saurez :

1. Évaluer un rôle sur **6 axes** : mainteneur, qualité, sécurité, tests,
   compat, idempotence.
2. Lire le `meta/main.yml` pour identifier les **plateformes supportées**.
3. Détecter les **anti-patterns** classiques (FQCN absent, secrets hardcodés,
   `command:` sans `creates:`).
4. Calculer un **score d'audit** chiffré (9-10/10 = adopter).
5. **Décider** : adopter / forker / refuser.

## 🔧 Préparation

Le rôle d'exemple, `geerlingguy.docker`, s'installe depuis son dépôt Git, au
commit de sa version 8.0.1, jamais depuis Galaxy : le serveur public a subi
un incident de sécurité en décembre 2026, et rien ne garantit le contenu qu'il
sert.

```bash
ansible-galaxy role install \
  git+https://github.com/geerlingguy/ansible-role-docker.git,5daab495728fb2b6fa35613039bd26b4034cf414,geerlingguy.docker \
  -p ~/audit-roles --no-deps
ls ~/audit-roles/geerlingguy.docker/
```

`--no-deps` n'installe aucune dépendance : celles du rôle se lisent dans
`meta/main.yml` (ici `dependencies: []`) et s'auditent une par une. À la fin du
lab : `rm -rf ~/audit-roles`.

## ⚙️ Arborescence

```text
labs/galaxy/auditer-role-existant/
├── README.md
├── AUDIT_CHECKLIST.md       ← checklist livrée (à étudier)
├── roles/
│   └── webserver/            ← rôle exemple sain (pour comparaison)
└── vendor/
    └── thirdparty_backup/    ← rôle tiers À AUDITER (challenge)
```

## 📚 Exercice 1 — Lire `AUDIT_CHECKLIST.md`

La checklist couvre **6 sections** :

| Section | Items clés |
| --- | --- |
| ✅ Mainteneur | Auteur, date dernier commit, CHANGELOG |
| ✅ Qualité du code | meta/main.yml, argument_specs, FQCN, variables préfixées |
| ✅ Sécurité | Secrets, HTTPS, checksum, permissions, become |
| ✅ Tests | molecule, verify, ansible-lint, CI/CD |
| ✅ Compatibilité | Platforms, min_ansible_version, deps obsolètes |
| ✅ Idempotence | changed=0 au 2e run, changed_when justifié |
| ✅ Maintenabilité | Commentaires, defaults, structure |

**À vous.** Ouvrez `AUDIT_CHECKLIST.md`. Combien de points compte-t-elle ?
Lesquels se vérifient sans lire une ligne du code du rôle ?

<details><summary>Réponse</summary>

30 points. Cinq se vérifient sur la page du dépôt, sans ouvrir le code :
l'auteur, la date du dernier commit, les issues récentes, le CHANGELOG et la
CI active.

</details>

## 📚 Exercice 2 — Audit pratique de `geerlingguy.docker`

```bash
cd ~/audit-roles/geerlingguy.docker/

# Date du dernier commit : le rôle installé n'a pas de dossier .git,
# elle se lit sur la page du dépôt (onglet Commits) ou dans un clone.

# Vérifier FQCN (chercher les non-FQCN)
grep -rE "^\s*-\s*(dnf|apt|copy|template|file|service):" tasks/

# Vérifier presence argument_specs
ls meta/argument_specs.yml 2>/dev/null

# Vérifier scénario molecule
ls molecule/default/molecule.yml 2>/dev/null
```

🔍 **Observation** : `geerlingguy.docker` est un rôle **très
utilisé** — il devrait passer la plupart des checkpoints.

## 📚 Exercice 3 — Détecter les red flags classiques

Restez dans `~/audit-roles/geerlingguy.docker/`. Chaque recherche vise un
anti-pattern de la section Sécurité ou Qualité :

```bash
grep -rnE "(password|api_key|secret|token)" defaults/ tasks/ vars/
grep -rn "http://" defaults/ tasks/ vars/
```

Les deux commandes ne trouvent rien et rendent le code 1 : ni secret en dur,
ni URL en clair.

```bash
grep -rn -A6 "get_url:" tasks/
```

```text
tasks/setup-RedHat.yml:14:  get_url:
tasks/setup-RedHat.yml-15-    url: "{{ docker_yum_repo_url }}"
tasks/setup-RedHat.yml-16-    dest: "/etc/yum.repos.d/docker-{{ docker_edition }}.repo"
tasks/setup-RedHat.yml-17-    owner: root
tasks/setup-RedHat.yml-18-    group: root
tasks/setup-RedHat.yml-19-    mode: 0644
tasks/setup-RedHat.yml-20-  when: docker_add_repo | bool
--
tasks/docker-compose.yml:24:  get_url:
tasks/docker-compose.yml-25-    url: "{{ docker_compose_url }}"
tasks/docker-compose.yml-26-    dest: "{{ docker_compose_path }}"
tasks/docker-compose.yml-27-    mode: 0755
```

**À vous.** Lisez ces deux tâches avec la checklist. Quels points ne passent
pas ? Faites ensuite la même lecture avec
`grep -rn -A4 -E "(command|shell):" tasks/`.

<details><summary>Réponse</summary>

- Aucun des deux `get_url` ne porte de `checksum:` : le fichier téléchargé
  n'est pas vérifié. Le second installe un binaire exécutable (`mode: 0755`).
- Le module s'écrit `get_url`, pas `ansible.builtin.get_url` : pas de FQCN.
  La recherche de l'exercice 2 ne l'avait pas vu, elle ne cherchait que six
  modules.
- Les deux `command:` trouvés portent `changed_when: false` : ce sont des
  lectures (`zypper refresh`, `docker-compose --version`), le point passe.

</details>

## 📚 Exercice 4 — Score d'audit

| Score | Décision |
| --- | --- |
| **9-10/10** sections OK | ✅ Adopter sans réserve. |
| **7-8/10** | ⚠️ Acceptable avec audit complémentaire. |
| **5-6/10** | 🔧 Risqué. Forker ou chercher alternative. |
| **< 5/10** | ❌ Refuser. Maintenance trop coûteuse. |

🔍 **Observation** : un score < 5/10 sur un rôle tiers est un signal fort
pour **écrire le sien** plutôt que d'hériter de la dette technique.

## 📚 Exercice 5 — Auditer `roles/webserver/` du lab

Le rôle livré dans `roles/webserver/` est un rôle **simple**. Passez-le à
la checklist :

- [ ] `meta/main.yml` présent ? Quels champs `galaxy_info` ?
- [ ] `meta/argument_specs.yml` présent ?
- [ ] `tasks/main.yml` utilise FQCN ?
- [ ] `defaults/main.yml` documente les variables ?
- [ ] `README.md` présent ?

Calculez son score sur 10.

<details><summary>Réponse</summary>

Trois points sur cinq : `meta/main.yml` est complet (auteur, licence,
`min_ansible_version`, plateformes EL 9 et 10, `dependencies: []`), les tâches
sont toutes en FQCN, et `defaults/main.yml` regroupe ses variables sous des
commentaires. Manquent `meta/argument_specs.yml` et le `README.md`. Rapporté
sur 10, cela fait 6 : la zone « risqué ». Pour un rôle interne, les deux
manques se comblent en quelques lignes.

</details>

## 🔍 Observations à noter

- **Auditer** = obligatoire avant adoption en production.
- Un rôle sans **`molecule/`** = pas de garantie de fonctionnement.
- Un rôle sans **`argument_specs.yml`** = vous devez vous-même valider les
  inputs au runtime.
- **CHANGELOG.md absent** ou vide = mainteneur n'investit pas dans la
  communication des breaking changes.
- **Préférer Red Hat / geerlingguy / ansible-collections** : ces auteurs
  ont un track record vérifiable.

## 🤔 Questions de réflexion

1. Vous trouvez un rôle parfait sauf qu'il télécharge un binaire en HTTP
   (pas HTTPS). Adoptez-vous ? Quels mitigations envisagez-vous ?

2. Différence entre **forker** un rôle et écrire le sien ? Quels critères
   pour choisir ?

3. Sur quels critères jugez-vous **CRITIQUES** (refus immédiat) vs
   **MAJEURS** (audit complémentaire) ?

## 🚀 Challenge final

Voir [`challenge/README.md`](challenge/README.md).

## 💡 Pour aller plus loin

- **`ansible-lint --profile=production`** : run sur le rôle audité.
- **`safety check`** sur les `requirements.txt` éventuels.
- **`grype`** ou **`trivy`** : scan vulnérabilités sur les images Docker
  référencées.
- **Audit automatisé** : intégrer le rôle dans un repo + faire tourner
  Molecule pour valider en pratique.

## 🔍 Linter avec `ansible-lint`

```bash
ansible-lint labs/galaxy/auditer-role-existant/
```
