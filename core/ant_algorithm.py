"""Yönlü gezgin satıcı problemi için Karınca Kolonisi Optimizasyonu."""

from dataclasses import dataclass
from math import isfinite
from random import Random


@dataclass(frozen=True)
class ACOParameters:
    ants: int = 32
    iterations: int = 160
    alpha: float = 1.0
    beta: float = 3.0
    evaporation: float = 0.30
    seed: int = 42


@dataclass(frozen=True)
class Tour:
    order: tuple[int, ...]
    meters: int


@dataclass(frozen=True)
class ACOResult:
    best: Tour
    nearest: Tour
    history: tuple[int, ...]


def tour_meters(distances, order):
    return sum(distances[i][j] for i, j in zip(order, order[1:]))


def nearest_neighbor(distances):
    remaining = set(range(1, len(distances)))
    order = [0]
    while remaining:
        current = order[-1]
        next_stop = min(remaining, key=lambda j: (distances[current][j], j))
        order.append(next_stop)
        remaining.remove(next_stop)
    order.append(0)
    return Tour(tuple(order), tour_meters(distances, order))


def directed_two_opt(distances, tour):
    """En iyi ters çevirmeyi uygula. İç kenarların yönü de değişir."""
    order = tour.order
    while True:
        best_change = 0
        best_segment = None
        reverse_change = [0]
        for i, j in zip(order, order[1:]):
            reverse_change.append(reverse_change[-1] + distances[j][i] - distances[i][j])
        for left in range(1, len(order) - 2):
            a, b = order[left - 1:left + 1]
            for right in range(left + 1, len(order) - 1):
                c, d = order[right:right + 2]
                change = (
                    distances[a][c] + distances[b][d] - distances[a][b] - distances[c][d]
                    + reverse_change[right] - reverse_change[left]
                )
                if change < best_change:
                    best_change = change
                    best_segment = left, right
        if best_segment is None:
            return Tour(order, tour_meters(distances, order))
        left, right = best_segment
        order = order[:left] + order[left:right + 1][::-1] + order[right + 1:]


def optimize(distances, params=ACOParameters()):
    """Her iterasyondan sonra o ana kadarki en iyi turun maliyetini kaydet."""
    size = len(distances)
    if size < 2 or any(len(row) != size for row in distances):
        raise ValueError("Mesafe matrisi en az iki nokta içeren kare bir matris olmalı.")
    if any(
        not isfinite(value) or (value != 0 if i == j else value <= 0)
        for i, row in enumerate(distances)
        for j, value in enumerate(row)
    ):
        raise ValueError("Mesafeler sonlu olmalı ve köşegen dışında pozitif olmalı.")
    if (
        params.ants < 1 or params.iterations < 1
        or not 0 < params.evaporation < 1
        or any(not isfinite(value) or value < 0 for value in (params.alpha, params.beta))
    ):
        raise ValueError("ACO parametreleri geçersiz.")

    rng = Random(params.seed)
    nearest = nearest_neighbor(distances)
    initial = 1.0 / nearest.meters
    pheromone = [[initial] * size for _ in range(size)]
    heuristic = [
        [(1.0 / value) ** params.beta if i != j else 0.0 for j, value in enumerate(row)]
        for i, row in enumerate(distances)
    ]
    best = None
    history = []

    for _ in range(params.iterations):
        tours = []
        weights = [
            [pheromone[i][j] ** params.alpha * heuristic[i][j] for j in range(size)]
            for i in range(size)
        ]
        for _ in range(params.ants):
            unvisited = list(range(1, size))
            order = [0]
            while unvisited:
                current = order[-1]
                next_stop = rng.choices(unvisited, [weights[current][j] for j in unvisited])[0]
                order.append(next_stop)
                unvisited.remove(next_stop)
            order.append(0)
            tours.append(Tour(tuple(order), tour_meters(distances, order)))

        # Yalnızca iterasyonun en iyi adayında yerel arama yap.
        iteration_best = directed_two_opt(distances, min(tours, key=lambda tour: tour.meters))
        if best is None or iteration_best.meters < best.meters:
            best = iteration_best
        history.append(best.meters)

        # Feromon yönlüdür. i → j güncellenirken j → i değişmez.
        for row in pheromone:
            for j in range(size):
                row[j] = max(initial * 1e-4, row[j] * (1.0 - params.evaporation))
        for tour in [*tours, iteration_best, best]:
            deposit = 1.0 / tour.meters
            for i, j in zip(tour.order, tour.order[1:]):
                pheromone[i][j] += deposit

    return ACOResult(best, nearest, tuple(history))
