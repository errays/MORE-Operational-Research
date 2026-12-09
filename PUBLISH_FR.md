# Dépôt GitHub et Zenodo — protocole de publication

1. Vérifier les auteurs, leurs affiliations, les droits logiciels et données, choisir une licence de code avec l'accord des titulaires. Consulter DATA_AND_RIGHTS.md. Compléter les métadonnées CITATION.cff (modèle fourni, non actif).
2. Créer un nouveau dépôt public vide `MORE-Operational-Research` depuis https://github.com/new ; ne pas rendre le dépôt privé Scientific-Research-Lab public.
3. Après décompression, ouvrir un terminal dans le dossier contenant README.md et .github. Exécuter :

```bash
git init -b main
git add .
git status --short
git commit -m "Release candidate: MORE 3.1 computational reproducibility"
git remote add origin https://github.com/errays/MORE-Operational-Research.git
git push -u origin main
```

Utiliser l'authentification GitHub habituelle (sans jeton dans un fichier ou une commande partagée). Si le dépôt n'est pas vide, cloner d'abord et examiner les conflits plutôt que forcer un push. Vérifier la liste des fichiers avant le commit.

4. Dans Actions, vérifier le workflow MORE 3.1 reproducibility. Examiner les éventuels écarts d'environnement et ne pas masquer les échecs. Télécharger les artefacts du rapport de vérification.
5. Après validation, connecter le compte GitHub à Zenodo (https://zenodo.org/account/settings/github/) et activer uniquement ce dépôt. Créer la release `v3.1.0` sur GitHub, à partir du commit validé. Ne pas ajouter les archives privées ni les CSV exclus. GitHub archive le code de la release; Zenodo attribue un DOI une fois le dépôt traité. Guide officiel : https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/.
6. Vérifier en navigation non connectée que les fichiers publics et DOI sont accessibles. Insérer le DOI de la version, le tag, le commit et le lien du workflow dans l'article. Conserver les éditions ultérieures sous de nouveaux tags, sans modifier silencieusement cette version.

## Data and code availability (manuscrit — modèle à compléter après publication)

The source code, versioned computational environment, mathematical certificates, and scripts used to generate the reported numerical tables will be made available in the dedicated MORE research repository. The archive includes reference outputs and SHA-256 fingerprints for computational verification. The STAR98 data are retrieved from the specified Statsmodels distribution rather than independently redistributed, while the public-domain Stackloss data are included. Upon publication, the release-specific DOI and immutable Git commit identifier will be reported. The reproducibility tests do not establish causal validity or independent external replication.

Remplacer le futur par le présent et ajouter les identifiants réels seulement lorsque le dépôt public a été vérifié.
