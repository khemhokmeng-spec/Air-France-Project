# Travailler à plusieurs sur le dépôt

## Règles simples

1. **Ne jamais travailler directement sur `main`.** `main` doit toujours fonctionner.
2. **Une branche par tâche**, nommée `module/description`, par exemple
   `backend/scraper-bpifrance` ou `frontend/page-alertes`.
3. **Pull Request (PR) pour fusionner** dans `main`, relue par au moins une
   personne de l'équipe.
4. **Petits commits avec un message clair** : « Ajoute le scraper Bpifrance »
   plutôt que « modif ».
5. **Aucun secret dans le dépôt** (clés API, mots de passe). Utiliser `.env`.
6. **Pas de document confidentiel Air France** dans un dépôt public.

## Cycle de travail

```bash
git checkout main
git pull                              # récupérer la dernière version
git checkout -b backend/scraper-ademe # créer sa branche

# ... on code ...

git add .
git commit -m "Ajoute le scraper ADEME"
git push -u origin backend/scraper-ademe
```

Puis, sur GitHub : bouton **Compare & pull request**, décrire le changement,
demander une relecture, fusionner.

## En cas de conflit

Deux personnes ont modifié le même fichier : Git le signale au moment de
fusionner. Se parler, garder les deux modifications utiles, puis commit.
Pour limiter les conflits, chacun reste dans le dossier de son module.
