"""Fine-tuning, étape 1 : génère des paires (question en français, requête SQL) pour entraîner le modèle.
Chaque paire est EXÉCUTÉE sur Chinook : on ne garde que les requêtes valides, qui renvoient un résultat.
Garde-fous : aucune question ni requête des 40 questions de test, aucune des entités du test (AC/DC, Brazil...),
pas d'alias anonymes T1/T2 dans les requêtes, jointures et NULL traités explicitement.
    python make_training_data.py      ->  train_pairs.json, val_pairs.json"""
import json
import random
import re
from collections import Counter
from pathlib import Path

from db import get_connection
from executor import run_query
from guard import safe_sql

HERE = Path(__file__).parent
rng = random.Random(42)
conn = get_connection()
test = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"\s+", " ", s.strip().rstrip(";")).lower()


TEST_Q = {norm(t["question"]) for t in test}
TEST_SQL = {norm(t["sql_ref"]) for t in test}
# entités utilisées dans les questions de test ou dans les 3 exemples du prompt : jamais en paramètre
EXCLUDED = {"AC/DC", "Led Zeppelin", "Aaron", "Mitchell", "Nancy", "Edwards", "Let There Be Rock", "Balls to the Wall",
            "For Those About To Rock (We Salute You)", "Grunge", "Jazz", "Reggae", "Brazil", "France", "USA",
            "Calgary", "Princess of the Dawn", "Sales Support Agent"}
FR = {"Canada": "Canada", "Germany": "Allemagne", "United Kingdom": "Royaume-Uni", "India": "Inde", "Portugal": "Portugal",
      "Czech Republic": "République tchèque", "Norway": "Norvège", "Italy": "Italie", "Spain": "Espagne",
      "Netherlands": "Pays-Bas", "Poland": "Pologne", "Austria": "Autriche", "Belgium": "Belgique", "Denmark": "Danemark",
      "Sweden": "Suède", "Finland": "Finlande", "Ireland": "Irlande", "Hungary": "Hongrie", "Chile": "Chili",
      "Argentina": "Argentine", "Australia": "Australie"}

pairs, seen, rejected = [], set(), Counter()


def esc(s):
    return str(s).replace("'", "''")


def rows(sql):
    df, err = run_query(conn, sql)
    assert err is None, (sql, err)
    return [tuple(r) for r in df.itertuples(index=False, name=None)]


def ok_entity(*values):
    return not any(v in EXCLUDED for v in values)


def add(niveau, question, sql):
    key = norm(question)
    if key in TEST_Q or norm(sql) in TEST_SQL:
        rejected["doublon avec le test"] += 1; return
    if key in seen:
        rejected["question déjà vue"] += 1; return
    try:
        sql = safe_sql(sql)
    except Exception:
        rejected["pas un SELECT"] += 1; return
    df, err = run_query(conn, sql)
    if err or df is None:
        rejected["erreur SQL"] += 1; return
    if df.empty:
        rejected["résultat vide"] += 1; return
    seen.add(key)
    pairs.append({"niveau": niveau, "question": question.strip(), "sql": sql})


def tie_free(base_sql, n):
    """Vrai si le n-ième et le (n+1)-ième résultat n'ont pas la même mesure (sinon le LIMIT serait ambigu)."""
    df, err = run_query(conn, base_sql + f" LIMIT {n + 1}")
    return err is None and (len(df) <= n or df.iloc[n - 1, -1] != df.iloc[n, -1])


def sample(seq, k):
    seq = list(seq)
    return rng.sample(seq, min(k, len(seq)))


# ================================================================ UNE SEULE TABLE
for table, noun in [("Album", "albums"), ("Track", "pistes"), ("Genre", "genres musicaux"), ("Customer", "clients"),
                    ("Employee", "employés"), ("Invoice", "factures"), ("MediaType", "types de médias"),
                    ("InvoiceLine", "lignes de facture")]:
    for p in ["Combien de {n} y a-t-il dans la base ?", "Quel est le nombre de {n} dans la base ?", "Compte les {n} de la base."]:
        add("simple", p.format(n=noun), f"SELECT COUNT(*) FROM {table};")

