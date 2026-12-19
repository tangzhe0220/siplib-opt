"""Synthetic first-match lookup. Include construction of the index in each call."""

import random


def prepare(case, seed):
    rng = random.Random(seed)
    n, q = {"small": (128, 1), "default": (4096, 256), "large": (16384, 512)}[case]
    return [rng.randrange(n) for _ in range(n)], [rng.randrange(n) for _ in range(q)]


def baseline(data):
    keys, queries = data
    result = []
    for key in queries:
        try:
            result.append(keys.index(key))
        except ValueError:
            result.append(-1)
    return result


def candidate(data):
    keys, queries = data
    first = {}
    for pos, key in enumerate(keys):
        first.setdefault(key, pos)
    return [first.get(key, -1) for key in queries]
