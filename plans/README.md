# Plans d'audit — Capstone V4

Index des plans et décisions de la passe qualité V4.0 (25/12/2026).

| Plan | Titre | Priorité | Statut | Dépendances |
|---|---|---|---|---|
| [001](001-v4-quality.md) | Correctif train/serve, règles partagées, données et durcissement | P1 | DONE | aucune |

## Critères de gate

- [x] Phase 0 : scan anti-prompt-injection, secrets, surface externe/locale, Unicode caché — propres.
- [x] Phase 1 : findings étayés `file:line`, baseline 107 tests verts avant édition.
- [x] Phase 2 : correctifs appliqués, données régénérées, modèle ré-entraîné, 115 tests verts.
- [x] Phase 3 : revue spec/qualité, risques résiduels documentés.

## Décision

Les findings Critical/High du périmètre sont corrigés ; les éléments d'infrastructure externe (build Docker, CDP navigateur, déploiement Cloud, dépôt GitHub) restent hors périmètre local et sont documentés dans `state.json`.
