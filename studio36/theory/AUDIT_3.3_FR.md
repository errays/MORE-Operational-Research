# MORE 3.3 — Audit critique simulant une recherche indépendante

## Périmètre
Audit effectué par l'assistant, non par des chercheurs humains indépendants. Sources : archive MORE_3.2_Validation_Scientifique.zip, MORE_v3.1_GitHub_Ready.zip, données originales MORE_Healthcare_2017_2024.csv. Aucune modification de GitHub, des sources originales ou des données. Les versions 3.1 et 3.2 restent inchangées. Les expériences ci-dessous sont exploratoires et ne constituent pas une validation prospective.

## Reproduction et certification
Extraction propre de 3.2 dans replay/ : SHA256SUMS valide (11/11). Réexécution validate.py puis tables.py : trois sorties régénérées strictement identiques (validation.json, synthetic_portfolios.csv, article_tables.csv). Deuxième vérificateur écrit sans importer le vérificateur MORE : 49/49 certificats acceptés, 49/49 valeurs/statuts concordants avec certification.json, 296 feuilles MILP dont 143 Farkas, 24 QP convexes et 24 MILP optimaux, un MILP irréalisable. 49 mutations (suppression d'une feuille MILP ou multiplicateur QP négatif) rejetées. Cette vérification couvre ces documents rationnels, pas tous les solveurs ou tous les problèmes. Vérificateur de recherche pour les modèles archivés, pas validateur sécurisé de documents arbitraires.

## Théorie : audit
- Propositions de conservation, monotonie, invariance affine, non-identification par Q/V0, réduction DEA à un output, homogénéité CRS et existence de R90 sous compacité : arguments corrects sous les hypothèses déclarées. Aucune preuve de nouveauté par ces seules propriétés.
- L'ancrage, le choix de technologie, les préférences et l'information disponible doivent rester fixes pour comparer les valeurs. Une frontière empirique n'est pas un effet causal.
- Le ratio MOEI ne détermine pas la récupérabilité ; le résultat n'établit ni prédiction empirique supérieure ni utilité décisionnelle en situation réelle.
- Pour le LP de maximisation à RHS affine et ensemble dual indépendant du vecteur de ressources, le potentiel est l'infimum de fonctions affines, donc concave sur le domaine où il est fini (dualité forte). Une union de portefeuilles discrets ne conserve pas nécessairement cette propriété : par exemple V(r)=0 si r<1 et V(r)=1 si r>=1.

## Extension : bornes RCI optimales sur la relaxation par intervalles
Soient l0<=l1<=l2, u0<=u1<=u2, li<=Vi<=ui et V0<=V1<=V2. Supposons l2>u0. Alors le rapport r=(V1-V0)/(V2-V0) est borné exactement sur cet ensemble par

r_min = max(0,l1-u0)/(u2-u0)
r_max = (u1-l0)/(max(l2,u1)-l0).

Preuve : r croît avec V1, décroît avec V2 et décroît avec V0 (à V1,V2 fixes, dérivée (V1-V2)/(V2-V0)^2). Pour le minimum prendre V2=u2 et V1=max(l1,V0), puis V0=u0 ; la fonction restante est décroissante jusqu'à l1 puis nulle. Pour le maximum prendre V0=l0 et V2=max(l2,V1), puis V1=u1 ; la fonction restante est croissante jusqu'à l2 puis constante à 1. Les deux triplets sont réalisables dans la relaxation. Les bornes sont donc atteintes dans celle-ci, mais pas nécessairement dans le vrai modèle si d'autres dépendances existent. Dénominateur non garanti positif : aucune extension revendiquée ici.

Tests : 1 000 jeux d'intervalles entiers synthétiques, vérifiés par énumération rationnelle. 290 strictement resserrés ; largeur moyenne 0.4006043651 -> 0.3282988095. Ceci est une amélioration de la procédure 3.1, non une revendication de nouveauté dans toute la littérature d'analyse par intervalles.

## Empirique : réanalyse indépendante du code
Résolution BCC et CCR sous forme duale avec HiGHS-IPM, FDH par sélection directe. Les dix partitions originales sont reproduites, puis dix nouvelles partitions avec graine 887133 (toujours les mêmes 303 observations STAR98, aucune indépendance empirique nouvelle). Le plus grand écart des 90 statistiques comparées sur les partitions originales est 0.0232341 (corrélation de rang BCC, partition d'indice 2). Les erreurs MAE concordent à l'arrondi près. tie_audit.py identifie un effet de classement des gains quasi ex aequo : écart maximal des potentiels 2.05e-15, des gains 6.66e-16, Spearman brut 0.279374 vs 0.256140 ; après arrondi à 10 décimales (diagnostic exploratoire), les deux vecteurs de gains deviennent identiques et rho=0.256140. Préspécifier une règle de traitement des quasi égalités et publier l'analyse de sensibilité ; ne pas remplacer rétroactivement les tableaux 3.2.

STAR98 nouvelles partitions, cible FDH : médianes rho gain/score FDH 0.341823/0.167257, BCC 0.296600/0.046991, CCR -0.165605/0.174121. Médiane 67.5 cas communs. Cible BCC : BCC gain 0.326402 vs score 0.058119. Cible CCR : CCR gain 0.913054, identique au rho du potentiel initial (homogénéité). La cible varie selon la technologie et n'est pas un résultat après intervention.

Sur 1 010 évaluations STAR98 (10 partitions originales), CCR prédit 11 potentiels initiaux et 95 potentiels élargis au-dessus de 1 (soit une proportion supérieure à 100 %). Nouvelles partitions : 10 et 91. CCR non borné sur une proportion et des inputs intensifs est mal spécifié pour une interprétation physique ; conserver comme stress test, pas comme comparateur principal. Ne pas plafonner silencieusement. Modéliser des quantités extensives ou imposer une borne justifiée (ce qui change l'homogénéité globale).

Santé marocaine, cible FDH : les trois corrélations de récupération sont reproduites (0.186480, -0.376192, 0.243744). Cible BCC sur 13 cas communs : BCC gain rho 0.850842 vs score -0.384615. Cible CCR sur 15 cas communs : CCR gain rho 0.982143, égal au potentiel initial. Ces résultats dépendent de la cible ; les tailles de population, périodes COVID, qualité clinique, sélection des cas et provenance des données limitent l'interprétation. Pas de conclusion causale. Aucun nouveau domaine empirique ni nouvelles interventions observées. Ne pas interpréter les différences entre partitions comme tests indépendants.

## Originalité : recherche bibliographique ciblée, non exhaustive
- Nesterenko & Zelenyuk (2007), Measuring potential gains from reallocation of resources, Journal of Productivity Analysis 28, 107–116 : https://ideas.repec.org/a/kap/jproda/v28y2007i1p107-116.html
- Centralized resource allocation based on efficiency analysis for step-by-step improvement paths (2015), Omega 51, 24–28 : https://doi.org/10.1016/j.omega.2014.09.003
- Bogetoft, Ramírez-Ayerbe & Romero Morales (2024), Counterfactual analysis and target setting in benchmarking, EJOR 315(3), 1083–1095 : https://doi.org/10.1016/j.ejor.2024.01.005
- Masoumi Hazhir & Foroughi (2025), A survey on resource and fixed cost allocation research with data envelopment analysis : https://ideas.repec.org/a/eee/soceps/v101y2025ics0038012125001247.html (131 études 1993–2024 selon résumé).
- Multiparametric Linear Programming (1972), Management Science 18(7), 406–422 : https://doi.org/10.1287/mnsc.18.7.406
Ces travaux recouvrent une partie substantielle du positionnement MORE. Ne pas revendiquer la première mesure du potentiel de réallocation ou les premières trajectoires d'amélioration. Étudier l'apport spécifique du profil multidimensionnel vérifié, avec comparateurs forts et ablation des composantes. Revue ciblée à partir de résumés/pages accessibles, pas un PRISMA achevé.

## Décision simulée
Révision majeure. Accepter la cohérence des propositions sous hypothèses et la reproductibilité/certification testées. Rejeter une revendication de supériorité ou de validation universelle. Préconditionner l'étude prospective sur des interventions observées, définir une fonction de perte décisionnelle (regret, qualité, risque, coût, temps), des comparateurs compétitifs et un protocole statistique cluster/temps. Préparer une réplication humaine externe ; elle n'a pas été effectuée ici. Les données brutes ne sont pas incluses dans ce dossier d'audit. Aucune soumission ni évaluation officielle.
