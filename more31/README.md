# MORE 3.1 — Consolidation scientifique (extension de recherche)

Cette archive ne remplace pas MORE Studio 3.0 : elle contient un noyau théorique harmonisé, un vérificateur autonome et deux études observationnelles externes. Aucun code Go/JavaScript original n'a été modifié. Le protocole avancé 3.0 a été réexécuté dans une copie séparée. Aucun déploiement public ni validation par un tiers humain.

## Reproduire

Python 3, numpy, scipy, pandas, statsmodels. Depuis la racine :

```bash
python -m pip install -r requirements.txt
python source/run_certification.py
python source/test_bounds.py
python source/empirical.py
python source/balanced_empirical.py
python source/certify.py results/certificates/milp_00.json
python source/certify.py results/certificates/qp_00.json
python source/bounds.py data/bounds_example.json
```

Pour vérifier aussi les témoins LP dans le logiciel original, passer le chemin vers le dossier MORE 3.0 en argument de `run_certification.py` (exécutable Linux et Node nécessaires). Les 26 vérifications de ce type ont été exécutées dans l'environnement de préparation. Le vérificateur `certify.py` et `bounds.py` ne nécessitent aucune dépendance externe.

Les résultats se trouvent dans `results/`. Les fichiers JSON de certificats contiennent intégralement les modèles et les témoins; le vérificateur reconstruit les sous-problèmes, vérifie la couverture exhaustive des affectations et recalcule l'objectif, sans utiliser HiGHS. Pour le QP, les témoins exacts proviennent de problèmes construits à solution connue, et SLSQP est un comparateur numérique séparé. Le générateur LP utilise HiGHS pour reconstruire les rationnels; une reconstruction invalide est rejetée et n'est pas une preuve d'infaisabilité. Les modèles MILP testés n'ont que 3 ou 4 binaires; plafond de vérification 12, sans garantie de temps raisonnable. Pas de certification d'un NLP non convexe ni de tous les nœuds du moteur natif.

## Noyau scientifique

`Methodology_MORE_3.1.tex` : document LaTeX autonome, propositions, preuves, hypothèses, portée, bibliographie vérifiée. Fixer l'utilité, les préférences, l'information et l'ancrage avant les comparaisons. La récupération est conditionnelle aux ensembles emboîtés et ne mesure pas un effet causal. Les indices dépendant d'un dénominateur nul sont indéfinis. Le vérificateur d'intervalles accepte des bornes garanties fournies par un solveur ou un raisonnement; il ne transforme pas une heuristique en preuve.

## Validation empirique externe

Les données réelles sont chargées depuis statsmodels 0.14.6, sans modifier les valeurs numériques originales; les identifiants séquentiels ajoutés ne sont pas des identités officielles. Sources:
- STAR98 : https://www.statsmodels.org/stable/datasets/generated/star98.html ; résultats STAR 1998, 303 observations de Californie. Source indiquée dans statsmodels : Jeff Gill, *Generalized Linear Models: A Unified Approach*. Les fichiers bruts et dérivés sont distincts.
- Stackloss : https://www.statsmodels.org/stable/datasets/generated/stackloss.html ; Brownlee (1965), *Statistical Theory and Methodology in Science and Engineering*, 2nd ed., 21 jours de mesures d'une installation chimique.
- Le téléchargement direct de l'autre corpus envisagé (UCI Garment Employees, DOI 10.24432/C51S6D) a échoué; ce corpus n'a pas été analysé.

STAR98: Q = NABOVE/(NABOVE+NBELOW). Les deux limites de référence sont 1/PTRATIO et PERSPENK. Appariement sur LOWINC ±10 points de pourcentage (sensibilité ±5/20). Augmenter chaque limite de 20% élargit hypothétiquement le catalogue. Les 5 plis aléatoires sont fixés par seed 3101; la ligne évaluée n'entre dans aucun de ses deux catalogues. Les 20 partitions équilibrées (101/101/101) sont une analyse de sensibilité, pas 20 jeux indépendants. Pas d'inférence causale, pas de recommandation de dépenses/embauches, pas de comparaison de qualité des établissements sans ajustement complet du contexte. Le maximum de pairs est sensible à la taille de catalogue et au support. Aucun ajustement sur les groupes démographiques n'a été réalisé. Les valeurs observées excédant la référence et les cas sans support sont signalés, sans score forcé.

Stackloss: minimiser la variable STACKLOSS (échelle originale) parmi les jours observés à débit AIRFLOW au moins égal, température pas plus basse et concentration d'acide à ±2. Les restrictions sont relâchées de 2 unités de température et ±4 de concentration. C'est une expérience sur le support des références, pas une validation de sécurité ni une recommandation physique. Utilité 50-loss, ancrage fixé pour l'exemple, pas une norme. Leave-one-out et séparation chronologique jours 1–14 / 15–21. Le test temporel est négatif et doit rester visible.

## Conclusion

Tests computationnels favorables pour les familles couvertes. Validité externe observationnelle partielle et faible dans certains cas. L'identification causale d'interventions et une réplication par des chercheurs indépendants restent nécessaires. Les comparaisons avec la littérature ne forment pas une revue systématique. Ne pas revendiquer l'optimalité universelle, la nouveauté mondiale, ni une validation clinique.
