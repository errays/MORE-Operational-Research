# Guide scientifique et utilisateur — MORE Studio 3.0

Version expérimentale. Mesurer, diagnostiquer et optimiser des systèmes définis par l'utilisateur, sans imposer de budget financier. Les exemples 10 à 18 sont pédagogiques ; aucune donnée clinique ni résultat Arena réel n'est prétendu.

## 1 — Démarrage

1. Décompresser l'archive. Ouvrir `web/MORE_Studio_3.0.html` avec Chrome/Edge ou `START_WINDOWS.bat` sous Windows. L'application fonctionne hors ligne.
2. Choisir **Modules avancés 3.0**, puis un exemple. L'éditeur affiche le modèle JSON ; modifier les paramètres. Cliquer **Exécuter le module**. Le calcul s'effectue dans un Worker, annulable.
3. Lire le statut, les indicateurs, la décision, la politique ou le front. Exporter le modèle et le résultat JSON. Vérifier la faisabilité et les hypothèses physiques avant utilisation réelle.
4. Les onglets LP/MILP et DEA/industrie conservent les modèles antérieurs. Consulter `GUIDE_2.5_FR.md`.

## 2 — Exemples corrigés

| Fichier | Cas | Résultat de référence de cette version |
|---|---|---|
| 10_nlp | Rosenbrock continu sous x+y<=2,5 | Go/JS : f≈0,00027375 ; SciPy SLSQP : f≈2,02e-11 ; optimum analytique f=0 en (1,1). |
| 11_pareto | Minimiser objectif 1 et maximiser objectif 2 | A, B, C non dominés ; B est non supporté par une somme pondérée positive. |
| 12_pareto_lp | Maximiser x et y dans un polytope | (2,5), (3,4), (5,0) ; deux segments continus. |
| 13_stochastic | Management sur trois étapes, état observé | Q=3,4 ; V=6 ; politique initiale flexible. |
| 14_dynamic | Maintenance : conserver ou remplacer | Q=3 ; V=7 ; remplacer dès la première période. |
| 15_fuzzy | Production sous ressources floues | α=.5, λ*=.681818 ; x≈(6,363636,0). |
| 16_simulation | File M/M/c, débit 8/h, service 5/h | 3 serveurs retenus, gain d'utilité hors entraînement .08256. |
| 17_arena | Exemple de structure CSV équilibrée | B retenu. Fixture synthétique, pas d'exécution Arena. |
| 18_certificate | LP rationnel, primal et dual fournis | x=(2,2), y=(2,1,0), valeur 10, écart exact 0. |

## 3 — Définir un problème non linéaire continu

Modèle `mode: nlp`. `bounds` donne les bornes de chaque variable (réelles, finies, même négatives). `baseline` est le vecteur observé/admissible. `objectives` contient pour chaque critère son sens `min` ou `max`, deux ancrages `lower`, `upper`, le poids positif et `expr`. Le moteur maximise la somme pondérée des utilités normalisées. `constraints` contient `expr`, `sense` (`le`, `ge`, `eq`), `rhs` et une `scale` positive exprimant l'échelle de violation. `nonDegradation:true` impose que chaque critère ne se détériore pas par rapport à la baseline. Par défaut cette option est false dans ce module (les compromis sont permis).

Les expressions sont des arbres JSON : `["x",0]` = première variable ; `["pow",["x",0],2]` = son carré ; `["add",["x",0],["x",1]]` = somme. Opérateurs binaires : add, sub, mul, div, pow, min, max. Unaires : neg, abs, sqrt, exp, log, sin, cos (radians). Pas d'eval ni de code arbitraire. Limites : 16 variables/objectifs, 100 contraintes, 40 départs et 1 000 itérations par phase. Les valeurs non finies sont exclues. Résultat `feasible_heuristic` : meilleur candidat respectant la tolérance de violation mise à l'échelle (1e-7), pas preuve d'optimalité locale ou globale. Si la baseline est la seule solution trouvée, le résultat peut ne présenter aucune amélioration. La référence indépendante Python/SLSQP offre une seconde recherche locale. Ancrages explicites à justifier : un score proche de 1 ne prouve pas que le coût brut est presque optimal.

