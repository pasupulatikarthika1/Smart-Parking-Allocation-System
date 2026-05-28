"""Domain model for the Smart Parking Allocation System.

Slot kinds  : BIKE bay (only bikes), CAR bay (bikes or cars), LARGE bay (anything).
Vehicle kinds:
    Bike      -> size 1 -> needs at least a BIKE bay.
    Car       -> size 2 -> needs at least a CAR bay.
    Ambulance -> size 3 -> needs a LARGE bay (typically HIGH priority).
    Truck     -> size 3 -> needs a LARGE bay.

So fit constraint is "slot.size >= vehicle.size", which gives the natural
nesting:  bike fits anywhere, car fits in car/large, truck/ambulance need
large.  Priority is set per-vehicle and is independent of type.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import List


# --- size class (used by the CSP) -------------------------------------------
class Size(IntEnum):
    SMALL  = 1   # bike bay
    MEDIUM = 2   # car  bay
    LARGE  = 3   # large bay

    def label(self) -> str:
        return {1: "Bike bay", 2: "Car bay", 3: "Large bay"}[int(self)]


# --- vehicle type (what the user picks) -------------------------------------
class VehicleType(Enum):
    BIKE      = ("Bike",      Size.SMALL)
    CAR       = ("Car",       Size.MEDIUM)
    AMBULANCE = ("Ambulance", Size.LARGE)
    TRUCK     = ("Truck",     Size.LARGE)

    def __init__(self, label: str, size: Size) -> None:
        self.label_text = label
        self.size = size

    @classmethod
    def from_label(cls, label: str) -> "VehicleType":
        for t in cls:
            if t.label_text.lower() == label.lower():
                return t
        raise KeyError(label)


class Priority(IntEnum):
    HIGH   = 1
    MEDIUM = 2
    NORMAL = 3

    @classmethod
    def from_str(cls, s: str) -> "Priority":
        return {"high": cls.HIGH, "medium": cls.MEDIUM, "normal": cls.NORMAL}[s.lower()]

    def label(self) -> str:
        return self.name.capitalize()


@dataclass(frozen=True)
class Slot:
    id: int
    row: int
    col: int
    size: Size
    distance: int  # walking distance from entrance

    def label(self) -> str:
        return self.size.label()


@dataclass
class Vehicle:
    id: int
    plate: str
    vtype: VehicleType
    priority: Priority

    @property
    def size(self) -> Size:
        return self.vtype.size


@dataclass
class ParkingLot:
    rows: int
    cols: int
    slots: List[Slot] = field(default_factory=list)

    def slot_by_id(self, slot_id: int) -> Slot:
        return next(s for s in self.slots if s.id == slot_id)


def build_sample_lot(rows: int = 4, cols: int = 6) -> ParkingLot:
    """6-column lot.

    Col 0     -> Bike bay  (smallest, closest to entrance)
    Col 1-2   -> Car bay
    Col 3-5   -> Large bay (ambulance / truck friendly, but farther away)

    Distance grows with column index, with a small per-row penalty so that
    each slot has a unique walking cost.
    """
    slots: List[Slot] = []
    sid = 0
    for r in range(rows):
        for c in range(cols):
            if c == 0:
                size = Size.SMALL
            elif c <= 2:
                size = Size.MEDIUM
            else:
                size = Size.LARGE
            distance = (c + 1) * 10 + r * 2
            slots.append(Slot(id=sid, row=r, col=c, size=size, distance=distance))
            sid += 1
    return ParkingLot(rows=rows, cols=cols, slots=slots)
