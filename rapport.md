# Résultats Text-to-SQL sur Chinook

## Exactitude d'exécution par niveau de difficulté

| Configuration | Simple (15) | Jointure (15) | Agrégat (10) | Total (40) |
|---|---|---|---|---|
| Sans exemples | 14/15 (93 %) | 13/15 (87 %) | 7/10 (70 %) | 34/40 (85 %) |
| Sans exemples + correction | 14/15 (93 %) | 13/15 (87 %) | 7/10 (70 %) | 34/40 (85 %) |
| 3 exemples | 14/15 (93 %) | 13/15 (87 %) | 8/10 (80 %) | 35/40 (88 %) |
| 3 exemples + correction | 14/15 (93 %) | 13/15 (87 %) | 8/10 (80 %) | 35/40 (88 %) |

Boucle de correction (Sans exemples + correction) : **0** question(s) sauvée(s) : aucune.

Boucle de correction (3 exemples + correction) : **0** question(s) sauvée(s) : aucune.

## Analyse des erreurs (3 exemples + correction)

| Type d'erreur | Nombre |
|---|---|
| Valeurs différentes (même forme) | 3 |
| Mauvais nombre de lignes (filtre, jointure ou agrégat) | 1 |
| Colonne inexistante | 1 |

## Détail des échecs

### Q9 [simple] — Valeurs différentes (même forme)
- Question : Combien de clients n'ont pas de société renseignée ?
- Requête de référence : `SELECT COUNT(*) FROM Customer WHERE Company IS NULL;`
- Requête générée : `SELECT COUNT(*) FROM CUSTOMER WHERE Company = '';`
- Détail : attendu 1x1, obtenu 1x1
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

### Q20 [jointure] — Mauvais nombre de lignes (filtre, jointure ou agrégat)
- Question : Donne le total de chacune des factures du client Aaron Mitchell.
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

### Q38 [agrégat] — Colonne inexistante
- Question : Donne le prénom, le nom et le total des ventes de chaque conseiller (employé).
- Requête de référence : `SELECT e.FirstName, e.LastName, SUM(i.Total) AS ventes FROM Employee e JOIN Customer c ON c.SupportRepId = e.EmployeeId JOIN Invoice i ON i.CustomerId = c.CustomerId GROUP BY e.EmployeeId ORDER BY ventes DESC;`
- Requête générée : `SELECT T1.FirstName, T1.LastName, SUM(T2.Total) FROM EMPLOYEE AS T1 JOIN CUSTOMER AS T2 ON T1.EmployeeId = T2.SupportRepId GROUP BY T1.EmployeeId ORDER BY SUM(T2.Total) DESC;`
- Détail : Execution failed on sql 'SELECT T1.FirstName, T1.LastName, SUM(T2.Total) FROM EMPLOYEE AS T1 JOIN CUSTOMER AS T2 ON T1.EmployeeId = T2.SupportRepId GROUP BY T1.EmployeeId ORDER BY SUM(T2.Total) DESC;'
- Essais utilisés : 3
- Analyse manuelle : _à compléter_

### Q40 [agrégat] — Valeurs différentes (même forme)
- Question : Quel est le genre le plus vendu, en quantité ?
- Requête de référence : `SELECT Genre.Name, SUM(InvoiceLine.Quantity) AS qte FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY qte DESC LIMIT 1;`
- Requête générée : `SELECT T2.Name, SUM(T1.Quantity) AS TotalQuantity FROM InvoiceLine AS T1 JOIN Track AS T2 ON T1.TrackId = T2.TrackId JOIN Genre AS T3 ON T2.GenreId = T3.GenreId GROUP BY T3.Name ORDER BY TotalQuantity DESC LIMIT 1;`
- Détail : attendu 1x2, obtenu 1x2
- Essais utilisés : 1
- Analyse manuelle : _à compléter_

## Perspective : fine-tuning du modèle

Le fine-tuning est une extension possible du projet, mais il n'a pas été réalisé ici. Il demanderait plusieurs centaines à plusieurs milliers de paires vérifiées au format « question en français -> requête SQL correcte », ainsi qu'une séparation rigoureuse en jeux d'entraînement, de validation et de test pour éviter toute fuite de données.

Une démarche réaliste consisterait à :

1. Construire un jeu de données spécifique à Chinook, puis le valider manuellement sur des requêtes simples, des jointures et des agrégats.
2. Rendre les exemples variés (ordre des colonnes, regroupements, filtres, valeurs textuelles et sous-requêtes) tout en conservant uniquement des requêtes `SELECT` sûres.
3. Utiliser une méthode efficace comme LoRA/QLoRA sur un modèle compatible avec les moyens disponibles.
4. Comparer le modèle fine-tuné au même modèle de base, avec la même température, le même schéma et les mêmes configurations few-shot/correction.
5. Mesurer à la fois l'exactitude d'exécution sur les 40 questions actuelles et une nouvelle base de test indépendante.

Cette expérience ne serait concluante que si elle améliore nettement le taux d'exécution du modèle de base tout en réduisant les régressions sur les requêtes déjà réussies. Elle nécessiterait également une carte graphique suffisamment équipée en mémoire et des ressources calculables pour l'entraînement et l'évaluation. À ce stade, les exemples few-shot et la boucle de correction restent des approches plus faciles à mettre en œuvre et à reproduire sur cette base Chinook limitée.
