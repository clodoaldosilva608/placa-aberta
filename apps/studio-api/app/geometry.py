"""Geometria pura do motor de cena (sem supervision/OpenCV)."""
from __future__ import annotations

Point = tuple[float, float]


def point_on_segment(p: Point, a: Point, b: Point, eps: float = 1e-9) -> bool:
    cross = (p[1] - a[1]) * (b[0] - a[0]) - (p[0] - a[0]) * (b[1] - a[1])
    if abs(cross) > eps:
        return False
    return min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps and \
        min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps


def point_in_polygon(p: Point, polygon: list[Point]) -> bool:
    """Ray casting; ponto na borda conta como dentro."""
    if len(polygon) < 3:
        return False
    x, y = p
    inside = False
    n = len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[(i + 1) % n]
        if point_on_segment(p, a, b):
            return True
        if (a[1] > y) != (b[1] > y):
            x_cross = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x_cross > x:
                inside = not inside
    return inside


def side_of_line(p: Point, a: Point, b: Point) -> int:
    """Sinal do produto vetorial AB x AP: -1, 0 (sobre a reta) ou +1."""
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    if cross > 0:
        return 1
    if cross < 0:
        return -1
    return 0


def segment_crossing(prev: Point, curr: Point, a: Point, b: Point) -> int:
    """0 se não cruzou o segmento AB; +1 cruzou de - para +; -1 o inverso.

    Exige troca de lado e que o ponto de interseção caia dentro do
    segmento (não apenas na reta infinita).
    """
    s_prev, s_curr = side_of_line(prev, a, b), side_of_line(curr, a, b)
    if s_prev == 0 or s_curr == 0 or s_prev == s_curr:
        return 0
    # Interseção paramétrica prev->curr com a reta AB.
    d1 = (curr[0] - prev[0], curr[1] - prev[1])
    d2 = (b[0] - a[0], b[1] - a[1])
    denom = d1[0] * d2[1] - d1[1] * d2[0]
    if denom == 0:
        return 0
    t = ((a[0] - prev[0]) * d2[1] - (a[1] - prev[1]) * d2[0]) / denom
    u = ((a[0] - prev[0]) * d1[1] - (a[1] - prev[1]) * d1[0]) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return 1 if s_curr > s_prev else -1
    return 0


def polygon_area(polygon: list[Point]) -> float:
    area = 0.0
    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    n = len(vector)
    rows = [row[:] + [vector[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < 1e-12:
            raise ValueError("pontos de calibração degenerados")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        div = rows[col][col]
        rows[col] = [v / div for v in rows[col]]
        for r in range(n):
            if r != col and rows[r][col] != 0:
                factor = rows[r][col]
                rows[r] = [v - factor * w for v, w in zip(rows[r], rows[col])]
    return [rows[i][n] for i in range(n)]


class PerspectiveTransform:
    """Homografia imagem -> plano real (metros) a partir de 4 pares de pontos."""

    def __init__(self, source: list[Point], target: list[Point]) -> None:
        if len(source) != 4 or len(target) != 4:
            raise ValueError("calibração exige exatamente 4 pares de pontos")
        matrix: list[list[float]] = []
        vector: list[float] = []
        for (x, y), (u, v) in zip(source, target):
            matrix.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); vector.append(u)
            matrix.append([0, 0, 0, x, y, 1, -v * x, -v * y]); vector.append(v)
        self.h = _solve(matrix, vector)

    def transform(self, p: Point) -> Point:
        x, y = p
        h = self.h
        denom = h[6] * x + h[7] * y + 1.0
        if denom == 0:
            raise ValueError("ponto fora do plano calibrado")
        return ((h[0] * x + h[1] * y + h[2]) / denom,
                (h[3] * x + h[4] * y + h[5]) / denom)
