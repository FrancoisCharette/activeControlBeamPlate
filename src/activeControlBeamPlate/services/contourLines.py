"""Contour lines of a field sampled on a grid, by marching squares, and the levels to draw.

For the plate's displacement maps (Figures 7.16 to 7.31): the levels are
evenly spaced and placed symmetrically about zero, with a band centred on
zero - so where the plate barely moves, near a clamped edge or a nodal line,
round-off does not draw lines of its own. Each line comes back as
segments between points in grid units (column, row), for the interface to
scale to its own drawing.
"""

from __future__ import annotations

import numpy as np

# The cell's corners, in order round it, and which pair of corners each edge joins.
corners = ((0, 0), (0, 1), (1, 1), (1, 0))  # (row, column) offsets
edges = ((0, 1), (1, 2), (2, 3), (3, 0))


def contourLevels(values: np.ndarray, bands: int = 13) -> np.ndarray:
    """Band edges from -top to top, top the largest |value|: an odd number of bands, the
    middle one centred on zero."""
    top = float(np.max(np.abs(values))) if np.size(values) else 0.0
    if not top > 0:
        return np.zeros(1)
    half = max(1, bands // 2)
    return np.linspace(-top, top, 2 * half + 2)


def contourSegments(values: np.ndarray, level: float) -> np.ndarray:
    """Segments where `values` (rows, columns) crosses `level`: shape (n, 2, 2), points (x, y).

    x is the column, y the row, both in grid units and interpolated linearly
    along the cell's edges. A saddle cell - two corners above, two below,
    opposite - is cut both ways, by its corners' order.
    """
    values = np.asarray(values, dtype=float)
    rows, columns = values.shape
    if rows < 2 or columns < 2:
        return np.empty((0, 2, 2))
    above = values > level
    cellCorners = [values[r:rows - 1 + r, c:columns - 1 + c] for r, c in corners]
    cellAbove = [above[r:rows - 1 + r, c:columns - 1 + c] for r, c in corners]
    row, column = np.mgrid[0:rows - 1, 0:columns - 1]
    crossings = []  # per edge: (crossed, x, y)
    for first, second in edges:
        a, b = cellCorners[first], cellCorners[second]
        crossed = cellAbove[first] != cellAbove[second]
        with np.errstate(divide="ignore", invalid="ignore"):
            fraction = np.where(crossed, (level - a) / (b - a), 0.0)
        (r0, c0), (r1, c1) = corners[first], corners[second]
        x = column + c0 + fraction * (c1 - c0)
        y = row + r0 + fraction * (r1 - r0)
        crossings.append((crossed, x, y))
    segments = []
    # Joined in order round the cell: two crossings make one segment, four make two.
    count = sum(crossed.astype(int) for crossed, _, _ in crossings)
    for cell in zip(*np.nonzero(count), strict=True):
        points = [(x[cell], y[cell]) for crossed, x, y in crossings if crossed[cell]]
        for start in range(0, len(points) - 1, 2):
            segments.append((points[start], points[start + 1]))
    return np.array(segments, dtype=float).reshape(-1, 2, 2)
