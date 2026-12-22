"""Tests du lab ee-ci-pipeline : les deux pipelines de l'EE de l'équipe.

Le produit du lab est un fichier de pipeline, donc on lit sa STRUCTURE YAML,
jamais son texte : un commentaire qui cite `cosign` ne signe rien. Deux contrôles
vont plus loin que la forme :

- actionlint est joué sur le workflow (outil épinglé dans mise.toml) ;
- chaque `uses:` est confronté aux tags réels de l'action par `git ls-remote` :
  le SHA doit être celui du COMMIT d'un tag. Le SHA de l'objet d'un tag annoté
  a lui aussi 40 caractères, et un test qui ne compte que les caractères le
  laisse passer.
"""

import re
import shlex
import shutil
import subprocess
from itertools import pairwise
from pathlib import Path

import yaml

from conftest import message

LAB_DIR = Path(__file__).resolve().parents[2]
WORK = LAB_DIR / "challenge" / "work"
WORKFLOW = WORK / ".github" / "workflows" / "build-ee.yml"
GITLAB_CI = WORK / ".gitlab-ci.yml"

STAGES = ["controle", "build", "scan", "push", "sign"]
GITLAB_RESERVES = {"stages", "variables", "default", "include", "workflow", "image", "services"}


def _yaml(chemin):
    assert chemin.is_file(), message(
        en=f"{chemin.relative_to(LAB_DIR)} is missing: run `dsoxlab run ee-ci-pipeline` again.",
        fr=f"{chemin.relative_to(LAB_DIR)} manque : relancez `dsoxlab run ee-ci-pipeline`.",
    )
    donnees = yaml.safe_load(chemin.read_text())
    assert isinstance(donnees, dict), message(
        en=f"{chemin.name} is not a YAML mapping.",
        fr=f"{chemin.name} n'est pas un dictionnaire YAML.",
    )
    return donnees


def _workflow():
    return _yaml(WORKFLOW)


def _job(nom):
    jobs = _workflow().get("jobs") or {}
    job = jobs.get(nom)
    assert isinstance(job, dict), message(
        en=f"The workflow has no `{nom}` job. Seen: {sorted(jobs)}",
        fr=f"Le workflow n'a pas de job `{nom}`. Vu : {sorted(jobs)}",
    )
    return job


def _etapes(job):
    return [e for e in (job.get("steps") or []) if isinstance(e, dict)]


def _texte(etape):
    return (str(etape.get("uses", "")) + " " + str(etape.get("run", ""))).lower()


def _rang(etapes, predicat):
    for i, etape in enumerate(etapes):
        if predicat(etape):
            return i
    return None


CODE_SORTIE_1 = re.compile(r"--exit-code(?:=|\s+)['\"]?1\b")
CONNEXION = re.compile(r"\b(docker|podman|cosign)\s+login\b")


def _scan_bloquant(etape):
    if "trivy" not in _texte(etape):
        return False
    avec = etape.get("with") or {}
    return str(avec.get("exit-code", "")).strip() == "1" or bool(CODE_SORTIE_1.search(str(etape.get("run", ""))))


def _pousse(etape):
    return bool(re.search(r"\b(docker|podman)\s+push\b", str(etape.get("run", ""))))


def _signe(etape):
    return "cosign sign" in str(etape.get("run", ""))


def _construit(etape):
    return bool(re.search(r"\bansible-builder\s+build\b|\b(docker|podman|buildah)\s+(build|bud)\b",
                          str(etape.get("run", ""))))


def _graves(texte):
    """Les gravités demandées à Trivy, lues dans `severity:` ou `--severity`."""
    trouve = re.search(r"--severity(?:=|\s+)(?:\"([^\"]*)\"|'([^']*)'|(\S+))", texte)
    brut = next((g for g in trouve.groups() if g is not None), "") if trouve else texte
    return {g.strip(" '\"").upper() for g in brut.split(",") if g.strip(" '\"")}


def _commandes(texte):
    """Chaque commande shell d'un texte : une par ligne, et une de plus à chaque `&&` ou `;`."""
    texte = re.sub(r"\\\n\s*", " ", texte)  # une ligne finie par un antislash continue sur la suivante
    return [c.strip() for ligne in texte.splitlines() for c in re.split(r"&&|;", ligne) if c.strip()]


