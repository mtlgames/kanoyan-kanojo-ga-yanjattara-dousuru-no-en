"""gfx.unique gives what np.unique(axis=0) gives, order included: the palette in the shipped pictures depends on it."""
import numpy as np

import gfx


def test_unique_matches_numpy():
    rng = np.random.default_rng(1)
    for n in (0, 1, 5000):
        rows = rng.choice(np.array([0, 1, 127, 128, 255], "uint8"), (n, 4))
        got = gfx.unique(rows)
        want = np.unique(rows, axis=0, return_inverse=True, return_counts=True)
        assert all(np.array_equal(g, np.reshape(w, g.shape)) for g, w in zip(got, want, strict=True))
