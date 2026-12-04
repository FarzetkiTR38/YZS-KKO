"""En iyi geçerli turu seçer ve kesin çözüm durumunu taşır."""

from dataclasses import dataclass

from core.ant_algorithm import ACOResult, Tour, optimize, tour_meters
from core.exact import exact_tour


@dataclass(frozen=True)
class RoutePlan:
    aco: ACOResult
    exact: Tour | None
    selected: Tour


def plan_route(distances, parameters, map_tour=None):
    aco = optimize(distances, parameters)
    exact = exact_tour(distances)
    candidates = [aco.best, aco.nearest]
    if exact is not None:
        candidates.append(exact)
    if map_tour is not None:
        # Eşit maliyetli turlar varsa depodaki yol geometrisini kullan.
        order = tuple(map_tour["order"])
        if order[0] != 0 or order[-1] != 0 or sorted(order[:-1]) != list(range(len(distances))):
            raise ValueError("Örnek rotanın durak sırası geçersiz.")
        candidates.insert(0, Tour(order, tour_meters(distances, order)))
    return RoutePlan(aco, exact, min(candidates, key=lambda tour: tour.meters))