def _gestes(etapes, *environnements):
    """Les étapes déroulées en gestes, dans l'ordre : un `uses:` avec son registre, ou chaque commande d'un `run:`."""
    gestes = []
    for e in etapes:
        if e.get("uses"):
            registre = _developper(str((e.get("with") or {}).get("registry", "")), *environnements, e.get("env"))
            gestes.append(f"uses: {e['uses']} registry: {registre}")
        else:
            gestes += _commandes(_developper(str(e.get("run", "")), *environnements, e.get("env")))
    return gestes


def _premier(lignes, motif):
    return next((i for i, ligne in enumerate(lignes) if re.search(motif, ligne)), None)


def _developper(texte, *environnements):
    """Remplace $NOM, ${NOM} et ${{ env.NOM }} par leur valeur déclarée dans un `env:`."""
    valeurs = {}
    for env in environnements:
        valeurs.update({str(k): str(v) for k, v in (env or {}).items()})
    for _ in range(3):
        texte = re.sub(r"\$\{\{\s*env\.(\w+)\s*\}\}|\$\{(\w+)\}|\$(\w+)",
                       lambda m: valeurs.get(m.group(1) or m.group(2) or m.group(3), m.group(0)), texte)
    return texte


# --- GitHub Actions --------------------------------------------------------------


def test_le_workflow_passe_actionlint():
    """actionlint lit le workflow comme GitHub le lirait."""
    assert shutil.which("actionlint"), message(
        en="actionlint is not installed: run `mise install` at the root of the repository.",
        fr="actionlint n'est pas installé : lancez `mise install` à la racine du dépôt.",
    )
    resultat = subprocess.run(
        ["actionlint", "-no-color", str(WORKFLOW)],
        capture_output=True, text=True, check=False,
    )
    assert resultat.returncode == 0, message(
        en=f"actionlint rejects the workflow:\n{resultat.stdout}{resultat.stderr}",
        fr=f"actionlint refuse le workflow :\n{resultat.stdout}{resultat.stderr}",
    )


def test_le_workflow_part_des_pr_et_des_tags():
    """Une PR déclenche le contrôle, un tag v* la publication, un push de branche rien."""
    config = _workflow()
    on = config.get("on", config.get(True))
    assert isinstance(on, dict), message(
        en=f"`on:` must list the triggers as a mapping. Seen: {on!r}",
        fr=f"`on:` doit lister les déclencheurs sous forme de dictionnaire. Vu : {on!r}",
    )
    assert "pull_request" in on, message(
        en="The workflow must start on `pull_request`.",
        fr="Le workflow doit démarrer sur `pull_request`.",
    )
    push = on.get("push") or {}
    assert push.get("tags") == ["v*"] and not push.get("branches"), message(
        en=f"`push:` must only react to tags `v*`, with no branch. Seen: {push!r}",
        fr=f"`push:` ne doit réagir qu'aux tags `v*`, sans branche. Vu : {push!r}",
    )


def test_les_permissions_globales_sont_vides():
    assert _workflow().get("permissions") == {}, message(
        en="The global `permissions:` must be `{}`: each job then asks for what it uses.",
        fr="Les `permissions:` globales doivent valoir `{}` : chaque job demande ensuite ce qu'il utilise.",
    )


def test_le_controle_ne_fait_que_lire():
    """Le job qui tourne sur les PR ne reçoit que la lecture du dépôt."""
    droits = _job("controler").get("permissions")
    assert droits == {"contents": "read"}, message(
        en=f"The `controler` job must only get `contents: read`. Seen: {droits!r}",
        fr=f"Le job `controler` ne doit recevoir que `contents: read`. Vu : {droits!r}",
    )


def test_le_controle_genere_le_contexte_de_la_recette():
    etapes = _etapes(_job("controler"))
    assert any("ansible-builder create" in str(e.get("run", "")) for e in etapes), message(
        en="The `controler` job must run `ansible-builder create` on the recipe.",
        fr="Le job `controler` doit lancer `ansible-builder create` sur la recette.",
    )