for (country,) in rows("SELECT DISTINCT Country FROM Customer ORDER BY Country"):
    if country in EXCLUDED or country not in FR:
        continue
    fr = FR[country]   # la question est en français, la valeur stockée est en anglais
    add("simple", f"Donne le prénom et le nom des clients dont le pays est {fr}.",
        f"SELECT FirstName, LastName FROM Customer WHERE Country = '{esc(country)}' ORDER BY LastName, FirstName;")
    add("simple", f"Combien de clients ont pour pays {fr} ?", f"SELECT COUNT(*) FROM Customer WHERE Country = '{esc(country)}';")

for n in [2, 3, 4, 6, 7]:
    add("simple", f"Combien de pistes durent plus de {n} minutes ?", f"SELECT COUNT(*) FROM Track WHERE Milliseconds > {n * 60000};")
    add("simple", f"Combien de pistes durent moins de {n} minutes ?", f"SELECT COUNT(*) FROM Track WHERE Milliseconds < {n * 60000};")
for n in [5, 8, 10, 12, 15]:
    add("simple", f"Combien de factures ont un total supérieur à {n} ?", f"SELECT COUNT(*) FROM Invoice WHERE Total > {n};")
    add("simple", f"Donne le numéro et le total des factures dont le total est inférieur à {n}.",
        f"SELECT InvoiceId, Total FROM Invoice WHERE Total < {n} ORDER BY InvoiceId;")

# valeurs absentes : IS NULL / IS NOT NULL (jamais = '')
for qs, sql in [
    ("Combien de clients n'ont pas de numéro de fax renseigné ?", "SELECT COUNT(*) FROM Customer WHERE Fax IS NULL;"),
    ("Combien de clients ont un numéro de fax renseigné ?", "SELECT COUNT(*) FROM Customer WHERE Fax IS NOT NULL;"),
    ("Combien de clients n'ont pas d'état ou de région renseigné ?", "SELECT COUNT(*) FROM Customer WHERE State IS NULL;"),
    ("Combien de clients ont un état ou une région renseigné ?", "SELECT COUNT(*) FROM Customer WHERE State IS NOT NULL;"),
    ("Combien de clients ont une société renseignée ?", "SELECT COUNT(*) FROM Customer WHERE Company IS NOT NULL;"),
    ("Combien de clients n'ont pas de code postal renseigné ?", "SELECT COUNT(*) FROM Customer WHERE PostalCode IS NULL;"),
    ("Combien de pistes n'ont pas de compositeur renseigné ?", "SELECT COUNT(*) FROM Track WHERE Composer IS NULL;"),
    ("Combien de pistes ont un compositeur renseigné ?", "SELECT COUNT(*) FROM Track WHERE Composer IS NOT NULL;"),
    ("Combien de factures n'ont pas d'état de facturation renseigné ?", "SELECT COUNT(*) FROM Invoice WHERE BillingState IS NULL;"),
    ("Combien de factures ont un état de facturation renseigné ?", "SELECT COUNT(*) FROM Invoice WHERE BillingState IS NOT NULL;"),
    ("Quels employés n'ont pas de supérieur hiérarchique ? Donne leur prénom et leur nom.",
     "SELECT FirstName, LastName FROM Employee WHERE ReportsTo IS NULL;"),
    ("Combien d'employés ont un supérieur hiérarchique ?", "SELECT COUNT(*) FROM Employee WHERE ReportsTo IS NOT NULL;"),
]:
    add("simple", qs, sql)

for w in ["Live", "Best", "Blues", "Love", "Rock", "Symphony", "Collection"]:
    add("simple", f"Quels albums ont un titre contenant le mot '{w}' ?", f"SELECT Title FROM Album WHERE Title LIKE '%{w}%' ORDER BY Title;")
    add("simple", f"Combien d'albums ont un titre contenant le mot '{w}' ?", f"SELECT COUNT(*) FROM Album WHERE Title LIKE '%{w}%';")

for (title,) in rows("SELECT DISTINCT Title FROM Employee"):
    if ok_entity(title):
        add("simple", f"Quels employés ont le titre '{title}' ? Donne leur prénom et leur nom.",
            f"SELECT FirstName, LastName FROM Employee WHERE Title = '{esc(title)}' ORDER BY LastName, FirstName;")
