"""Étape 2 : génère questions.json et vérifie chaque requête de référence sur Chinook."""
import json
from db import get_connection
import pandas as pd

S, J, A = "simple", "jointure", "agrégat"
Q = [
# ---------- 15 questions sur une seule table ----------
(S, "Combien y a-t-il d'artistes dans la base ?", "SELECT COUNT(*) FROM Artist;"),
(S, "Quels sont les noms de tous les genres musicaux ?", "SELECT Name FROM Genre ORDER BY Name;"),
(S, "Donne le prénom et le nom des clients du Brésil.", "SELECT FirstName, LastName FROM Customer WHERE Country = 'Brazil' ORDER BY LastName, FirstName;"),
(S, "Combien de pistes durent plus de 5 minutes ?", "SELECT COUNT(*) FROM Track WHERE Milliseconds > 300000;"),
(S, "Combien de pistes coûtent 1,99 ?", "SELECT COUNT(*) FROM Track WHERE UnitPrice = 1.99;"),
(S, "Quels employés ont le titre 'Sales Support Agent' ?", "SELECT FirstName, LastName FROM Employee WHERE Title = 'Sales Support Agent' ORDER BY LastName, FirstName;"),
(S, "Donne le numéro et le total des factures dont le total dépasse 20.", "SELECT InvoiceId, Total FROM Invoice WHERE Total > 20 ORDER BY InvoiceId;"),
(S, "Combien de playlists existe-t-il ?", "SELECT COUNT(*) FROM Playlist;"),
(S, "Combien de clients n'ont pas de société renseignée ?", "SELECT COUNT(*) FROM Customer WHERE Company IS NULL;"),
(S, "Quels albums ont un titre contenant le mot 'Greatest' ?", "SELECT Title FROM Album WHERE Title LIKE '%Greatest%' ORDER BY Title;"),
(S, "Quels employés ont été embauchés après le 1er janvier 2003 ? Donne leur prénom, leur nom et leur date d'embauche.", "SELECT FirstName, LastName, HireDate FROM Employee WHERE HireDate > '2003-01-01' ORDER BY HireDate;"),
(S, "Quels sont les différents types de médias ?", "SELECT Name FROM MediaType ORDER BY Name;"),
(S, "Quel est le total de la facture numéro 100 ?", "SELECT Total FROM Invoice WHERE InvoiceId = 100;"),
(S, "Combien de clients habitent aux États-Unis ?", "SELECT COUNT(*) FROM Customer WHERE Country = 'USA';"),
(S, "Quelle est la durée moyenne d'une piste, en millisecondes ?", "SELECT AVG(Milliseconds) FROM Track;"),
# ---------- 15 questions avec jointures ----------
(J, "Quels sont les titres des albums de l'artiste AC/DC ?", "SELECT Album.Title FROM Album JOIN Artist ON Album.ArtistId = Artist.ArtistId WHERE Artist.Name = 'AC/DC' ORDER BY Album.Title;"),
(J, "Quel artiste a sorti l'album 'Let There Be Rock' ?", "SELECT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId WHERE Album.Title = 'Let There Be Rock';"),
(J, "Quelles pistes appartiennent au genre Jazz ?", "SELECT Track.Name FROM Track JOIN Genre ON Track.GenreId = Genre.GenreId WHERE Genre.Name = 'Jazz' ORDER BY Track.Name;"),
(J, "Quel est le prénom et le nom du conseiller du client Aaron Mitchell ?", "SELECT e.FirstName, e.LastName FROM Customer c JOIN Employee e ON c.SupportRepId = e.EmployeeId WHERE c.FirstName = 'Aaron' AND c.LastName = 'Mitchell';"),
(J, "Donne le total de chacune des factures du client Aaron Mitchell.", "SELECT Invoice.Total FROM Invoice JOIN Customer ON Invoice.CustomerId = Customer.CustomerId WHERE Customer.FirstName = 'Aaron' AND Customer.LastName = 'Mitchell' ORDER BY Invoice.InvoiceId;"),
(J, "Quelles pistes figurent dans la playlist 'Grunge' ?", "SELECT Track.Name FROM Track JOIN PlaylistTrack ON Track.TrackId = PlaylistTrack.TrackId JOIN Playlist ON Playlist.PlaylistId = PlaylistTrack.PlaylistId WHERE Playlist.Name = 'Grunge' ORDER BY Track.Name;"),
(J, "Quel est le genre de la piste 'Balls to the Wall' ?", "SELECT Genre.Name FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId WHERE Track.Name = 'Balls to the Wall';"),
(J, "Combien de pistes contient l'album 'Let There Be Rock' ?", "SELECT COUNT(*) FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId WHERE Album.Title = 'Let There Be Rock';"),
(J, "Quel est le type de média de la piste 'For Those About To Rock (We Salute You)' ?", "SELECT MediaType.Name FROM MediaType JOIN Track ON Track.MediaTypeId = MediaType.MediaTypeId WHERE Track.Name = 'For Those About To Rock (We Salute You)';"),
(J, "Qui est le supérieur hiérarchique de Nancy Edwards ?", "SELECT m.FirstName, m.LastName FROM Employee e JOIN Employee m ON e.ReportsTo = m.EmployeeId WHERE e.FirstName = 'Nancy' AND e.LastName = 'Edwards';"),
(J, "Quels clients français ont au moins une facture supérieure à 10 ?", "SELECT DISTINCT Customer.FirstName, Customer.LastName FROM Customer JOIN Invoice ON Invoice.CustomerId = Customer.CustomerId WHERE Customer.Country = 'France' AND Invoice.Total > 10 ORDER BY Customer.LastName, Customer.FirstName;"),
(J, "Quels artistes ont au moins une piste du genre Reggae ?", "SELECT DISTINCT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId JOIN Track ON Track.AlbumId = Album.AlbumId JOIN Genre ON Genre.GenreId = Track.GenreId WHERE Genre.Name = 'Reggae' ORDER BY Artist.Name;"),
(J, "Quelles pistes ont été achetées dans la facture numéro 5 ?", "SELECT Track.Name FROM Track JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId WHERE InvoiceLine.InvoiceId = 5 ORDER BY Track.Name;"),
(J, "Quels employés sont conseillers d'au moins un client brésilien ?", "SELECT DISTINCT e.FirstName, e.LastName FROM Employee e JOIN Customer c ON c.SupportRepId = e.EmployeeId WHERE c.Country = 'Brazil' ORDER BY e.LastName;"),
(J, "Quels sont les titres des albums de l'artiste Led Zeppelin ?", "SELECT Album.Title FROM Album JOIN Artist ON Album.ArtistId = Artist.ArtistId WHERE Artist.Name = 'Led Zeppelin' ORDER BY Album.Title;"),
# ---------- 10 questions avec regroupements et agrégats ----------
(A, "Combien de pistes y a-t-il par genre ?", "SELECT Genre.Name, COUNT(*) AS nb FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.GenreId ORDER BY nb DESC, Genre.Name;"),
(A, "Quel est le chiffre d'affaires total par pays de facturation ?", "SELECT BillingCountry, SUM(Total) AS ca FROM Invoice GROUP BY BillingCountry ORDER BY ca DESC, BillingCountry;"),
(A, "Quels sont les 5 clients qui ont le plus dépensé ?", "SELECT c.FirstName, c.LastName, SUM(i.Total) AS depense FROM Customer c JOIN Invoice i ON i.CustomerId = c.CustomerId GROUP BY c.CustomerId ORDER BY depense DESC LIMIT 5;"),
(A, "Combien de factures y a-t-il par année ?", "SELECT strftime('%Y', InvoiceDate) AS annee, COUNT(*) AS nb FROM Invoice GROUP BY annee ORDER BY annee;"),
(A, "Quelle est la durée moyenne des pistes par genre ?", "SELECT Genre.Name, AVG(Track.Milliseconds) AS duree_moy FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.GenreId ORDER BY Genre.Name;"),
(A, "Quels pays comptent plus de 5 clients, et combien ?", "SELECT Country, COUNT(*) AS nb FROM Customer GROUP BY Country HAVING COUNT(*) > 5 ORDER BY nb DESC, Country;"),
(A, "Quels albums contiennent plus de 20 pistes ? Donne le titre de l'album et son nombre de pistes.", "SELECT Album.Title, COUNT(*) AS nb FROM Album JOIN Track ON Track.AlbumId = Album.AlbumId GROUP BY Album.AlbumId HAVING COUNT(*) > 20 ORDER BY nb DESC, Album.Title;"),
(A, "Donne le prénom, le nom et le total des ventes de chaque conseiller (employé).", "SELECT e.FirstName, e.LastName, SUM(i.Total) AS ventes FROM Employee e JOIN Customer c ON c.SupportRepId = e.EmployeeId JOIN Invoice i ON i.CustomerId = c.CustomerId GROUP BY e.EmployeeId ORDER BY ventes DESC;"),
(A, "Quels artistes ont au moins 5 albums, et combien ?", "SELECT Artist.Name, COUNT(*) AS nb FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId GROUP BY Artist.ArtistId HAVING COUNT(*) >= 5 ORDER BY nb DESC, Artist.Name;"),
(A, "Quel est le genre le plus vendu, en quantité ?", "SELECT Genre.Name, SUM(InvoiceLine.Quantity) AS qte FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY qte DESC LIMIT 1;"),
]
assert len(Q) == 40
conn = get_connection()
out = []
for i, (lvl, q, sql) in enumerate(Q, 1):
    df = pd.read_sql_query(sql, conn)
    print(f"{i:2d} [{lvl:8s}] lignes={len(df):3d}  {q[:60]}")
    if len(df) == 0: print("   !!! RÉSULTAT VIDE")
    out.append({"id": i, "niveau": lvl, "question": q, "sql_ref": sql})
json.dump(out, open("questions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
from collections import Counter
print(Counter(x["niveau"] for x in out))
# contrôle d'égalité (ties) sur les LIMIT
for i in (33, 40):
    sql = out[i-1]["sql_ref"].replace("LIMIT 5", "LIMIT 7").replace("LIMIT 1", "LIMIT 3")
    print(i, pd.read_sql_query(sql, conn).to_string(index=False))