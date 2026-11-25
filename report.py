"""Étape 6 : présentation des résultats par niveau de difficulté + analyse des erreurs.
    python report.py          # lit results_*.json (vraie évaluation)
    python report.py --mock   # lit results_*_mock.json
Produit : rapport.md (tableaux, catégories d'erreurs, liste des échecs) et comparaison.png (graphique)."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
CONFIGS = ["zero_shot", "zero_shot_correction", "few_shot", "few_shot_correction"]
LABELS = {"zero_shot": "Sans exemples", "zero_shot_correction": "Sans exemples + correction", "few_shot": "3 exemples", "few_shot_correction": "3 exemples + correction"}
LEVELS = ["simple", "jointure", "agrégat"]


def categorize(r: dict):
    """Catégorie d'erreur déterminée automatiquement (à compléter par une analyse manuelle)."""
    s, d = r["statut"], (r["detail"] or "").lower()
    if s == "correct":
        return None
    if s == "refusee":
        return "Requête refusée (pas un SELECT)"
    if s == "erreur_sql":
        for key, label in (("no such column", "Colonne inexistante"), ("no such table", "Table inexistante"),
                           ("syntax error", "Erreur de syntaxe"), ("ambiguous", "Colonne ambiguë"),
                           ("interrupted", "Requête trop longue (timeout)")):
            if key in d:
                return label
        return "Autre erreur SQL"
    m = re.search(r"attendu (\d+)x(\d+), obtenu (\d+)x(\d+)", d)
    if m:
        rr, rc, gr, gc = map(int, m.groups())
        if gr == 0:
            return "Résultat vide (filtre ou jointure erronés)"
        if gc != rc:
            return "Mauvaises colonnes sélectionnées"
        if gr != rr:
            return "Mauvais nombre de lignes (filtre, jointure ou agrégat)"
    return "Valeurs différentes (même forme)"


def accuracy(results):
    out = {}
    for lvl in LEVELS:
        sub = [r for r in results if r["niveau"] == lvl]
        out[lvl] = (sum(r["statut"] == "correct" for r in sub), len(sub))
    out["TOTAL"] = (sum(r["statut"] == "correct" for r in results), len(results))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true")
    suffix = "_mock" if ap.parse_args().mock else ""

    data = {}
    for c in CONFIGS:
        p = HERE / f"results_{c}{suffix}.json"
        if p.exists():
            data[c] = json.loads(p.read_text(encoding="utf-8"))
    if not data:
        raise SystemExit("Aucun fichier results_*.json : lance d'abord python evaluate.py --config all")

    md = ["# Résultats Text-to-SQL sur Chinook", "",
          "## Exactitude d'exécution par niveau de difficulté", "",
          "| Configuration | Simple (15) | Jointure (15) | Agrégat (10) | Total (40) |", "|---|---|---|---|---|"]
    acc = {c: accuracy(r) for c, r in data.items()}
    for c, a in acc.items():
        cells = [f"{a[k][0]}/{a[k][1]} ({100 * a[k][0] / max(a[k][1], 1):.0f} %)" for k in LEVELS + ["TOTAL"]]
        md.append(f"| {LABELS[c]} | " + " | ".join(cells) + " |")

    for c in ("zero_shot_correction", "few_shot_correction"):
        if c in data:
            saved = [x for x in data[c] if x["statut"] == "correct" and x["tentatives"] > 1]
            md += ["", f"Boucle de correction ({LABELS[c]}) : **{len(saved)}** question(s) sauvée(s) : "
                   + (", ".join(f"Q{x['id']}" for x in saved) or "aucune") + "."]

    best = "few_shot_correction" if "few_shot_correction" in data else list(data)[-1]
    fails = [r for r in data[best] if r["statut"] != "correct"]
    cats = Counter(categorize(r) for r in fails)
    md += ["", f"## Analyse des erreurs ({LABELS[best]})", "", "| Type d'erreur | Nombre |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in cats.most_common()] or ["| (aucune erreur) | 0 |"]
    md += ["", "## Détail des échecs", ""]
    for r in fails:
        md += [f"### Q{r['id']} [{r['niveau']}] — {categorize(r)}", f"- Question : {r['question']}",
               f"- Requête de référence : `{r['sql_ref']}`", f"- Requête générée : `{r['sql_gen']}`",
               f"- Détail : {r['detail'][:200]}", f"- Essais utilisés : {r['tentatives']}",
               "- Analyse manuelle : _à compléter_", ""]
    (HERE / f"rapport{suffix}.md").write_text("\n".join(md), encoding="utf-8")

    # graphique : exactitude par niveau et par configuration
    fig, ax = plt.subplots(figsize=(8, 4.5))
    w = 0.8 / len(data)
    for i, (c, a) in enumerate(acc.items()):
        vals = [100 * a[k][0] / max(a[k][1], 1) for k in LEVELS + ["TOTAL"]]
        bars = ax.bar([x + i * w for x in range(4)], vals, w, label=LABELS[c])
        ax.bar_label(bars, fmt="%.0f", fontsize=8)
    ax.set_xticks([x + w * (len(data) - 1) / 2 for x in range(4)])
    ax.set_xticklabels(["Simple", "Jointure", "Agrégat", "Total"])
    ax.set_ylabel("Exactitude d'exécution (%)"); ax.set_ylim(0, 110)
    ax.set_title("Text-to-SQL sur Chinook : résultats par niveau"); ax.legend()
    fig.tight_layout(); fig.savefig(HERE / f"comparaison{suffix}.png", dpi=150)
    print(f"→ rapport{suffix}.md et comparaison{suffix}.png générés")
    print("\n".join(md[:12]))


if __name__ == "__main__":
    main()