for y in [2003, 2004]:
    add("simple", f"Quels employés ont été embauchés avant le 1er janvier {y} ? Donne leur prénom, leur nom et leur date d'embauche.",
        f"SELECT FirstName, LastName, HireDate FROM Employee WHERE HireDate < '{y}-01-01' ORDER BY HireDate;")
for y in [2002, 2004]:
    add("simple", f"Quels employés ont été embauchés après le 1er janvier {y} ? Donne leur prénom, leur nom et leur date d'embauche.",
        f"SELECT FirstName, LastName, HireDate FROM Employee WHERE HireDate > '{y}-01-01' ORDER BY HireDate;")
for (city,) in sample(rows("SELECT DISTINCT City FROM Customer"), 18):
    if ok_entity(city):
        add("simple", f"Quels clients habitent à {city} ? Donne leur prénom et leur nom.",
            f"SELECT FirstName, LastName FROM Customer WHERE City = '{esc(city)}' ORDER BY LastName, FirstName;")

# ================================================================ JOINTURES (noms de tables complets, jamais T1/T2)
artists = [r[0] for r in rows("SELECT DISTINCT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId")]
for a in sample([x for x in artists if ok_entity(x)], 22):
    add("jointure", f"Quels sont les titres des albums de l'artiste {a} ?",
        f"SELECT Album.Title FROM Album JOIN Artist ON Album.ArtistId = Artist.ArtistId WHERE Artist.Name = '{esc(a)}' ORDER BY Album.Title;")
    add("jointure", f"Combien d'albums l'artiste {a} a-t-il sortis ?",
        f"SELECT COUNT(*) FROM Album JOIN Artist ON Album.ArtistId = Artist.ArtistId WHERE Artist.Name = '{esc(a)}';")
    add("jointure", f"Combien de pistes l'artiste {a} a-t-il dans la base ?",
        f"SELECT COUNT(*) FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId JOIN Artist ON Album.ArtistId = Artist.ArtistId WHERE Artist.Name = '{esc(a)}';")

uniq_albums = [r[0] for r in rows("SELECT Title FROM Album GROUP BY Title HAVING COUNT(*) = 1")]
mid_albums = [t for t in uniq_albums if 3 <= rows(f"SELECT COUNT(*) FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId WHERE Album.Title = '{esc(t)}'")[0][0] <= 15]
for t in sample([x for x in mid_albums if ok_entity(x)], 20):
    add("jointure", f"Quelles pistes contient l'album '{t}' ?",
        f"SELECT Track.Name FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId WHERE Album.Title = '{esc(t)}' ORDER BY Track.Name;")
    add("jointure", f"Combien de pistes contient l'album '{t}' ?",
        f"SELECT COUNT(*) FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId WHERE Album.Title = '{esc(t)}';")
for t in sample([x for x in uniq_albums if ok_entity(x)], 20):
    add("jointure", f"Quel artiste a sorti l'album '{t}' ?",
        f"SELECT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId WHERE Album.Title = '{esc(t)}';")

customers = [r for r in rows("SELECT FirstName, LastName FROM Customer") if ok_entity(*r)]
for fn, ln in sample(customers, 20):
    add("jointure", f"Donne le numéro et le total de chacune des factures du client {fn} {ln}.",
        f"SELECT Invoice.InvoiceId, Invoice.Total FROM Invoice JOIN Customer ON Invoice.CustomerId = Customer.CustomerId "
        f"WHERE Customer.FirstName = '{esc(fn)}' AND Customer.LastName = '{esc(ln)}' ORDER BY Invoice.InvoiceId;")
for fn, ln in sample(customers, 15):
    add("jointure", f"Qui est le conseiller du client {fn} {ln} ? Donne son prénom et son nom.",
        f"SELECT Employee.FirstName, Employee.LastName FROM Customer JOIN Employee ON Customer.SupportRepId = Employee.EmployeeId "
        f"WHERE Customer.FirstName = '{esc(fn)}' AND Customer.LastName = '{esc(ln)}';")