def test_la_publication_attend_le_controle_et_un_tag():
    job = _job("publier")
    besoins = job.get("needs")
    besoins = [besoins] if isinstance(besoins, str) else (besoins or [])
    assert "controler" in besoins, message(
        en=f"`publier` must wait for `controler` (`needs:`). Seen: {job.get('needs')!r}",
        fr=f"`publier` doit attendre `controler` (`needs:`). Vu : {job.get('needs')!r}",
    )
    condition = str(job.get("if", "")).replace('"', "'").replace(" ", "")
    assert "startsWith(github.ref,'refs/tags/" in condition and "!" not in condition, message(
        en=f"`publier` must only run for a tag (`if:` on github.ref). Seen: {condition!r}",
        fr=f"`publier` ne doit tourner que pour un tag (`if:` sur github.ref). Vu : {condition!r}",
    )


def test_la_publication_a_juste_ses_droits():
    droits = _job("publier").get("permissions")
    attendu = {"contents": "read", "packages": "write", "id-token": "write"}
    assert droits == attendu, message(
        en=f"`publier` needs exactly {attendu}. Seen: {droits!r}",
        fr=f"`publier` a besoin d'exactement {attendu}. Vu : {droits!r}",
    )


def test_aucun_checkout_ne_garde_le_jeton():
    checkouts = [
        (nom, e)
        for nom, job in (_workflow().get("jobs") or {}).items()
        if isinstance(job, dict)
        for e in _etapes(job)
        if "actions/checkout" in str(e.get("uses", ""))
    ]
    assert len(checkouts) >= 2, message(
        en="Each job must check out the repository with actions/checkout.",
        fr="Chaque job doit récupérer le dépôt avec actions/checkout.",
    )
    for nom, e in checkouts:
        assert (e.get("with") or {}).get("persist-credentials") is False, message(
            en=f"The checkout of `{nom}` must set `persist-credentials: false`.",
            fr=f"Le checkout de `{nom}` doit poser `persist-credentials: false`.",
        )


def test_le_scan_bloque_avant_la_publication():
    etapes = _etapes(_job("publier"))
    scan = _rang(etapes, _scan_bloquant)
    push = _rang(etapes, _pousse)
    assert scan is not None, message(
        en="`publier` must scan the image with Trivy and fail on findings (`exit-code: '1'`).",
        fr="`publier` doit scanner l'image avec Trivy et échouer s'il trouve (`exit-code: '1'`).",
    )
    assert push is not None and scan < push, message(
        en="The image must be pushed (`docker push` or `podman push`) AFTER the scan.",
        fr="L'image doit être poussée (`docker push` ou `podman push`) APRÈS le scan.",
    )


def test_la_publication_construit_avant_de_scanner():
    etapes = _etapes(_job("publier"))
    construit = _rang(etapes, _construit)
    scan = _rang(etapes, _scan_bloquant)
    assert construit is not None and (scan is None or construit < scan), message(
        en="`publier` must build the image (`ansible-builder build`, `docker build` or "
        "`podman build`) BEFORE scanning it.",
        fr="`publier` doit construire l'image (`ansible-builder build`, `docker build` ou "
        "`podman build`) AVANT de la scanner.",
    )


def test_le_scan_vise_high_et_critical():
    """Seul un scan bloquant compte : un second scan sans `exit-code` ne bloque rien."""
    vues = []
    for e in _etapes(_job("publier")):
        avec = e.get("with") or {}
        if "trivy" in str(e.get("uses", "")).lower() and str(avec.get("exit-code", "")).strip() == "1":
            vues.append(_graves(str(avec.get("severity", ""))))
        # Dans un `run:`, chaque commande compte à part : seule celle qui porte `--exit-code 1` bloque.
        vues += [
            _graves(c) if "--severity" in c else set()
            for c in _commandes(str(e.get("run", "")))
            if "trivy" in c and CODE_SORTIE_1.search(c)
        ]
    vues = [sorted(v) for v in vues]
    if any({"HIGH", "CRITICAL"} <= set(v) for v in vues):
        return
    raise AssertionError(message(
        en=f"The blocking Trivy scan must target HIGH and CRITICAL (`severity: HIGH,CRITICAL`). Seen: {vues}",
        fr=f"Le scan Trivy bloquant doit viser HIGH et CRITICAL (`severity: HIGH,CRITICAL`). Vu : {vues}",
    ))


