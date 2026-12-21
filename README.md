# Nexis Workshop · le site

Le site de [Nexis Workshop](https://nexisworkshop.fr), formation photographe de mariage de Marine Mérieau et Thomas Bonnet, 22–25 mars 2027 au château du Parc Saint-Lambert.

Site statique : des pages HTML fabriquées par un script, sans WordPress ni base de données. Hébergé chez O2switch, mis en ligne depuis ce dépôt, comme Apé'Raw.

## Ce qu'il y a dedans

| Dossier | Contenu |
|---|---|
| `source/maquette/` | les pages de la maquette, exportées du canvas « Nexis · Site » |
| `source/images/` | les photos, nommées (le script les passe en WebP, 800 et 1 600 px) |
| `source/polices/` | Montserrat et Cormorant Garamond, hébergées sur le site (licence OFL) |
| `source/build.py` | le script qui fabrique `site/` : titres et descriptions Google, plan du site, mentions légales, réglages du serveur |
| `site/` | ce qui est en ligne. Ne pas modifier à la main : relancer le script |
| `outils/surveiller.sh` | la surveillance du site, lancée toutes les heures par GitHub |
| `.cpanel.yml` | copie `site/` dans le dossier du domaine chez O2switch |

## Modifier le site

1. Modifier la page dans le canvas, ou demander à Claude.
2. Remplacer le fichier dans `source/maquette/`, puis lancer `python3 source/build.py` (Python 3 et Pillow).
3. Enregistrer et pousser sur GitHub.
4. Mise en ligne : automatique. Toutes les 10 minutes, une tâche Cron chez O2switch (cPanel › Tâches Cron) récupère la branche `main` et copie `site/` dans le dossier du domaine si elle a changé. Chaque mise en ligne est notée dans `/home/both7533/nexis-deploiement.log`, et `https://nexisworkshop.fr/version.txt` donne la date de la version en ligne. Pour publier tout de suite : cPanel › Git Version Control › Gérer › Pull or Deploy › « Update from Remote » puis « Deploy HEAD Commit ».

Les réglages (nom de domaine, lien de rendez-vous, formulaire Fotostudio, PDF du programme, mentions légales) sont en haut de `source/build.py`.

## La surveillance

Toutes les heures, GitHub ouvre les pages du site, une photo, le lien de rendez-vous et le formulaire Fotostudio, et vérifie le certificat https. Si quelque chose ne va pas, la vérification passe au rouge et GitHub envoie un mail. Elle ne tourne que si la variable `EN_LIGNE` du dépôt vaut `oui`.

Le test de sécurité d’o2switch (la page « Test de sécurité / Security check », la protection anti-robots de l’hébergeur) arrête parfois le robot de GitHub : toutes les pages répondent alors 503. Ce n’est pas une panne du site. La vérification le reconnaît (code 3 de `outils/surveiller.sh`), reste verte avec un avertissement, et ne prévient qu’à la 2e vérification bloquée d’affilée, soit environ une heure sans pouvoir vérifier le site. Le compteur (`.blocages`) est gardé d’une vérification à l’autre dans le cache de GitHub.

Sur un dépôt public, GitHub suspend les vérifications automatiques après 60 jours sans modification : une mise à jour par mois suffit à les garder actives.