## 4 — Pareto

`mode: pareto` : fournir `senses` et un tableau `candidates`, chaque ligne contenant `id` et `values` (2–16 objectifs). Les candidats doivent déjà être réalisables, leurs mesures comparables ; toutes les solutions non dominées sont retournées, y compris les ex aequo. Maximum 5 000 candidats. Aucun budget obligatoire. `mode: pareto_lp` : fournir A, b, deux vecteurs de coefficients `objectives` et `senses`, variables non négatives, bornes via les contraintes. Les segments entre les sommets adjacents constituent le front linéaire reconstruit à tolérance numérique. Pour un problème non convexe continu général, il n'existe pas ici de garantie d'exhaustivité ; utiliser une discrétisation justifiée et annoncer qu'elle est approximative.

## 5 — Stochastique multiétape et dynamique

`stages` : tableau d'objets, un par période. Les clés sont les états observables. Pour chaque état, indiquer `baseline` (action de référence) et `actions`. Chaque action a un `id`, un `reward` scalaire orienté vers la maximisation (une pénalité peut représenter un coût), et `next`: tableau de `{state,p}`. Les probabilités doivent sommer à 1. `initial` donne l'état initial ; `terminal` donne la valeur finale par état. `discount` entre 0 et 1 ; `risk: expected` ou `worst` (pire successeur de probabilité positive, imbriqué à chaque étape). Le moteur renvoie une politique par état et période et les gains relativement à la politique de référence. Les décisions ne peuvent utiliser que l'état déjà observé. Pour `dynamic`, chaque transition positive est déterministe. Les ressources restantes peuvent faire partie de l'état. Les états doivent contenir suffisamment d'information pour représenter les dépendances historiques : cette hypothèse n'est pas inférée par le logiciel. Horizon ≤100, au plus 10 000 états-périodes et 1 000 actions par état. Aucun solveur de scénarios continus ou POMDP.

## 6 — Flou

`mode: fuzzy` : variables non négatives, contraintes linéaires `{coef,rhs}` où RHS est soit un scalaire, soit [l,m,u] triangulaire. Avec α, coupe [l+α(m-l),u-α(u-m)]. Pour `<=`, côté pessimiste = borne basse, optimiste = borne haute. Les objectifs `goals` ont `coef`, `sense`, `bad`, `good`. Maximiser λ, le degré commun de satisfaction, avec 0<=λ<=1. Baseline fournie, contraintes de coupe et seuils bad respectés. λ est une satisfaction, non une probabilité. Modifier alpha dans l'exemple 15 et comparer les résultats. Ne pas mélanger incertitude floue et probabilités sans modèle supplémentaire.

## 7 — Simulation-optimisation et échange avec Arena

### Simulation intégrée (sans Arena)

`mode: simulation` : taux d'arrivée, taux de service, nombres de serveurs entiers candidats, nombre d'arrivées mesurées, période de chauffe en arrivées, nombre de réplications. Les candidats doivent être stables (λ<cμ). Chaque événement est simulé en FCFS avec arrivées et services exponentiels. Les deux critères du modèle sont temps d'attente moyen et nombre de serveurs. Le moteur compare les candidats sur les réplications train, puis estime le gain du candidat retenu contre la baseline sur des réplications validation séparées. Des graines communes sont utilisées entre alternatives, afin de comparer par paires. Les intervalles normaux sont approximatifs ; leur validité suppose des réplications indépendantes et une variance estimable. Les graines distinctes du PRNG ne constituent pas une preuve d'indépendance statistique. Les ancrages d'utilité sont des références, pas des contraintes du simulateur.

### Avec Rockwell Arena (procédure manuelle, logiciel externe non fourni)

