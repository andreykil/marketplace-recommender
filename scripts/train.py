"""Rebuild the catalog, item-kNN weights and holdout metrics using the bundled UCI archive."""
import csv
from collections import defaultdict
from io import TextIOWrapper
import json
from pathlib import Path
from zipfile import ZipFile

from app.ranking import fit, recommend

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ["Брюки", "Юбки", "Блузки", "Распродажа"]
COLOURS = ["бежевый", "чёрный", "синий", "коричневый", "бордовый", "серый", "зелёный",
           "тёмно-синий", "разноцветный", "оливковый", "розовый", "красный", "фиолетовый", "белый"]


def load():
    sessions = defaultdict(list)
    catalog = {}
    session_months = {}
    with ZipFile(ROOT / "data/uci_clickstream.zip") as archive:
        with archive.open("e-shop clothing 2008.csv") as data:
            for row in csv.DictReader(TextIOWrapper(data, encoding="ascii"), delimiter=";"):
                item = row["page 2 (clothing model)"]
                session = row["session ID"]
                month = int(row["month"])
                session_months[session] = min(session_months.get(session, month), month)
                sessions[session].append((int(row["order"]), item))
                catalog.setdefault(item, {
                    "id": item, "category": CATEGORIES[int(row["page 1 (main category)"]) - 1],
                    "colour": COLOURS[int(row["colour"]) - 1],
                })
    train, test = [], []
    for session, clicks in sessions.items():
        sequence = [item for _, item in sorted(clicks)]
        (train if session_months[session] < 8 else test).append(sequence)
    return catalog, train, test


def evaluate(sessions, neighbors, popular):
    hits = baseline_hits = evaluated = 0
    for session in sessions:
        target = session[-1]
        history = list(dict.fromkeys(reversed(session[:-1])))
        if not history or target in history:
            continue
        model_top, _ = recommend(history, neighbors, popular)
        seen = set(history)
        baseline_top = [item for item in popular if item not in seen][:10]
        hits += target in model_top
        baseline_hits += target in baseline_top
        evaluated += 1
    return {"evaluated_sessions": evaluated, "item_knn_hits": hits, "popularity_hits": baseline_hits,
            "item_knn_hit_rate_at_10": round(hits / evaluated, 5),
            "popularity_hit_rate_at_10": round(baseline_hits / evaluated, 5)}


def main():
    catalog, train, test = load()
    neighbors, views = fit(train)
    popular = sorted(catalog, key=lambda item: (-views[item], item))
    for item in catalog:
        catalog[item]["views"] = views[item]
    metrics = {
        "train_sessions": len(train), "test_sessions": len(test),
        "train_clicks": sum(map(len, train)), "test_clicks": sum(map(len, test)),
        "products": len(catalog), **evaluate(test, neighbors, popular),
    }
    for name, value in [("catalog", [catalog[i] for i in sorted(catalog)]),
                        ("item_knn", neighbors), ("metrics", metrics)]:
        path = ROOT / "model" / f"{name}.json"
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2 if name != "item_knn" else None,
                                   sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
