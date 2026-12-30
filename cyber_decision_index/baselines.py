"""Input-blind baselines for grouped units, fitted only to frozen labels."""

from collections import Counter
from itertools import product

from .suite import question


def group_baselines(suite, units, guard):
    """Score constant labels, positions and positions conditional on option count.

    Exact group success is an intersection of matching strategies. A guard
    context gives half its weight to its edges and half to the whole context.
    """
    label, position, by_size = Counter(), Counter(), Counter()
    sizes = set()
    for _, members in units:
        matches = []
        for key, gold in members:
            options = tuple(question(suite.requests[key])[1]["criteria"])
            sizes.add(len(options))
            # Bound the strategy space before enumerating any combinations.
            if len(sizes) > 2 or len(options) > 16:
                raise ValueError("Unversioned grouped option schema")
            matches.append((set(gold), {options.index(x) for x in gold}, len(options)))

        def credit(items, weight):
            labels, positions, _arities = zip(*items)
            for x in set.intersection(*labels):
                label[x] += weight
            for x in set.intersection(*positions):
                position[x] += weight
            # One constant position per option count, shared across every task input.
            possible = {}
            for _, hits, size in items:
                possible[size] = possible.get(size, hits) & hits
            for picks in product(*(sorted(possible[k]) for k in sorted(possible))):
                by_size[tuple(zip(sorted(possible), picks))] += weight

        credit(matches, 0.5 if guard else 1.0)
        if guard:
            edges = suite.edges[tuple(k[1] for k, _ in members)]
            for i, j in edges:
                credit([matches[i], matches[j]], 0.5 / len(edges))

    best = 0
    for picks in product(*(range(k) for k in sorted(sizes))):
        policy = dict(zip(sorted(sizes), picks))
        best = max(
            best, sum(v for key, v in by_size.items() if all(policy[k] == i for k, i in key))
        )
    return {
        "constant_label": max(label.values(), default=0) / len(units),
        "constant_position": max(position.values(), default=0) / len(units),
        "position_by_arity": best / len(units),
    }
