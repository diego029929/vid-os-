# Vidéos argent : stats et ajustements

(Une section par jour, ajoutée par la routine `ROUTINE-ARGENT.md` § 4 étape 2.)

## 27/11/2026 (1er jour)
- Aucune vidéo argent publiée avant aujourd'hui : pas encore de stats argent.
- Compte TikTok @4_youchoose_4 : connecté, pas de reconnexion demandée (Instagram, non utilisé ici, demande une reconnexion).
- Programmées dans Zernio (TikTok) : argent-001 abonnements 10:00 (6b09220441bcbed0ddad16d2), argent-002 prix au kilo 18:00 (6b0923d4b4e7248c9fa4414d), argent-003 appareils en veille 20:00 (6b0922f652810da635620945). Durées 59,4 s / 56,6 s / 61,7 s.
- À noter demain : vues, temps moyen, complétion, abonnements gagnés. Première comparaison possible à partir de 6 vidéos.

## 28/11/2026 (stats des vidéos du 27/11, relevées à 5 h 30)
- Compte TikTok : connecté, pas de reconnexion. Les 3 posts du 27/11 sont `published` (aucun `failed`).
- argent-001 abonnements (10:00) : 669 vues, 4 likes, 0 commentaire, 0 partage, 0 abonné, temps moyen 3,9 s, complétion 0,4 %.
- argent-002 prix au kilo (18:00) : 203 vues, 1 like, temps moyen 3,4 s, complétion 0,4 %.
- argent-003 veilles (20:00) : 187 vues, 1 like, 1 enregistrement, temps moyen 4,7 s, complétion 1,4 %.
- Courbe de rétention : il ne reste que 23 à 31 % des gens à 2 s et 14-17 % à 4 s. Le problème est la 1re seconde,
  pas la fin. En regardant argent-001 : la 1re image est un téléphone sombre avec une notification minuscule
  (illisible sur mobile) et rien ne dit « argent » d'un coup d'œil.
- Ajustement du jour (pas encore 6 vidéos pour comparer) : nouveau cadrage `"cadre": "zoom"` dans `engine/nuit.js`
  → gros plan sur la notification dès 0 s (montant / promo / date lisible), et 1re phrase qui pose une question
  ou contredit une idée reçue. Sujets plus « de saison » : promos de fin novembre, chauffage.
- Programmées (TikTok) : argent-004 prix barrés 10:00 (6b0a5edb4b2df15c6e3fc1ff, 58,5 s), argent-005 dates DLC/DDM
  18:00 (6b0a67046b8a90c3c4fad020, 64,6 s), argent-006 chauffage 20:00 (6b0a6c8e8b05506a21e12cb6, 63,5 s).
- À comparer demain : rétention à 2 s des vidéos du 28/11 (gros plan « zoom ») contre 23-31 % le 27/11.

## 29/11/2026 (stats relevées à 5 h 30 ; synchro Zernio de 1 h 27, donc les vidéos de 18 h et 20 h du 28/11 n'ont que quelques heures)
- Compte TikTok : connecté, pas de reconnexion. Les 3 posts du 28/11 sont `published` (aucun `failed`).
- argent-004 prix barrés (10:00) : 199 vues, 2 likes, temps moyen 3,0 s, complétion 0,9 %, 18 % encore là à 2 s.
- argent-005 dates DLC/DDM (18:00) : 184 vues, 0 like, temps moyen 3,9 s, complétion 0,9 %, 27 % à 2 s.
- argent-006 chauffage (20:00) : 176 vues, 1 enregistrement, temps moyen 2,7 s, complétion 0,5 %, 24 % à 2 s.
- Vidéos du 27/11 (2 jours) : 671 / 205 / 192 vues, toujours 0 abonné, 0 commentaire, 0 partage.
- Le gros plan « zoom » du 28/11 n'a PAS amélioré le début : 18-27 % restent à 2 s (contre 23-32 % le 27/11).
  99 % des vues viennent du « Pour toi » et 98 % de non-abonnés : TikTok teste bien les vidéos, mais les gens
  partent tout de suite.
- 6 vidéos notées : tiers du haut (temps moyen) = veilles 4,7 s, DLC 3,9 s, abonnements 3,9 s ; tiers du bas =
  chauffage 2,7 s, prix barrés 3,0 s. Écarts trop petits (1-2 s) pour conclure sur les sujets ; le problème
  commun est la 1re image.
- Ajustement du jour (option recommandée à Fio le 28/11 au soir, en attendant sa réponse : « décors de l'horreur +
  voix d'homme ») : retour aux décors de nuit animés (`ambiance` `nuit`/`bleu` au lieu de `jour`), pluie / neige,
  perso en action dès la 1re image (`sonne`, `marche`, `peur` + gros plan) au lieu d'une notification seule,
  6 à 7 décors différents par vidéo. Sujets d'actualité (Cyber Monday du 30/11) et du quotidien (forfait, assurance).
- À comparer demain : rétention à 2 s des vidéos du 29/11 (perso en action) contre 18-32 % avant.

## 30/11/2026 (stats relevées à 5 h 25 ; synchro Zernio de 2 h 28)
- Compte TikTok : connecté, pas de reconnexion. Les 3 posts du 29/11 sont `published` (aucun `failed`).
- argent-007 promos / Cyber Monday (10:00) : 226 vues, 10 likes, 1 enregistrement, **1 abonné** (le 1er), temps moyen 6,1 s, complétion 1,2 %, **44 % encore là à 2 s**, 31 % à 4 s.
- argent-008 forfait mobile (18:00) : 191 vues, 4 likes, temps moyen 5,7 s, complétion 0,9 %, 42 % à 2 s, 26 % à 4 s.
- argent-009 assurance téléphone (20:00) : 207 vues, 6 likes, temps moyen 5,3 s, complétion 0,85 %, 38 % à 2 s, 21 % à 4 s.
- Vidéos plus anciennes, stables : 001 672 vues, 002 206, 003 192, 004 200, 005 187, 006 195.
- **Les décors de nuit + perso en action dès la 1re image ont marché** : 38-44 % restent à 2 s (contre 18-32 % avant),
  temps moyen 5,3-6,1 s (contre 2,7-4,7 s), 20 likes en tout contre 3-4 par jour avant. Les vues restent autour de 200.
- 9 vidéos notées, tiers du haut (temps moyen) = 007 promos (perso qui sonne + neige, ambiance bleu), 008 forfait, 009 assurance ;
  tiers du bas = 006 chauffage, 004 prix barrés, 002 prix au kilo (toutes en style « jour » + notification seule).
  → on garde le style nuit ; aujourd'hui 2 vidéos sur 3 commencent par le perso qui bouge en gros plan (sonne / marche), comme 007.
- Ajustement du jour : on garde tout le style du 29/11 ; 1re vidéo en ambiance `bleu` + neige + perso qui `sonne` (copie de la
  forme de 007, la meilleure). Sujets : frais bancaires (banque), pièges du supermarché (courses), eau (énergie/maison).
- Attention : 2 vidéos de chats sont aussi programmées sur le même compte à 18:00 et 20:00 aujourd'hui (fil « chats qui dansent »).
- Programmées (TikTok) : argent-010 frais bancaires 10:00 (6b0d082aa4b6e1cd7b41059a, 59,3 s), argent-011 supermarché 18:00 (6b0d082b17bd817871a8a765, 54,9 s), argent-012 eau 20:00 (6b0d082b17bd817871a8a769, 59,3 s).
- À comparer demain : 2 s et temps moyen des vidéos du 30/11 contre 38-44 % / 5,3-6,1 s.
