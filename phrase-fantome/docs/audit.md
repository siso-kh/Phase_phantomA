# Audit anti-scraping

## Matrice de confusion
- Vrais positifs (TP): visites automatisées bloquées.
- Faux positifs (FP): visites légitimes bloquées.
- Vrais négatifs (TN): visites légitimes autorisées.
- Faux négatifs (FN): visites automatisées autorisées.

## Règle exacte
- Autoriser si `challenge_pass == 1`.
- Sinon bloquer si `views_60s > 12`.
- Sinon bloquer si `views_60s > 6` et `decoys_60s >= 2`.
- Sinon autoriser.

## Résultats des deux seuils
- Seuil de base: `views_60s > 12`, ou `views_60s > 6` et `decoys_60s >= 2`. Résultat: 10/120 légitimes bloquées (8,3 % FPR), 27/40 automatisées bloquées (67,5 % TPR).
- Seuil alternatif (8 vues, 4 vues + 2 leurres): 20/120 légitimes bloquées (16,7 % FPR), 31/40 automatisées bloquées (77,5 % TPR).

## Compromis faux positifs / faux négatifs
Un seuil plus bas bloque plus de visites automatisées, mais il bloque aussi plus de visiteurs légitimes. Un seuil plus haut fait l'inverse. Choisissez selon le coût relatif des deux erreurs.

Si une classe ne contient aucune visite, son taux est indiqué comme `non défini`.