genres = [r[0] for r in rows("SELECT Name FROM Genre")]
for g in genres:
    if not ok_entity(g):
        continue
    add("jointure", f"Quelles pistes appartiennent au genre {g} ?",
        f"SELECT Track.Name FROM Track JOIN Genre ON Track.GenreId = Genre.GenreId WHERE Genre.Name = '{esc(g)}' ORDER BY Track.Name;")
    add("jointure", f"Combien de pistes appartiennent au genre {g} ?",
        f"SELECT COUNT(*) FROM Track JOIN Genre ON Track.GenreId = Genre.GenreId WHERE Genre.Name = '{esc(g)}';")
    add("jointure", f"Quels artistes ont au moins une piste du genre {g} ?",
        f"SELECT DISTINCT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId JOIN Track ON Track.AlbumId = Album.AlbumId "
        f"JOIN Genre ON Genre.GenreId = Track.GenreId WHERE Genre.Name = '{esc(g)}' ORDER BY Artist.Name;")

uniq_pl = [r[0] for r in rows("SELECT Name FROM Playlist GROUP BY Name HAVING COUNT(*) = 1")]
for p in sample([x for x in uniq_pl if ok_entity(x)], 14):
    add("jointure", f"Quelles pistes figurent dans la playlist '{p}' ?",
        f"SELECT Track.Name FROM Track JOIN PlaylistTrack ON Track.TrackId = PlaylistTrack.TrackId JOIN Playlist ON Playlist.PlaylistId = PlaylistTrack.PlaylistId "
        f"WHERE Playlist.Name = '{esc(p)}' ORDER BY Track.Name;")
    add("jointure", f"Combien de pistes la playlist '{p}' contient-elle ?",
        f"SELECT COUNT(*) FROM PlaylistTrack JOIN Playlist ON Playlist.PlaylistId = PlaylistTrack.PlaylistId WHERE Playlist.Name = '{esc(p)}';")

uniq_tr = [r[0] for r in rows("SELECT Name FROM Track GROUP BY Name HAVING COUNT(*) = 1")]
for t in sample([x for x in uniq_tr if ok_entity(x)], 22):
    add("jointure", f"Quel est le genre de la piste '{t}' ?",
        f"SELECT Genre.Name FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId WHERE Track.Name = '{esc(t)}';")
for t in sample([x for x in uniq_tr if ok_entity(x)], 10):
    add("jointure", f"Quel est le type de média de la piste '{t}' ?",
        f"SELECT MediaType.Name FROM MediaType JOIN Track ON Track.MediaTypeId = MediaType.MediaTypeId WHERE Track.Name = '{esc(t)}';")
    add("jointure", f"Quel est le nom de l'artiste de la piste '{t}' ?",
        f"SELECT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId JOIN Track ON Track.AlbumId = Album.AlbumId WHERE Track.Name = '{esc(t)}';")

sold_artists = [r[0] for r in rows("SELECT DISTINCT Artist.Name FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId "
                                   "JOIN Track ON Track.AlbumId = Album.AlbumId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId")]
for a in sample([x for x in sold_artists if ok_entity(x)], 16):
    add("jointure", f"Quels clients ont acheté au moins une piste de l'artiste {a} ? Donne leur prénom et leur nom.",
        f"SELECT DISTINCT Customer.FirstName, Customer.LastName FROM Customer JOIN Invoice ON Invoice.CustomerId = Customer.CustomerId "
        f"JOIN InvoiceLine ON InvoiceLine.InvoiceId = Invoice.InvoiceId JOIN Track ON Track.TrackId = InvoiceLine.TrackId "
        f"JOIN Album ON Album.AlbumId = Track.AlbumId JOIN Artist ON Artist.ArtistId = Album.ArtistId "
        f"WHERE Artist.Name = '{esc(a)}' ORDER BY Customer.LastName, Customer.FirstName;")

# auto-jointure : on sélectionne les colonnes du MANAGER, avec des alias explicites
for fn, ln in rows("SELECT FirstName, LastName FROM Employee WHERE ReportsTo IS NOT NULL"):
    if not ok_entity(fn, ln):
        continue
    for qs in [f"Qui est le supérieur hiérarchique de {fn} {ln} ? Donne son prénom et son nom.",
               f"Quel est le nom du manager de {fn} {ln} ? Donne son prénom et son nom."]:
        add("jointure", qs,
            f"SELECT Manager.FirstName, Manager.LastName FROM Employee AS Emp JOIN Employee AS Manager ON Emp.ReportsTo = Manager.EmployeeId "
            f"WHERE Emp.FirstName = '{esc(fn)}' AND Emp.LastName = '{esc(ln)}';")

