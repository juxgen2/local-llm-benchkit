# 5. Contrat des tâches A

## 5.1 Version de fichier 1

Un paquet d’import JSON regroupe une version du benchmark et son dataset. L’interface les dissocie pour réutiliser les mêmes cas avec d’autres prompts système. Enregistrer descriptions, tags et provenance facultatifs. Importer également des lignes JSONL et des CSV UTF-8 dont les colonnes obligatoires sont id, input, expected_json. Chaque cellule expected_json contient la valeur JSON sérialisée, guillemets inclus pour une chaîne. L’assistant fournit alors les propriétés communes. Exporter le paquet complet en JSON pour un aller-retour sans perte.

- schema_version vaut 1. slug respecte [a-z0-9-] et version est un entier positif. kind vaut task. Un couple slug/version déjà importé à contenu identique est idempotent. À contenu différent, refuser avec 409 et proposer une nouvelle version.
- system_prompt et input sont des chaînes. input non vide, identifiants de cas uniques, expected obligatoire en V1. Pour une tâche ouverte en V3, la grille se substitue à la référence. Le modèle reçoit le système et l’entrée uniquement. Le texte de la consigne indique explicitement les clés et le format.
- output_format vaut text, number, boolean, json ou scores. Pour json et scores, output_schema suit JSON Schema Draft 2020-12 embarqué. Aucun chargement de référence externe. Les scores multiples sont des champs nommés d’un objet, avec échelle et contraintes par champ. Un score simple est un number.
- rules contient au moins une règle. Chaque règle possède id unique, op, pointer JSON Pointer RFC 6901 (racine = chaîne vide), weight strictement positif, required booléen et options selon op. pass_threshold appartient à [0,1]. Le même pointeur lit la valeur obtenue et la référence. Une clé absente diffère d’une clé présente de valeur null.
- Import transactionnel limité par défaut à 10 Mio et 10 000 cas. Contrôler types, règles, poids, pointeurs sur les attendus, schéma et bornes avant publication. Aucune insertion partielle. Pour chaque erreur donner numéro de ligne ou chemin JSON et cause. Interdire les valeurs non finies et les clés dupliquées. Détecter un doublon de contenu sans fusionner des cas volontairement répétés.
- Un brouillon est éditable. Toute modification d’un élément publié produit une nouvelle version. SHA-256 du JSON canonique UTF-8, clés triées, séparateurs compacts, sans NaN, ordre des cas conservé. Figer aussi la version du moteur de notation.

Exemple autonome complet à importer :

```json
{
  "schema_version": 1,
  "slug": "addition",
  "version": 1,
  "kind": "task",
  "system_prompt": "Réponds uniquement par le résultat numérique.",
  "output_format": "number",
  "pass_threshold": 1,
  "rules": [
    {"id":"somme","op":"abs_tol","pointer":"","weight":1,"required":true,"tolerance":0}
  ],
  "cases": [
    {"id":"01","input":"47 + 18","expected":65},
    {"id":"02","input":"-5 + 2","expected":-3}
  ]
}
```

## 5.2 Algorithme V1

1. Conserver la sortie finale intacte. Pour text prendre le texte tel quel. Pour les autres formats, parser une unique valeur JSON stricte. Refuser commentaire, bloc Markdown, explication périphérique et conversion de chaîne en nombre. Un booléen n’est pas un nombre. Valider le type et le schéma avant toute comparaison. Format invalide = score 0, échec et motif détaillé.
2. Chaque règle produit 0 ou 1. exact compare types et valeurs, ordre des clés ignoré, ordre des listes conservé. normalized applique Unicode NFC, casefold, retrait des blancs extérieurs et compression des espaces. abs_tol valide une distance absolue inférieure ou égale à tolerance, positive ou nulle, calcul décimal. between vérifie les bornes min et max incluses. contains_all exige chaque fragment d’une liste de chaînes attendue dans le texte obtenu. regex applique un motif fourni dans la règle sur le texte complet avec moteur et durée limités. Aucun eval.
3. Score de cas = somme des poids des règles réussies divisée par somme de tous les poids. Réussite = sortie valide ET toutes les règles required satisfaites ET score au moins égal au seuil. Ne jamais arrondir avant décision. Afficher les résultats par règle, leur poids, valeur attendue, valeur reçue et raison. Toute erreur interne d’évaluateur est une erreur technique distincte.
4. Enregistrer la version de l’évaluateur. Autoriser une nouvelle notation des mêmes réponses sans réinterroger les modèles. Créer une évaluation liée distincte sans écraser l’ancienne. Changer les entrées ou le système requiert une nouvelle inférence.

