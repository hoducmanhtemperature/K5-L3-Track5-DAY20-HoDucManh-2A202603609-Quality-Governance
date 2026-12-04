from collections import defaultdict


def group_by_key(events):
    groups = defaultdict(list)
    for event in events:
        groups[event.key].append(event)
    return groups


def latest_by_seq(events):
    """Select the highest source sequence per order independent of arrival order."""
    latest = {}
    for event in events:
        if event.order_id not in latest or event.source_seq > latest[event.order_id].source_seq:
            latest[event.order_id] = event
    return [latest[key] for key in sorted(latest)]
