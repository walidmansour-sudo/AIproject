# Résultats Text-to-SQL sur Chinook

## Exactitude d'exécution par niveau de difficulté

| Configuration | Simple (15) | Jointure (15) | Agrégat (10) | Total (40) |
|---|---|---|---|---|
| Sans exemples | 12/15 (80 %) | 14/15 (93 %) | 8/10 (80 %) | 34/40 (85 %) |
| 3 exemples | 12/15 (80 %) | 14/15 (93 %) | 9/10 (90 %) | 35/40 (88 %) |
| 3 exemples + correction | 14/15 (93 %) | 14/15 (93 %) | 9/10 (90 %) | 37/40 (92 %) |

La boucle de correction a sauvé **2** question(s) : Q5, Q7.

## Analyse des erreurs (3 exemples + correction)

| Type d'erreur | Nombre |
|---|---|
| Valeurs différentes (même forme) | 2 |
| Résultat vide (filtre ou jointure erronés) | 1 |

## Détail des échecs

### Q3 [simple] — Valeurs différentes (même forme)
- Question : Donne le prénom et le nom des clients du Brésil.
- Requête de référence : `SELECT FirstName, LastName FROM Customer WHERE Country = 'Brazil' ORDER BY LastName, FirstName;`
- Requête générée : `SELECT FirstName, LastName FROM Customer WHERE Country = 'France';`
- Détail : attendu 5x2, obtenu 5x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q17 [jointure] — Résultat vide (filtre ou jointure erronés)
- Question : Quel artiste a sorti l'album 'Let There Be Rock' ?
- Requête de référence : `SELECT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId WHERE Album.Title = 'Let There Be Rock';`
- Requête générée : `SELECT Name FROM Artist WHERE ArtistId = 99999;`
- Détail : attendu 1x1, obtenu 0x1
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q35 [agrégat] — Valeurs différentes (même forme)
- Question : Quelle est la durée moyenne des pistes par genre ?
- Requête de référence : `SELECT Genre.Name, AVG(Track.Milliseconds) AS duree_moy FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.GenreId ORDER BY Genre.Name;`
- Requête générée : `SELECT Genre.Name, COUNT(*) FROM Genre JOIN Track GROUP BY Genre.GenreId;`
- Détail : attendu 25x2, obtenu 25x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_