**Exemple chiffré.** Deux notes tolérées à ±1, poids 4 chacune, plus un statut exact obligatoire de poids 2. Au seuil de 80 %, deux notes correctes et un statut faux donnent 8/10 et un échec. Une note hors tolérance avec le reste correct donne 6/10 et un échec. Les trois bonnes valeurs donnent 10/10 et une réussite.

## 5.3 Extensions

Similarité sémantique avec modèle d’embedding et seuil versionnés, note humaine, juge LLM indépendant et assertions de confiance isolées. Les activer séparément. Éviter la similarité seule pour les dates, montants et identifiants. Les imports de données ne peuvent jamais déclarer une commande exécutable. Les validations personnalisées sont installées par le propriétaire dans une image de test.

# 6. Mesures et comparaison

## 6.1 Indicateurs par cible

| Mesure | Définition |
|---|---|
| Couverture | évalués / planifiés. Une sortie invalide reste évaluée. |
| Réussite de bout en bout | réussis / planifiés. Indiquer « provisoire » avant clôture. Les campagnes annulées restent hors classement. |
| Qualité conditionnelle | réussis / évalués. Afficher toujours les deux effectifs et les erreurs techniques. |
| Score moyen | moyenne des scores des cas évalués, exprimée en %. Les échecs de format valent zéro. |
| Temps utilisateur | durée monotone de l’envoi à la réception complète. Pour un agent, de son démarrage à sa fin, outils inclus. |
| Temps campagne | fin moins départ, dont file et préparation. Ne pas additionner des tâches simultanées pour le mesurer. |
| Débit de génération | médiane des tokens/s fournis par le serveur, avec effectif documenté. Ne pas diviser la sortie par le temps total pour reproduire ce débit. |
| TTFT | temps serveur avant premier token. Afficher la source et l’unité. Le chargement peut être inclus dans d’autres durées. |
| Tokens par réussite | somme des entrées + sorties de toutes les tentatives mesurées / réussites. Montrer aussi les sorties seules. |
| Secondes par réussite | somme des temps actifs des tentatives y compris les échecs / réussites. Hors file, préchauffage et notation externe. |
| Fiabilité | taux d’erreur technique, d’échec format, de première réussite, de relance et de désaccord entre répétitions. |

Dénominateur nul = non disponible. Token manquant sur une tentative = coût complet inconnu, afficher couverture des compteurs. P50 par médiane et P95 par rang plafond de 0,95 × n, avertissement si n < 20. Détailler latences des réponses terminées et timeouts à part. Garder millisecondes et nombres bruts, arrondir seulement à l’écran. Les tokeniseurs pouvant différer, privilégier les secondes par réussite pour comparer deux familles.

**Oracle d’agrégation.** Sur 4 essais prévus, 2 réussites à 1, un échec à 0,6 et un timeout donnent couverture 75 %, réussite globale 50 %, réussite conditionnelle 66,67 %, score moyen 86,67 %. Durées 2, 4, 6, 8 s, sans reprise, donnent 10 s par réussite. Le timeout ne devient pas une réponse fausse dans la moyenne conditionnelle.

## 6.2 Lecture des résultats

- Tableau par cible et détail par cas. Afficher machine, serveur, modèle, format, quantification, profil, taille de contexte, date, charge, versions et indicateurs. Filtres « un seul modèle échoue », « tous échouent », « JSON invalide » et « écart de durée ». Colonnes triables et export de la sélection.
- Comparaison stricte sur mêmes cas, versions, évaluateurs, politiques de reprise, budgets et conditions de charge. Expliciter l’axe qui varie. Pour comparer le matériel fixer le modèle et les paramètres. Pour comparer la quantification fixer machine, famille et tâches. Pour comparer les agents figer les outils et le dépôt. Sinon afficher les différences et ne pas attribuer causalement un gain au modèle.
- Par défaut critère d’éligibilité configurable de réussite globale, puis classement croissant en secondes par réussite. Afficher aussi meilleur taux brut et candidats non dominés en qualité/temps. Ne pas fusionner des échelles de tâches incompatibles.
- V3 facultative : qualité Q = 100 × réussis / prévus. Efficacité E = 100 × min(1, temps de référence fixé / secondes par réussite). Score de profil = w × Q + (1 − w) × E. Figer référence positive et poids w avant départ. Aucune note composite si données insuffisantes ou zéro réussite. Afficher Q, E et les valeurs brutes. Profils initiaux modifiables : coding 0,85, scoring 0,60, agent 0,70, créativité 0,90.
- Fournir résultats appariés par cas, égalités et écarts sur cas communs avec effectif. Signaler les données manquantes et l’écart de couverture. Répétitions groupées par cas pour les intervalles via bootstrap en V3. Pas de conclusion de supériorité sur trois exemples.
