"""Étape 5 : les 3 exemples (few-shot) ajoutés au prompt : un par niveau de difficulté.
Ils ne figurent PAS parmi les 40 questions de test, pour ne pas fausser l'évaluation."""

EXAMPLES = [
    {   # une seule table
        "question": "Combien d'employés travaillent à Calgary ?",
        "sql": "SELECT COUNT(*) FROM Employee WHERE City = 'Calgary';",
    },
    {   # jointures (chaîne de 3 tables)
        "question": "Quel est le nom de l'artiste de la piste 'Princess of the Dawn' ?",
        "sql": ("SELECT Artist.Name FROM Artist "
                "JOIN Album ON Album.ArtistId = Artist.ArtistId "
                "JOIN Track ON Track.AlbumId = Album.AlbumId "
                "WHERE Track.Name = 'Princess of the Dawn';"),
    },
    {   # regroupement + agrégat
        "question": "Quel est le prix moyen des pistes pour chaque type de média ?",
        "sql": ("SELECT MediaType.Name, AVG(Track.UnitPrice) FROM MediaType "
                "JOIN Track ON Track.MediaTypeId = MediaType.MediaTypeId "
                "GROUP BY MediaType.MediaTypeId ORDER BY MediaType.Name;"),
    },
]

if __name__ == "__main__":
    from db import get_connection
    from executor import run_query
    conn = get_connection()
    for ex in EXAMPLES:
        df, err = run_query(conn, ex["sql"])
        print("OK " if err is None and len(df) else "ERREUR", ex["question"], "->", None if df is None else df.shape, err or "")
