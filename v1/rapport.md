# Résultats Text-to-SQL sur Chinook

## Exactitude d'exécution par niveau de difficulté

| Configuration | Simple (15) | Jointure (15) | Agrégat (10) | Total (40) |
|---|---|---|---|---|
| Sans exemples | 12/15 (80 %) | 13/15 (87 %) | 6/10 (60 %) | 31/40 (78 %) |
| Sans exemples + correction | 12/15 (80 %) | 13/15 (87 %) | 6/10 (60 %) | 31/40 (78 %) |
| 3 exemples | 13/15 (87 %) | 13/15 (87 %) | 6/10 (60 %) | 32/40 (80 %) |
| 3 exemples + correction | 13/15 (87 %) | 13/15 (87 %) | 6/10 (60 %) | 32/40 (80 %) |

Boucle de correction (Sans exemples + correction) : **0** question(s) sauvée(s) : aucune.

Boucle de correction (3 exemples + correction) : **0** question(s) sauvée(s) : aucune.

## Analyse des erreurs (3 exemples + correction)

| Type d'erreur | Nombre |
|---|---|
| Valeurs différentes (même forme) | 4 |
| Mauvaises colonnes sélectionnées | 3 |
| Mauvais nombre de lignes (filtre, jointure ou agrégat) | 1 |

## Détail des échecs

### Q9 [simple] — Valeurs différentes (même forme)
- Question : Combien de clients n'ont pas de société renseignée ?
- Requête de référence : `SELECT COUNT(*) FROM Customer WHERE Company IS NULL;`
- Requête générée : `SELECT COUNT(*) FROM CUSTOMER WHERE Company = '';`
- Détail : attendu 1x1, obtenu 1x1
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q11 [simple] — Mauvaises colonnes sélectionnées
- Question : Quels employés ont été embauchés après le 1er janvier 2003 ?
- Requête de référence : `SELECT FirstName, LastName, HireDate FROM Employee WHERE HireDate > '2003-01-01' ORDER BY HireDate;`
- Requête générée : `SELECT FirstName, LastName FROM Employee WHERE HireDate > '2003-01-01';`
- Détail : attendu 5x3, obtenu 5x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q20 [jointure] — Mauvais nombre de lignes (filtre, jointure ou agrégat)
- Question : Quels sont les totaux des factures du client Aaron Mitchell ?
- Requête de référence : `SELECT Invoice.Total FROM Invoice JOIN Customer ON Invoice.CustomerId = Customer.CustomerId WHERE Customer.FirstName = 'Aaron' AND Customer.LastName = 'Mitchell' ORDER BY Invoice.InvoiceId;`
- Requête générée : `SELECT SUM(Total) FROM Invoice WHERE CustomerId = (SELECT CustomerId FROM Customer WHERE FirstName = 'Aaron' AND LastName = 'Mitchell');`
- Détail : attendu 7x1, obtenu 1x1
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q25 [jointure] — Valeurs différentes (même forme)
- Question : Qui est le supérieur hiérarchique de Nancy Edwards ?
- Requête de référence : `SELECT m.FirstName, m.LastName FROM Employee e JOIN Employee m ON e.ReportsTo = m.EmployeeId WHERE e.FirstName = 'Nancy' AND e.LastName = 'Edwards';`
- Requête générée : `SELECT Employee.FirstName, Employee.LastName FROM Employee JOIN Employee AS Manager ON Employee.ReportsTo = Manager.EmployeeId WHERE Employee.FirstName = 'Nancy' AND Employee.LastName = 'Edwards';`
- Détail : attendu 1x2, obtenu 1x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q35 [agrégat] — Valeurs différentes (même forme)
- Question : Quelle est la durée moyenne des pistes par genre ?
- Requête de référence : `SELECT Genre.Name, AVG(Track.Milliseconds) AS duree_moy FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.GenreId ORDER BY Genre.Name;`
- Requête générée : `SELECT AVG(Track.Milliseconds), Genre.Name FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.Name ORDER BY AVG(Track.Milliseconds) DESC;`
- Détail : attendu 25x2, obtenu 25x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q37 [agrégat] — Mauvaises colonnes sélectionnées
- Question : Quels albums contiennent plus de 20 pistes ?
- Requête de référence : `SELECT Album.Title, COUNT(*) AS nb FROM Album JOIN Track ON Track.AlbumId = Album.AlbumId GROUP BY Album.AlbumId HAVING COUNT(*) > 20 ORDER BY nb DESC, Album.Title;`
- Requête générée : `SELECT Album.Title FROM Album JOIN Track ON Track.AlbumId = Album.AlbumId GROUP BY Album.AlbumId HAVING COUNT(Track.TrackId) > 20;`
- Détail : attendu 17x2, obtenu 17x1
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q38 [agrégat] — Mauvaises colonnes sélectionnées
- Question : Quel est le total des ventes par conseiller (employé) ?
- Requête de référence : `SELECT e.FirstName, e.LastName, SUM(i.Total) AS ventes FROM Employee e JOIN Customer c ON c.SupportRepId = e.EmployeeId JOIN Invoice i ON i.CustomerId = c.CustomerId GROUP BY e.EmployeeId ORDER BY ventes DESC;`
- Requête générée : `SELECT SUM(Total), SupportRepId FROM Invoice JOIN Customer ON Customer.CustomerId = Invoice.CustomerId GROUP BY SupportRepId;`
- Détail : attendu 3x3, obtenu 3x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q40 [agrégat] — Valeurs différentes (même forme)
- Question : Quel est le genre le plus vendu, en quantité ?
- Requête de référence : `SELECT Genre.Name, SUM(InvoiceLine.Quantity) AS qte FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY qte DESC LIMIT 1;`
- Requête générée : `SELECT T2.Name, SUM(T1.Quantity) AS TotalQuantity FROM InvoiceLine AS T1 JOIN Track AS T2 ON T1.TrackId = T2.TrackId JOIN Genre AS T3 ON T2.GenreId = T3.GenreId GROUP BY T3.Name ORDER BY TotalQuantity DESC LIMIT 1;`
- Détail : attendu 1x2, obtenu 1x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_
