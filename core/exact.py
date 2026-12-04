"""ACO sonucunu karşılaştırmak için yönlü, kesin TSP modeli."""

from time import monotonic

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix

from core.ant_algorithm import Tour, tour_meters


def exact_tour(distances, time_limit=12):
    """Kesin optimumu döndür. Süre sınırında doğrulanmış optimum yoksa None döner."""
    n = len(distances)
    edges = [(i, j) for i in range(n) for j in range(n) if i != j]
    costs = [distances[i][j] for i, j in edges]
    origins, destinations = np.asarray(edges).T
    rows = [
        *[origins == node for node in range(n)],
        *[destinations == node for node in range(n)],
    ]
    lower = [1.0] * (2 * n)
    upper = [1.0] * (2 * n)
    deadline = monotonic() + time_limit

    while (remaining := deadline - monotonic()) > 0:
        solution = milp(
            costs,
            integrality=np.ones(len(edges)),
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(csr_matrix(rows, dtype=float), lower, upper),
            options={"time_limit": remaining, "mip_rel_gap": 0.0},
        )
        if not solution.success:
            return None

        successor = dict(edge for edge, value in zip(edges, solution.x) if value > 0.5)
        unseen = set(range(n))
        while unseen:
            start = min(unseen)
            cycle = [start]
            current = successor[start]
            while current != start:
                cycle.append(current)
                current = successor[current]

            if len(cycle) == n:
                order = (*cycle, 0)
                return Tour(order, tour_meters(distances, order))

            # Ayrık alt turun içeride seçebileceği kenar sayısını sınırla.
            rows.append(np.isin(origins, cycle) & np.isin(destinations, cycle))
            lower.append(-np.inf)
            upper.append(len(cycle) - 1)
            unseen.difference_update(cycle)

    return None
