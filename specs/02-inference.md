# 3. Serveurs, modèles et profils

## 3.1 Registre

Un formulaire recueille le nom de la machine, processeur, RAM, OS, identifiant de groupe matériel, libellé du serveur, URL racine avec port et référence facultative à un secret. Le bouton Tester appelle le backend. Normaliser les URL, interdire les identifiants intégrés, fragments, chemins API en double et URL dupliquées. N’accepter que HTTP(S) sur boucle locale ou réseau privé explicitement approuvé. Résoudre et contrôler toutes les adresses à chaque connexion, refuser les redirections, les adresses de métadonnées et le changement vers une destination interdite. Ne pas injecter de proxy hérité de l’environnement.

Délai de connexion 5 s, inventaire 10 s. Actualisation manuelle ou toutes les 60 s pendant l’affichage, temporisée en cas d’échec. La désactivation conserve les résultats et les anciennes sélections, sans permettre de nouveaux départs. Un changement de machine physique demande un nouvel identifiant matériel pour protéger l’historique.

## 3.2 Adaptateur LM Studio natif

- Lire GET /api/v1/models et son tableau models. Garder les champs inconnus utiles à la compatibilité dans une copie filtrée. Seuls les objets de type llm sont éligibles au benchmark texte.
- Lire key, display_name, publisher, architecture, params_string, size_bytes, format, quantization.name et bits_per_weight, max_context_length, capabilities, variants, selected_variant, loaded_instances[].id et config si exposés. Un modèle présent sans instance chargée reste visible.
- Clé de sélection persistante par serveur, clé modèle et variante. Sans variante publiée, utiliser une empreinte stable du format et de la quantification connus. Conserver séparément l’identifiant d’instance. Deux variantes impossibles à distinguer imposent une résolution explicite.
- Après une synchronisation réussie, marquer les absents indisponibles. Ne jamais purger l’historique ni cocher automatiquement un nouveau modèle. Conserver les préférences lorsque le modèle revient. Un changement de variante ne récupère pas silencieusement la sélection de l’ancienne.
- Lister les variantes ne garantit pas qu’elles sont toutes adressables. Activer uniquement les variantes dont le routage est vérifié. Au précontrôle puis à l’exécution, comparer cible demandée et instance effective. En cas d’ambiguïté afficher « variante non vérifiée » et exclure du classement strict.
- Ajouter, si configuré, Authorization Bearer à l’appel backend uniquement. Distinguer 401/403, 404, 429, indisponibilité, erreur réseau, JSON incorrect et réponse incompatible. Ne jamais remplacer automatiquement un modèle ou une URL par un autre.

## 3.3 Appel de référence pour A

POST /api/v1/chat avec un échange indépendant par essai. Corps minimal illustratif, model remplacé par l’identifiant réellement découvert.

```json
{
  "model": "fixture/alpha",
  "system_prompt": "Renvoie uniquement la somme en chiffres.",
  "input": "12 + 7",
  "temperature": 0,
  "max_output_tokens": 256,
  "stream": false,
  "store": false
}
```

Pas de previous_response_id, de MCP, d’historique inter-cas ou de corrigé dans la requête. Joindre dans l’ordre les contenus de output dont type vaut message avec un saut de ligne. Conserver cette réponse finale exacte avant évaluation. Ne pas inclure les blocs de raisonnement dans le texte évalué, l’export ou les logs. Un message vide est un échec de réponse si le protocole est valide. Une absence de structure reconnue est une erreur de protocole. Marquer une coupure par limite de tokens si le serveur l’indique.

Capturer stats.input_tokens, total_output_tokens, reasoning_output_tokens, tokens_per_second, time_to_first_token_seconds et model_load_time_seconds, si disponibles. Le compteur de reasoning fait partie de la sortie totale. Ne jamais l’ajouter deux fois. Une statistique absente est nulle au sens SQL, jamais remplacée par zéro. Une sonde de compatibilité vérifie l’adaptateur sur chaque version du serveur.

## 3.4 Paramètres et charge

Profil immuable par campagne. Les valeurs non renseignées sont omises. Autoriser température, top_p, top_k, min_p, repeat_penalty, max_output_tokens, context_length et reasoning suivant les capacités. Stocker paramètres demandés, envoyés, confirmés et inconnus séparément. N’affirmer qu’un réglage est actif que sur preuve. Ne pas copier reasoning_effort d’une API compatible dans l’API native. Proposer l’intersection des valeurs reconnues par l’adaptateur et capabilities.reasoning.allowed_options. Si non exposé, utiliser le défaut serveur. Ne pas imposer xhigh, off, une seed ou un réglage de décodage spéculatif. Un réglage explicitement exigé mais incompatible bloque la combinaison avec le motif.

