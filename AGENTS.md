# ModelBench · conventions de développement

Tu construis une application locale de benchmark. Lis PROGRESS.md puis la mission demandée dans missions/. Les chapitres pertinents sont indiqués en tête de mission. Lis les paragraphes utiles sans charger toute la spécification à chaque tour. Les numéros de lots commencent à 00. Le document complet est la concaténation des sections de specs/.

- Plan prépare le lot demandé. Build le livre de bout en bout avec ses tests et sa documentation. Une mission par défaut, sauf demande explicite de poursuivre.
- Inspecte le dépôt avant modification. Préserve les travaux existants. N’installe pas d’outil global, n’exécute pas de commande destructive, ne publie rien. Isole Python dans .venv et documente les dépendances.
- Interface en français, code et identifiants en anglais. Commence par un monolithe modulaire testable. Aucun appel réseau dans les tests ordinaires. Pas de secrets, de cloud implicite ou de données utilisateur dans les exemples.
- Les fichiers examples/ et recette/ sont des données de référence. Leurs réponses ne doivent jamais entrer dans la logique du produit. Le sous-dossier recette/pagination/prive reste extérieur au dépôt fourni aux agents évalués.
- Vérifie les versions des outils. N’invente ni option CLI ni métrique. Si la documentation est inaccessible, utilise les contrats locaux et signale les validations restantes.
- Exécute les tests et le lint puis corrige les problèmes. Inscris les résultats réels, la suite et les blocages dans PROGRESS.md. Une absence de matériel ne dispense pas de tester hors ligne. Une simulation n’est pas une validation réelle.
- Ne régénère pas l’intégralité du projet entre deux missions. Si la fenêtre de contexte se remplit, enregistre le dernier test exécuté et la prochaine action avant de terminer.
