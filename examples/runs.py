"""Offline check for a local native library built from runs.rs."""

import ctypes
import os
import random

_count = ctypes.CDLL(os.environ["SIPLIB_RUNS_LIBRARY"]).count_runs
_count.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
_count.restype = ctypes.c_size_t


def prepare(case, seed):
    size = {"empty": 0, "small": 7, "default": 65537}[case]
    return random.Random(seed).choices([0, 1, 0, 255, 2], k=size)


def baseline(data):
    runs = 0
    inside = False
    for value in data:
        active = value != 0
        runs += int(active and not inside)
        inside = active
    return runs


def candidate(data):
    # Conversion cost belongs in the timed call. Embedded zeroes use explicit length.
    buffer = bytes(data)
    return _count(buffer, len(buffer))
