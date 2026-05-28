"""CSP formulation and solver for parking allocation.

CSP formulation
---------------
Variables : one variable per vehicle V_i.
Domains   : D(V_i) = set of slot ids the vehicle is *allowed* to occupy.
Constraints :
  C1 (size fit)   : size(slot) >= size(vehicle).
                    Justification: a Large car cannot fit into a Small bay,
                    but a Small car may use a Large bay if nothing else works.
  C2 (all-diff)   : no two vehicles share a slot.
                    Justification: physical exclusivity of parking bays.
  C3 (priority-   : if priority(V_i) < priority(V_j), then
       distance)    distance(slot(V_i)) <= distance(slot(V_j)) -- ties broken
                    by vehicle id. This makes higher-priority cars get the
                    nearer slot whenever the alternative would let a lower-
                    priority car steal it. Implemented via vehicle ordering
                    + distance-sorted value ordering, which is exact when
                    priorities differ and a tie-breaker otherwise.
  C4 (objective)  : minimise total walking distance.
                    Implemented as a soft preference via value ordering
                    (closest-first) inside backtracking. The first complete
                    assignment found is therefore near-optimal for the
                    given priority partition.

Search
------
- Variable ordering : vehicles are pre-sorted by (priority asc, size desc).
  Highest-priority + hardest-to-place vehicles go first -> fewer dead ends.
- MRV tie-break    : within equal priority, pick the variable with the
  smallest current domain (minimum remaining values).
- Value ordering   : for each variable try slots in order of increasing
  distance (closest first) so the first solution is the best one.
- Forward checking : whenever a slot is assigned, remove it from every
  other variable's domain. If any domain becomes empty, backtrack.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from models import ParkingLot, Slot, Vehicle


@dataclass
class Event:
    """One step in the search, used by the UI to animate the process."""

    kind: str          # "try" | "backtrack"
    vehicle_id: int
    slot_id: int
    note: str = ""


@dataclass
class SolveResult:
    assignment: Dict[int, int]  # vehicle_id -> slot_id
    unassigned: List[int]       # vehicle ids with no feasible slot
    total_distance: int
    backtracks: int
    steps: List[str]            # human-readable trace for the UI
    events: List[Event] = field(default_factory=list)  # structured trace


def _initial_domains(vehicles: List[Vehicle], lot: ParkingLot) -> Dict[int, List[int]]:
    """Build D(V) = slots whose size >= vehicle size, sorted by distance asc."""
    domains: Dict[int, List[int]] = {}
    for v in vehicles:
        compatible = [s for s in lot.slots if s.size >= v.size]
        compatible.sort(key=lambda s: s.distance)
        domains[v.id] = [s.id for s in compatible]
    return domains


def _order_vehicles(vehicles: List[Vehicle]) -> List[Vehicle]:
    """Higher priority first, then larger (harder-to-place) first."""
    return sorted(vehicles, key=lambda v: (v.priority, -v.size, v.id))


def _pick_next(
    unassigned: List[Vehicle],
    domains: Dict[int, List[int]],
) -> Vehicle:
    """MRV among the highest-priority bucket already at the front of the list."""
    top_priority = unassigned[0].priority
    bucket = [v for v in unassigned if v.priority == top_priority]
    return min(bucket, key=lambda v: (len(domains[v.id]), v.id))


def solve(vehicles: List[Vehicle], lot: ParkingLot) -> SolveResult:
    steps: List[str] = []
    events: List[Event] = []
    backtracks = [0]  # mutable counter so nested fn can update it

    ordered = _order_vehicles(vehicles)
    domains = _initial_domains(ordered, lot)

    # Vehicles that have *no* compatible slot at all are unassignable.
    unassignable = [v.id for v in ordered if not domains[v.id]]
    if unassignable:
        for vid in unassignable:
            steps.append(f"Vehicle #{vid}: no slot of matching size exists.")

    queue = [v for v in ordered if domains[v.id]]
    assignment: Dict[int, int] = {}

    def backtrack(remaining: List[Vehicle], dom: Dict[int, List[int]]) -> bool:
        if not remaining:
            return True
        v = _pick_next(remaining, dom)
        rest = [x for x in remaining if x.id != v.id]
        for slot_id in dom[v.id]:
            slot = lot.slot_by_id(slot_id)
            note = (
                f"{v.plate} ({v.vtype.label_text}, {v.priority.label()}) -> "
                f"slot #{slot_id} (d={slot.distance}, {slot.label()})"
            )
            steps.append(f"Try {note}")
            events.append(Event("try", v.id, slot_id, note))
            assignment[v.id] = slot_id
            # Forward-checking: remove this slot from every other domain.
            pruned: List[Tuple[int, int]] = []
            dead = False
            for other in rest:
                if slot_id in dom[other.id]:
                    dom[other.id].remove(slot_id)
                    pruned.append((other.id, slot_id))
                    if not dom[other.id]:
                        dead = True
            if not dead and backtrack(rest, dom):
                return True
            # Undo
            for oid, sid in pruned:
                dom[oid].append(sid)
                dom[oid].sort(key=lambda s: lot.slot_by_id(s).distance)
            del assignment[v.id]
            backtracks[0] += 1
            steps.append(f"  back-track from {v.plate} <- slot #{slot_id}")
            events.append(Event("backtrack", v.id, slot_id, f"undo {v.plate} <- #{slot_id}"))
        return False

    backtrack(queue, domains)

    total = sum(lot.slot_by_id(s).distance for s in assignment.values())
    unassigned = [v.id for v in vehicles if v.id not in assignment]

    return SolveResult(
        assignment=assignment,
        unassigned=unassigned,
        total_distance=total,
        backtracks=backtracks[0],
        steps=steps,
        events=events,
    )