for i in [12, 27, 64, 150, 301, 398]:
    add("jointure", f"Quelles pistes ont été achetées dans la facture numéro {i} ?",
        f"SELECT Track.Name FROM Track JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId WHERE InvoiceLine.InvoiceId = {i} ORDER BY Track.Name;")

# ================================================================ REGROUPEMENTS ET AGRÉGATS
def topn(question_fmt, base_sql, ns):
    for n in ns:
        if tie_free(base_sql, n):
            add("agrégat", question_fmt.format(n=n), base_sql + f" LIMIT {n};")
        else:
            rejected["égalité au rang demandé"] += 1


topn("Quels sont les {n} genres qui ont le plus de pistes ? Donne le nom du genre et le nombre de pistes.",
     "SELECT Genre.Name, COUNT(*) AS nb_pistes FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId GROUP BY Genre.GenreId ORDER BY nb_pistes DESC, Genre.Name", [2, 3, 4, 5, 6])
topn("Quels sont les {n} artistes qui ont le plus d'albums ? Donne le nom de l'artiste et le nombre d'albums.",
     "SELECT Artist.Name, COUNT(*) AS nb_albums FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId GROUP BY Artist.ArtistId ORDER BY nb_albums DESC, Artist.Name", [3, 4, 5, 6, 8, 10])
topn("Quelles sont les {n} playlists qui contiennent le plus de pistes ? Donne le nom de la playlist et le nombre de pistes.",
     "SELECT Playlist.Name, COUNT(*) AS nb_pistes FROM Playlist JOIN PlaylistTrack ON PlaylistTrack.PlaylistId = Playlist.PlaylistId GROUP BY Playlist.PlaylistId ORDER BY nb_pistes DESC, Playlist.Name", [2, 3, 5])
topn("Quels sont les {n} genres les plus vendus, en quantité ? Donne le nom du genre et la quantité vendue.",
     "SELECT Genre.Name, SUM(InvoiceLine.Quantity) AS qte FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY qte DESC, Genre.Name", [2, 3, 4, 5])
topn("Quels sont les {n} artistes dont les pistes ont été le plus vendues, en quantité ? Donne le nom de l'artiste et la quantité.",
     "SELECT Artist.Name, SUM(InvoiceLine.Quantity) AS qte FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId JOIN Track ON Track.AlbumId = Album.AlbumId "
     "JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Artist.ArtistId ORDER BY qte DESC, Artist.Name", [3, 5])
topn("Quels sont les {n} pays de facturation qui ont généré le plus de ventes ? Donne le pays et le total.",
     "SELECT BillingCountry, SUM(Total) AS total_ventes FROM Invoice GROUP BY BillingCountry ORDER BY total_ventes DESC", [2, 3, 4])

for k in [2, 3, 4]:
    add("agrégat", f"Quels pays comptent plus de {k} clients ? Donne le pays et le nombre de clients.",
        f"SELECT Country, COUNT(*) AS nb FROM Customer GROUP BY Country HAVING COUNT(*) > {k} ORDER BY nb DESC, Country;")
for k in [3, 4, 6]:
    add("agrégat", f"Quels artistes ont au moins {k} albums ? Donne le nom de l'artiste et le nombre d'albums.",
        f"SELECT Artist.Name, COUNT(*) AS nb FROM Artist JOIN Album ON Album.ArtistId = Artist.ArtistId GROUP BY Artist.ArtistId HAVING COUNT(*) >= {k} ORDER BY nb DESC, Artist.Name;")
for n in [40, 42, 44]:
    add("agrégat", f"Quels clients ont dépensé plus de {n} au total ? Donne leur prénom, leur nom et le total.",
        f"SELECT Customer.FirstName, Customer.LastName, SUM(Invoice.Total) AS total FROM Customer JOIN Invoice ON Invoice.CustomerId = Customer.CustomerId "
        f"GROUP BY Customer.CustomerId HAVING SUM(Invoice.Total) > {n} ORDER BY total DESC, Customer.LastName;")

