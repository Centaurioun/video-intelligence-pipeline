"""Space out similar cards within bounded semantic rank bands."""
from .personal_visual_comparison import _distances, _visual_card


def _card_limit(alternatives):
    return 8 * min(3, alternatives)


def _diversify(inspect, hits, alternatives=1):
    result = hits.copy()
    compared = 0
    for start in range(0, min(len(hits), _card_limit(alternatives)), 8):
        batch, count = _rank_batch(inspect, hits[start:start + 8])
        result[start:start + 8] = batch
        compared += count
    return result, compared


def _rank_batch(inspect, hits):
    # Preserve every source and the leading semantic match. Unavailable cards
    # retain their positions. Limit the effect of outliers and rank displacement.
    cards = {i: card for i, h in enumerate(hits[:8])
             if (card := _visual_card(inspect, h)) is not None}
    order = list(cards)
    if len(order) < 3:
        return hits, len(order)
    selected = [order[0]]
    remaining = order[1:]
    while remaining:
        def priority(i):
            nearest = min(_distances(cards[i], cards[j])[1] for j in selected)
            return min(nearest, 0.30) - 0.025 * i
        chosen = max(remaining, key=priority)
        selected.append(chosen)
        remaining.remove(chosen)
    result = hits.copy()
    for slot, original in zip(order, selected, strict=True):
        result[slot] = hits[original]
    return result, len(order)