CONNEXION_GHCR = (r"\b(docker|podman)\s+login\b.*\bghcr\.io\b"
                  r"|^uses: (docker/login-action|redhat-actions/podman-login)@\S+ registry: ['\"]?ghcr\.io\b")


def test_la_publication_se_connecte_au_registre_avant_de_pousser():
    job = _job("publier")
    gestes = _gestes(_etapes(job), _workflow().get("env"), job.get("env"))
    connexion = _premier(gestes, CONNEXION_GHCR)
    push = _premier(gestes, r"\b(docker|podman)\s+push\b")
    assert connexion is not None and push is not None and connexion < push, message(
        en="`publier` must log in to ghcr.io BEFORE pushing: `docker login ghcr.io`, `podman login ghcr.io`, "
        "or docker/login-action or redhat-actions/podman-login with `registry: ghcr.io`.",
        fr="`publier` doit se connecter à ghcr.io AVANT de pousser : `docker login ghcr.io`, `podman login ghcr.io`, "
        "ou docker/login-action ou redhat-actions/podman-login avec `registry: ghcr.io`.",
    )


def _destination_du_push(commande):
    """Image envoyée par `docker push` ou `podman push` : leur dernier argument hors option.

    `docker push IMAGE` n'en a qu'un. `podman push SOURCE [DESTINATION]` envoie vers
    le second s'il existe. Prendre le dernier évite aussi la valeur d'une option
    (`--platform linux/amd64`), qui la précède toujours.

    La lecture s'arrête au premier opérateur du shell (`||`, `|`, `>`…) : ce qui
    suit n'est plus un argument du push. Le chiffre d'une redirection (`2>&1`)
    est écarté lui aussi.
    """
    lexeur = shlex.shlex(commande, posix=True, punctuation_chars=True)
    lexeur.whitespace_split = True
    try:
        mots = list(lexeur)
    except ValueError:
        return ""
    for rang, (avant, mot) in enumerate(pairwise(mots)):
        if avant in ("docker", "podman") and mot == "push":
            arguments = []
            for arg in mots[rang + 2:]:
                if set(arg) <= set(lexeur.punctuation_chars):
                    if arguments and arguments[-1].isdigit():
                        arguments.pop()
                    break
                arguments.append(arg)
            positionnels = [a for a in arguments if not a.startswith("-")]
            return positionnels[-1] if positionnels else ""
    return ""


def _registre_du_push(commande):
    """Registre de l'image poussée : ce qui précède le premier `/` de la référence.

    Une image `evil.example/ghcr.io/x` contient `ghcr.io/` mais part vers
    evil.example : seul le début de la référence nomme le registre. Le préfixe
    de transport de podman (`docker://`) est retiré.
    """
    image = _destination_du_push(commande).removeprefix("docker://")
    return image.split("/", 1)[0] if "/" in image else ""


def test_l_image_part_vers_ghcr():
    config = _workflow()
    job = _job("publier")
    pousses = [
        _developper(str(e.get("run", "")), config.get("env"), job.get("env"), e.get("env"))
        for e in _etapes(job) if _pousse(e)
    ]
    cibles = [c for p in pousses for c in _commandes(p) if re.search(r"\b(docker|podman)\s+push\b", c)]
    assert cibles and all(_registre_du_push(c) == "ghcr.io" for c in cibles), message(
        en=f"The image must be pushed to `ghcr.io`. Push commands seen: {cibles}",
        fr=f"L'image doit être poussée vers `ghcr.io`. Commandes de push vues : {cibles}",
    )


def test_l_image_poussee_est_signee():
    etapes = _etapes(_job("publier"))
    push = _rang(etapes, _pousse)
    signe = _rang(etapes, _signe)
    assert signe is not None and push is not None and push < signe, message(
        en="`publier` must run `cosign sign` once the image is pushed.",
        fr="`publier` doit lancer `cosign sign` une fois l'image poussée.",
    )