Trois politiques de charge distinctes.

1. **Déjà chargé**, par défaut. Attendre la bonne instance ou signaler une cible bloquée avant création. Ne rien décharger.
2. **Chargement autorisé**, sur sélection explicite. Utiliser le chargement natif documenté puis contrôler l’instance obtenue. Conserver le coût de préparation. Réutiliser ou libérer exclusivement les instances créées pour la campagne selon la politique choisie. Ne pas évincer un modèle tiers. Prévenir des effets possibles de la politique JIT du serveur.
3. **À froid contrôlé**, sur serveur dédié avec accord explicite. Vérifier l’absence de l’instance avant chaque mesure et mesurer chargement + inférence. Sinon indiquer « état indéterminé ». Aucun déchargement d’un modèle préexistant.

En mode chaud, un préchauffage fixe par cible hors notation et hors compte des essais, suivi d’un contrôle de présence. Tout rechargement inattendu est signalé et isolé des statistiques chaudes. Distinguer modèle chaud et cache de prompt. Le cache reste « inconnu » si non vérifiable.

# 4. Moteur de campagnes

## 4.1 Ordonnancement

- Construire le produit cibles valides × cas × répétitions. Pour les matrices, développer chaque profil compatible en cible distincte. Présenter inclusions, exclusions et appels de préchauffage avant lancement. Par défaut une répétition, maximum 30, délai par réponse 180 s modifiable. Au-delà de 1 000 essais demander une confirmation de volume.
- Figer les versions, empreintes, paramètres et la liste des cas avant démarrage. Même séquence de cas pour les cibles d’une répétition, ordre pseudo-aléatoire reproductible enregistré. Grouper par modèle pour limiter les rechargements. Garder l’ordre réel et la présence éventuelle d’autres consommateurs du GPU.
- Un seul essai actif par machine physique, y compris si plusieurs serveurs la partagent. Les machines distinctes fonctionnent en parallèle. Commencer par un processus et une file durable SQLite. Aucun verrou de base maintenu pendant un appel HTTP.
- États de campagne : queued, running, pausing, paused, cancelling, cancelled, completed, partial, failed. Un échec de réponse évalué compte comme résultat normal. Une campagne entièrement évaluée est completed même si tous les tests échouent. Erreur technique avec résultats partiels donne partial, sans résultat exploitable donne failed. Les annulations restent cancelled.
- États d’essai : pending, running, evaluated, error, timed_out, interrupted, cancelled, skipped. Valeurs pass et score séparées du statut. Une indisponibilité survenue après le départ ne retire pas les essais prévus du dénominateur.
- Pause arrête l’attribution de nouveaux essais et laisse finir l’essai actif. Reprise ne rejoue pas un résultat terminé. Annulation arrête les nouveaux départs et tente d’interrompre les traitements actifs. Signaler si le serveur peut encore calculer. Ne pas libérer la machine pour une nouvelle mesure tant que son état reste incertain.
- Après crash, enregistrer les tentatives en cours comme interrompues, mettre la campagne en pause et permettre une reprise explicite. Un identifiant de tentative empêche une réponse tardive de remplacer un résultat. Le travail distant peut être exécuté deux fois après rupture réseau, jamais compté deux fois.
- Aucun retry par défaut. Option d’une relance technique bornée sur connexion refusée, 429 ou 503 avec attente et prise en compte de Retry-After. Une erreur fonctionnelle, 401, 403 ou un timeout ambigu ne déclenche aucune relance automatique. Distinguer première tentative et résultat après reprise. Une relance manuelle après clôture crée une campagne fille.

## 4.2 Événements et observabilité

Émettre via SSE des événements versionnés et numérotés : campaign.started, trial.started, trial.finished, target.blocked, campaign.progress et campaign.finished. Chaque événement comporte identifiant, heure UTC et état synthétique sans prompt. À la reconnexion reprendre au dernier événement ou retourner un état complet. Le navigateur n’est pas propriétaire du travail. Le polling de l’état est un repli acceptable si SSE échoue.
