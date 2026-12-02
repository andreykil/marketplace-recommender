"""Item-based collaborative filtering on binary session–product interactions."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt


def fit(sessions, neighbors=40):
    frequency = Counter()
    together = defaultdict(Counter)
    popularity = Counter()
    for session in sessions:
        unique = sorted(set(session))
        frequency.update(unique)
        popularity.update(session)
        for left, right in combinations(unique, 2):
            together[left][right] += 1
            together[right][left] += 1
    similarities = {}
    for item in sorted(frequency):
        scores = [
            (other, round(count / sqrt(frequency[item] * frequency[other]), 8))
            for other, count in together[item].items()
        ]
        similarities[item] = sorted(scores, key=lambda pair: (-pair[1], pair[0]))[:neighbors]
    return similarities, popularity


def recommend(history, similarities, popular, limit=10):
    """History is ordered from the latest distinct view to the oldest."""
    seen = set(history)
    scores = Counter()
    for position, item in enumerate(history[:5]):
        for other, similarity in similarities.get(item, []):
            if other not in seen:
                scores[other] += similarity / (position + 1)
    ranked = sorted(scores, key=lambda item: (-scores[item], item))[:limit]
    strategy = "item_knn" if ranked else "popular"
    if len(ranked) < limit:
        excluded = seen.union(ranked)
        ranked.extend(item for item in popular if item not in excluded)
    return ranked[:limit], strategy