def _commits_des_tags(depot):
    """SHA des commits pointés par les tags de github.com/<depot>."""
    resultat = subprocess.run(
        ["git", "ls-remote", "--tags", f"https://github.com/{depot}"],
        capture_output=True, text=True, check=False, timeout=60,
        env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin"},
    )
    assert resultat.returncode == 0, message(
        en=f"git ls-remote cannot read the tags of {depot}: {resultat.stderr.strip()}",
        fr=f"git ls-remote ne lit pas les tags de {depot} : {resultat.stderr.strip()}",
    )
    refs = {
        ligne.split("\t")[1]: ligne.split("\t")[0]
        for ligne in resultat.stdout.splitlines() if "\t" in ligne
    }
    commits = set()
    for ref, sha in refs.items():
        if ref.endswith("^{}"):
            commits.add(sha)
        elif ref + "^{}" not in refs:
            commits.add(sha)  # tag léger : il pointe directement le commit
    objets = {sha for ref, sha in refs.items() if not ref.endswith("^{}") and ref + "^{}" in refs}
    return commits, objets


def test_chaque_action_est_epinglee_sur_le_commit_d_un_tag():
    uses = [
        str(e["uses"])
        for job in (_workflow().get("jobs") or {}).values() if isinstance(job, dict)
        for e in _etapes(job) if e.get("uses")
    ]
    assert uses, message(en="No `uses:` in the workflow.", fr="Aucun `uses:` dans le workflow.")
    for ref in uses:
        action, _, sha = ref.partition("@")
        assert re.fullmatch(r"[0-9a-f]{40}", sha), message(
            en=f"{ref}: pin the action on a 40 character SHA, a tag can move.",
            fr=f"{ref} : épinglez l'action sur un SHA de 40 caractères, un tag peut bouger.",
        )
        depot = "/".join(action.split("/")[:2])
        commits, objets = _commits_des_tags(depot)
        assert sha not in objets, message(
            en=f"{ref}: this is the SHA of the tag object, not of its commit. "
            "Ask git ls-remote for the line that ends with ^{}.",
            fr=f"{ref} : c'est le SHA de l'objet tag, pas celui de son commit. "
            "Demandez à git ls-remote la ligne qui finit par ^{}.",
        )
        assert sha in commits, message(
            en=f"{ref}: no tag of {depot} points to this commit.",
            fr=f"{ref} : aucun tag de {depot} ne pointe sur ce commit.",
        )


# --- GitLab CI -------------------------------------------------------------------


def _herite_du_defaut(job):
    herite = (job.get("inherit") or {}).get("default", True)
    return "before_script" in herite if isinstance(herite, list) else herite is not False


def _jobs_gitlab():
    """Les jobs, chacun avec le `before_script:` qu'il joue : le sien, sinon celui de `default:` ou de la racine."""
    donnees = _yaml(GITLAB_CI)
    defaut = (donnees.get("default") or {}).get("before_script", donnees.get("before_script"))
    jobs = {}
    for nom, job in donnees.items():
        if nom in GITLAB_RESERVES or nom == "before_script" or nom.startswith(".") or not isinstance(job, dict):
            continue
        if "before_script" not in job and defaut and _herite_du_defaut(job):
            job = {**job, "before_script": defaut}
        jobs[nom] = job
    return donnees, jobs


def _job_du_stage(jobs, stage):
    trouves = [nom for nom, job in jobs.items() if job.get("stage") == stage]
    assert len(trouves) == 1, message(
        en=f"Stage `{stage}` must have exactly one job. Seen: {trouves}",
        fr=f"Le stage `{stage}` doit avoir exactement un job. Vu : {trouves}",
    )
    return trouves[0]


def test_gitlab_cinq_stages_dans_l_ordre():
    donnees, _ = _jobs_gitlab()
    assert donnees.get("stages") == STAGES, message(
        en=f"`stages:` must be {STAGES}, in this order. Seen: {donnees.get('stages')!r}",
        fr=f"`stages:` doit valoir {STAGES}, dans cet ordre. Vu : {donnees.get('stages')!r}",
    )


