"""Group candidate windows using exact source durations."""
from fractions import Fraction


def selection_groups(hits, seconds, alternatives, diverse):
    baseline = _group_hits(hits, seconds, alternatives)
    if diverse and len(baseline) > 1:
        return _balanced_groups(hits, seconds, baseline)
    return baseline


def _group_hits(hits, seconds, alternatives):
    groups, indices, duration = [], [], Fraction()
    for index, hit in enumerate(hits):
        indices.append(index)
        duration += _duration(hit)
        if duration >= seconds:
            groups.append(dict(indices=indices, available_seconds=float(duration)))
            indices, duration = [], Fraction()
            if len(groups) == alternatives:
                break
    return groups


def _duration(hit):
    return Fraction((hit["end_pts_exclusive"] - hit["start_pts"]) * hit["timebase_num"],
                    hit["timebase_den"])


def _balanced_groups(hits, seconds, baseline):
    """Distribute strong seeds across alternatives without losing complete groups."""
    totals = [Fraction() for _ in baseline]
    groups = [[] for _ in baseline]
    for index, hit in enumerate(hits):
        slot = min(range(len(groups)), key=totals.__getitem__)
        groups[slot].append(index)
        totals[slot] += _duration(hit)
        if min(totals) >= seconds:
            return [dict(indices=group, available_seconds=float(total))
                    for group, total in zip(groups, totals, strict=True)]
    return baseline