for qs, sql in [
    ("Quel est le chiffre d'affaires total par année ?", "SELECT strftime('%Y', InvoiceDate) AS annee, SUM(Total) AS chiffre_affaires FROM Invoice GROUP BY annee ORDER BY annee;"),
    ("Combien de factures y a-t-il par pays de facturation ?", "SELECT BillingCountry, COUNT(*) AS nb FROM Invoice GROUP BY BillingCountry ORDER BY nb DESC, BillingCountry;"),
    ("Quel est le montant moyen d'une facture par pays de facturation ?", "SELECT BillingCountry, AVG(Total) AS moyenne FROM Invoice GROUP BY BillingCountry ORDER BY BillingCountry;"),
    ("Combien de pistes y a-t-il pour chaque type de média ?", "SELECT MediaType.Name, COUNT(*) AS nb FROM MediaType JOIN Track ON Track.MediaTypeId = MediaType.MediaTypeId GROUP BY MediaType.MediaTypeId ORDER BY MediaType.Name;"),
    ("Quelle est la durée moyenne des pistes par type de média, en minutes ?", "SELECT MediaType.Name, AVG(Track.Milliseconds) / 60000.0 AS minutes FROM MediaType JOIN Track ON Track.MediaTypeId = MediaType.MediaTypeId GROUP BY MediaType.MediaTypeId ORDER BY MediaType.Name;"),
    ("Combien de clients suit chaque conseiller ? Donne son prénom, son nom et le nombre de clients.", "SELECT Employee.FirstName, Employee.LastName, COUNT(*) AS nb_clients FROM Employee JOIN Customer ON Customer.SupportRepId = Employee.EmployeeId GROUP BY Employee.EmployeeId ORDER BY nb_clients DESC, Employee.LastName;"),
    ("Quel est le chiffre d'affaires par genre ? Donne le nom du genre et le total.", "SELECT Genre.Name, SUM(InvoiceLine.UnitPrice * InvoiceLine.Quantity) AS total FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY total DESC, Genre.Name;"),
    ("Combien de ventes (lignes de facture) y a-t-il par genre ?", "SELECT Genre.Name, COUNT(*) AS nb FROM Genre JOIN Track ON Track.GenreId = Genre.GenreId JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Genre.GenreId ORDER BY nb DESC, Genre.Name;"),
]:
    add("agrégat", qs, sql)
if tie_free("SELECT Track.Name, SUM(InvoiceLine.Quantity) AS qte FROM Track JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Track.TrackId ORDER BY qte DESC, Track.Name", 1):
    add("agrégat", "Quelle est la piste la plus vendue, en quantité ?", "SELECT Track.Name, SUM(InvoiceLine.Quantity) AS qte FROM Track JOIN InvoiceLine ON InvoiceLine.TrackId = Track.TrackId GROUP BY Track.TrackId ORDER BY qte DESC, Track.Name LIMIT 1;")
for t in sample([x for x in mid_albums if ok_entity(x)], 10):
    add("agrégat", f"Quelle est la durée totale, en minutes, de l'album '{t}' ?",
        f"SELECT SUM(Track.Milliseconds) / 60000.0 AS minutes FROM Track JOIN Album ON Track.AlbumId = Album.AlbumId WHERE Album.Title = '{esc(t)}';")

# ================================================================ découpage entraînement / validation
rng.shuffle(pairs)
cut = int(len(pairs) * 0.9)
train, val = pairs[:cut], pairs[cut:]
(HERE / "train_pairs.json").write_text(json.dumps(train, ensure_ascii=False, indent=1), encoding="utf-8")
(HERE / "val_pairs.json").write_text(json.dumps(val, ensure_ascii=False, indent=1), encoding="utf-8")

assert not any(norm(p["question"]) in TEST_Q or norm(p["sql"]) in TEST_SQL for p in pairs), "fuite vers le jeu de test !"
assert not any(re.search(r"\bT[1-9]\b", p["sql"]) for p in pairs), "alias anonyme dans le SQL"
print(f"{len(pairs)} paires valides : {len(train)} entraînement, {len(val)} validation")
print("par niveau :", dict(Counter(p["niveau"] for p in pairs)))
print("rejetées   :", dict(rejected))
print("aucune fuite vers les 40 questions de test, aucun alias T1/T2")