def test_gitlab_chaque_job_attend_le_precedent():
    _, jobs = _jobs_gitlab()
    for precedent, stage in pairwise(STAGES):
        nom = _job_du_stage(jobs, stage)
        attendu = _job_du_stage(jobs, precedent)
        besoins = [b["job"] if isinstance(b, dict) else b for b in (jobs[nom].get("needs") or [])]
        assert besoins == [attendu], message(
            en=f"`{nom}` must only wait for `{attendu}` (`needs: [{attendu}]`). Seen: {besoins}",
            fr=f"`{nom}` ne doit attendre que `{attendu}` (`needs: [{attendu}]`). Vu : {besoins}",
        )


def test_gitlab_le_controle_genere_le_contexte_de_la_recette():
    _, jobs = _jobs_gitlab()
    nom = _job_du_stage(jobs, "controle")
    script = _script(jobs[nom])
    assert re.search(r"\bansible-builder\s+create\b", script), message(
        en=f"`{nom}` must run `ansible-builder create` on the recipe. Seen: {script!r}",
        fr=f"`{nom}` doit lancer `ansible-builder create` sur la recette. Vu : {script!r}",
    )


def test_gitlab_le_scan_bloque():
    _, jobs = _jobs_gitlab()
    nom = _job_du_stage(jobs, "scan")
    script = _script(jobs[nom])
    assert "trivy" in script and CODE_SORTIE_1.search(script), message(
        en=f"`{nom}` must run Trivy with `--exit-code 1`. Seen: {script!r}",
        fr=f"`{nom}` doit lancer Trivy avec `--exit-code 1`. Vu : {script!r}",
    )


REGLE_TAG = re.compile(r"\$CI_COMMIT_TAG(\s*!=\s*null|\s*=~\s*/.+/)?")


def test_gitlab_push_et_signature_seulement_sur_un_tag():
    """Toutes les règles portent sur le tag : une seconde règle `when: always` relancerait le job partout."""
    _, jobs = _jobs_gitlab()
    for stage in ("push", "sign"):
        nom = _job_du_stage(jobs, stage)
        regles = jobs[nom].get("rules") or []
        sur_un_tag = [
            r for r in regles
            if isinstance(r, dict) and REGLE_TAG.fullmatch(str(r.get("if", "")).strip())
            and r.get("when", "on_success") != "never"
        ]
        assert regles and len(sur_un_tag) == len(regles), message(
            en=f"`{nom}` must only run for a tag: every rule must be `- if: $CI_COMMIT_TAG`. Seen: {regles!r}",
            fr=f"`{nom}` ne doit tourner que pour un tag : chaque règle doit être `- if: $CI_COMMIT_TAG`. "
            f"Vu : {regles!r}",
        )


def _script(job):
    """`before_script:` puis `script:`, dans l'ordre où le job les joue."""
    lignes = []
    for cle in ("before_script", "script"):
        bloc = job.get(cle) or []
        lignes += [str(ligne) for ligne in (bloc if isinstance(bloc, list) else [bloc])]
    return "\n".join(lignes)


def _artefacts(job):
    chemins = ((job.get("artifacts") or {}).get("paths")) or []
    return {str(c).rstrip("/") for c in chemins}


def test_gitlab_le_build_construit_et_archive_l_image():
    """Chaque job tourne dans son propre conteneur : l'image ne survit qu'en artefact."""
    _, jobs = _jobs_gitlab()
    job = jobs[_job_du_stage(jobs, "build")]
    script = _script(job)
    assert re.search(r"\b(docker|podman|buildah)\s+(build|bud)\b|\bansible-builder\s+build\b", script), message(
        en=f"The `build` job must build the image. Seen: {script!r}",
        fr=f"Le job du stage `build` doit construire l'image. Vu : {script!r}",
    )
    assert re.search(r"\b(docker|podman)\s+save\b", script) and _artefacts(job), message(
        en="The image built in `build` does not exist in the next job: save it as an archive "
        "(`podman save -o ee.tar …`) and declare it in `artifacts: paths:`.",
        fr="L'image construite dans `build` n'existe plus dans le job suivant : enregistrez-la "
        "en archive (`podman save -o ee.tar …`) et déclarez-la dans `artifacts: paths:`.",
    )