1. Construire un modèle Create → Process (Seize Delay Release) → Dispose. Ressource `Serveur`, capacité 2, 3, 4, 5. Pour reproduire l'exemple, moyenne interarrivée 1/8 heure, service 1/5 heure, discipline FCFS. Utiliser la même convention de chauffe et de mesure que MORE si l'on veut comparer directement. Un modèle Arena par temps fixe n'est pas exactement le même horizon en nombre de clients.
2. Exécuter les réplications dans Arena, en fixant les graines/flux aléatoires par paire de scénarios et des ensembles disjoints pour sélection et validation. Enregistrer les mesures par réplication (pas uniquement les moyennes agrégées). Consultez le rapport et les outils d'analyse disponibles dans votre version d'Arena.
3. Mettre les résultats dans un CSV UTF-8 avec en-tête `id,split,rep,value1,value2`. `id` = alternative, `split` = train ou validation, `rep` = identifiant de réplication. `value1` = attente moyenne en heures, `value2` = nombre de serveurs. Chaque alternative doit avoir les mêmes identifiants de réplication dans chaque groupe, sans doublons ; les identifiants train et validation sont disjoints. Pour d'autres critères, ajouter value3... et configurer les objectifs dans le JSON. Ne pas prétendre que deux réplications sont appariées simplement en renommant leurs identifiants : les graines/conditions doivent correspondre.
4. Dans MORE, charger exemple 17, régler `baseline`, les objectifs et les poids, puis importer le CSV de vos réplications. Cliquer Exécuter. Les données ne quittent pas le navigateur.
5. Le choix est fondé uniquement sur train. Ne pas resélectionner après inspection de validation ; collecter un nouveau jeu de validation si nécessaire. Le fichier fourni `arena_synthetic.csv` montre le format, ce n'est pas une sortie Arena réelle. L'automatisation COM, la création de .doe et les exécutions Arena n'ont pas été réalisées. Le portage d'un modèle Arena particulier nécessite sa version, ses paramètres et ses rapports.

## 8 — Certification exacte LP

Pour max c^T x, Ax<=b, x>=0, fournir le candidat primal x et le candidat dual y>=0. Si A^T y>=c et c^T x=b^T y, la dualité faible prouve l'optimalité des deux. Le vérificateur utilise des rationnels exacts Go `big.Rat` / JS `BigInt` / Python `Fraction`, pas une tolérance flottante. Utiliser des chaînes JSON pour chaque coefficient, ex. `"1/3"`, `"0.000001"`. Exemple 18 : 10/1 des deux côtés. Le module ne certifie pas un LP sans témoins valides ; il refuse les témoins incorrects. Pour générer indépendamment des témoins, installer SciPy et exécuter `python reference_python/advanced_reference.py advanced_examples/18_certificate.json`. Sauver l'objet `witness` comme JSON et soumettre au vérificateur natif. HiGHS fournit des candidats numériques, une reconstruction rationnelle est tentée, puis vérifiée exactement. Un échec de reconstruction est « non certifié », pas un faux certificat. Cette preuve ne porte ni sur tous les nœuds MILP de MORE 2.5, ni sur NLP, simulation ou DP.

## 9 — Commandes et reproduction

Windows PowerShell (depuis la racine) :

```powershell
.\bin\more-windows-amd64.exe .\advanced_examples\13_stochastic.json --out .\resultat.json
node source/cli.js advanced_examples/15_fuzzy.json resultat_flou.json
```

Compiler : `go build -o MORE.exe source/main.go`. Recréer l'interface : `python source/build.py`. Les tests de référence demandent numpy, scipy, Go et Node (le script avancé pointe sur Linux, adapter le chemin ailleurs). Lancer `python source/verify_advanced.py`. Le script `source/verify_integration.py` vérifie la non-régression v2.5. Le script navigateur requiert Playwright et Chromium. Voir README.md et results/advanced/validation.json. Les exécutables Windows/macOS sont cross-compilés mais non testés localement sur ces plateformes.