def test_gitlab_l_archive_passe_du_build_au_push():
    _, jobs = _jobs_gitlab()
    build, scan, push = (jobs[_job_du_stage(jobs, s)] for s in ("build", "scan", "push"))
    archives = _artefacts(build)
    assert "--input" in _script(scan) and any(a in _script(scan) for a in archives), message(
        en=f"The scan must read the archive of `build` (`trivy image --input …`). Archives: {sorted(archives)}",
        fr=f"Le scan doit lire l'archive du `build` (`trivy image --input …`). Archives : {sorted(archives)}",
    )
    assert archives & _artefacts(scan), message(
        en="`push` only waits for the scan job: the scan must declare the archive again in "
        "`artifacts: paths:`, otherwise `push` does not receive it.",
        fr="`push` n'attend que le job de scan : le scan doit redéclarer l'archive dans "
        "`artifacts: paths:`, sinon `push` ne la reçoit pas.",
    )
    lignes = _commandes(_script(push))
    charge = _premier(lignes, r"\b(docker|podman)\s+load\b")
    pousse = _premier(lignes, r"\b(docker|podman)\s+push\b")
    assert charge is not None and pousse is not None and charge < pousse, message(
        en=f"`push` must load the archive (`podman load`), THEN push it (`podman push`). Seen: {lignes!r}",
        fr=f"`push` doit charger l'archive (`podman load`), PUIS la pousser (`podman push`). Vu : {lignes!r}",
    )


def test_gitlab_push_et_signature_se_connectent_au_registre():
    """Chaque job repart sans identifiants : celui qui pousse et celui qui signe se connectent chacun."""
    _, jobs = _jobs_gitlab()
    for stage, geste in (("push", r"\b(docker|podman)\s+push\b"), ("sign", r"\bcosign\s+sign\b")):
        nom = _job_du_stage(jobs, stage)
        lignes = _commandes(_script(jobs[nom]))
        connexion = _premier(lignes, CONNEXION.pattern)
        action = _premier(lignes, geste)
        assert connexion is not None and action is not None and connexion < action, message(
            en=f"`{nom}` must log in to the registry (`podman login`, `docker login` or `cosign login`) "
            f"before it writes there. Seen: {lignes!r}",
            fr=f"`{nom}` doit se connecter au registre (`podman login`, `docker login` ou `cosign login`) "
            f"avant d'y écrire. Vu : {lignes!r}",
        )


def test_gitlab_la_signature_demande_un_jeton_oidc():
    _, jobs = _jobs_gitlab()
    job = jobs[_job_du_stage(jobs, "sign")]
    jetons = job.get("id_tokens") or {}
    pour_sigstore = []
    for nom, jeton in jetons.items() if isinstance(jetons, dict) else []:
        aud = jeton.get("aud") if isinstance(jeton, dict) else None
        if "sigstore" in (aud if isinstance(aud, list) else [aud]):
            pour_sigstore.append(str(nom))
    assert pour_sigstore, message(
        en="Keyless signing needs an OIDC token. Under `id_tokens:`, name the token "
        f"(`SIGSTORE_ID_TOKEN:` is read by cosign), then give it `aud: sigstore`. Seen: {jetons!r}",
        fr="La signature sans clé demande un jeton OIDC. Sous `id_tokens:`, nommez le jeton "
        f"(`SIGSTORE_ID_TOKEN:`, que cosign lit), puis donnez-lui `aud: sigstore`. Vu : {jetons!r}",
    )
    script = _script(job)
    assert "cosign sign" in script, message(
        en=f"The `sign` job must run `cosign sign`. Seen: {script!r}",
        fr=f"Le job du stage `sign` doit lancer `cosign sign`. Vu : {script!r}",
    )
    lu = "SIGSTORE_ID_TOKEN" in pour_sigstore or any(
        re.search(rf"--identity-token(?:=|\s+)['\"]?\$\{{?{re.escape(nom)}\b", script) for nom in pour_sigstore
    )
    assert lu, message(
        en=f"cosign only reads the token on its own when it is named `SIGSTORE_ID_TOKEN`. Seen: {pour_sigstore}. "
        "Rename it, or pass it with `cosign sign --identity-token`.",
        fr=f"cosign ne lit le jeton tout seul que s'il s'appelle `SIGSTORE_ID_TOKEN`. Vu : {pour_sigstore}. "
        "Renommez-le, ou passez-le par `cosign sign --identity-token`.",
    )
