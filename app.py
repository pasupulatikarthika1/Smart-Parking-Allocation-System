"""Tkinter UI for the Smart Parking Allocation System.

Run with:  python app.py
"""

from __future__ import annotations

import random
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional, Tuple

from csp_solver import Event, SolveResult, solve
from models import (
    ParkingLot, Priority, Size, Slot, Vehicle, VehicleType, build_sample_lot,
)


# Colours --------------------------------------------------------------------
SLOT_FILL = {
    Size.SMALL:  "#eaf2ff",   # bike bay
    Size.MEDIUM: "#eaf6e6",   # car bay
    Size.LARGE:  "#fdf1de",   # large bay
}
SLOT_STRIPE = {
    Size.SMALL:  "#5b8def",
    Size.MEDIUM: "#5cb85c",
    Size.LARGE:  "#e2a23b",
}
SLOT_LABEL = {
    Size.SMALL:  "BIKE only",
    Size.MEDIUM: "CAR / Bike",
    Size.LARGE:  "ANY vehicle",
}

PRIO_BORDER = {
    Priority.HIGH:   "#c0392b",
    Priority.MEDIUM: "#d68910",
    Priority.NORMAL: "#2874a6",
}
PRIO_BG = {
    Priority.HIGH:   "#fbe3df",
    Priority.MEDIUM: "#fbe5c0",
    Priority.NORMAL: "#d6e6f2",
}

# Default body colour per vehicle type (used by drawing routines)
VEHICLE_COLOR = {
    VehicleType.BIKE:      "#34495e",
    VehicleType.CAR:       "#3498db",
    VehicleType.AMBULANCE: "#ffffff",
    VehicleType.TRUCK:     "#7f8c8d",
}


# Vehicle drawing primitives -------------------------------------------------
def draw_bike(c: tk.Canvas, x: float, y: float, w: float, h: float, color: str) -> None:
    wr = h * 0.16
    wy = y + h * 0.78
    c.create_oval(x + w*0.20 - wr, wy - wr, x + w*0.20 + wr, wy + wr,
                  fill="#222", outline="")
    c.create_oval(x + w*0.80 - wr, wy - wr, x + w*0.80 + wr, wy + wr,
                  fill="#222", outline="")
    # frame + seat + handlebar
    c.create_line(x + w*0.20, wy, x + w*0.50, y + h*0.45,
                  x + w*0.80, wy, fill=color, width=3)
    c.create_line(x + w*0.50, y + h*0.45, x + w*0.62, y + h*0.30,
                  fill=color, width=3)
    c.create_line(x + w*0.55, y + h*0.42, x + w*0.75, y + h*0.40,
                  fill=color, width=3)


def draw_car(c: tk.Canvas, x: float, y: float, w: float, h: float, color: str) -> None:
    body = [
        x + w*0.08, y + h*0.70,
        x + w*0.18, y + h*0.50,
        x + w*0.32, y + h*0.36,
        x + w*0.68, y + h*0.36,
        x + w*0.82, y + h*0.50,
        x + w*0.92, y + h*0.70,
    ]
    c.create_polygon(body, fill=color, outline="#1f2d3d", width=2, smooth=True)
    # windshield
    c.create_polygon(
        x + w*0.28, y + h*0.52,
        x + w*0.40, y + h*0.40,
        x + w*0.60, y + h*0.40,
        x + w*0.72, y + h*0.52,
        fill="#bcdcff", outline="",
    )
    # wheels
    wr = h * 0.11
    wy = y + h * 0.78
    c.create_oval(x + w*0.25 - wr, wy - wr, x + w*0.25 + wr, wy + wr,
                  fill="#222", outline="")
    c.create_oval(x + w*0.75 - wr, wy - wr, x + w*0.75 + wr, wy + wr,
                  fill="#222", outline="")
    # headlight
    c.create_oval(x + w*0.86, y + h*0.62, x + w*0.92, y + h*0.68,
                  fill="#ffe066", outline="")


def draw_ambulance(c: tk.Canvas, x: float, y: float, w: float, h: float, color: str) -> None:
    # cab (front)
    c.create_rectangle(x + w*0.65, y + h*0.42, x + w*0.92, y + h*0.72,
                       fill=color, outline="#1f2d3d", width=2)
    c.create_rectangle(x + w*0.70, y + h*0.48, x + w*0.88, y + h*0.60,
                       fill="#bcdcff", outline="")
    # box body
    c.create_rectangle(x + w*0.08, y + h*0.32, x + w*0.65, y + h*0.72,
                       fill=color, outline="#1f2d3d", width=2)
    # red cross
    cx, cy = x + w*0.36, y + h*0.52
    arm = min(w, h) * 0.12
    c.create_rectangle(cx - arm/3, cy - arm, cx + arm/3, cy + arm,
                       fill="#d23a2a", outline="")
    c.create_rectangle(cx - arm, cy - arm/3, cx + arm, cy + arm/3,
                       fill="#d23a2a", outline="")
    # light bar
    c.create_rectangle(x + w*0.28, y + h*0.22, x + w*0.48, y + h*0.32,
                       fill="#ff5722", outline="#1f2d3d")
    c.create_rectangle(x + w*0.28, y + h*0.22, x + w*0.38, y + h*0.32,
                       fill="#2c7ed6", outline="")
    # wheels
    wr = h * 0.11
    wy = y + h * 0.78
    c.create_oval(x + w*0.20 - wr, wy - wr, x + w*0.20 + wr, wy + wr,
                  fill="#222", outline="")
    c.create_oval(x + w*0.78 - wr, wy - wr, x + w*0.78 + wr, wy + wr,
                  fill="#222", outline="")


def draw_truck(c: tk.Canvas, x: float, y: float, w: float, h: float, color: str) -> None:
    # cargo container
    c.create_rectangle(x + w*0.05, y + h*0.30, x + w*0.62, y + h*0.72,
                       fill="#8b6f47", outline="#1f2d3d", width=2)
    # horizontal lines on cargo
    for f in (0.40, 0.50, 0.60):
        c.create_line(x + w*0.05, y + h*f, x + w*0.62, y + h*f,
                      fill="#6b4f2a")
    # cab
    c.create_polygon(
        x + w*0.62, y + h*0.45,
        x + w*0.70, y + h*0.36,
        x + w*0.92, y + h*0.36,
        x + w*0.95, y + h*0.45,
        x + w*0.95, y + h*0.72,
        x + w*0.62, y + h*0.72,
        fill=color, outline="#1f2d3d", width=2,
    )
    # window
    c.create_rectangle(x + w*0.72, y + h*0.42, x + w*0.90, y + h*0.55,
                       fill="#bcdcff", outline="")
    # wheels (4)
    wr = h * 0.11
    wy = y + h * 0.78
    for cx_frac in (0.18, 0.42, 0.70, 0.88):
        c.create_oval(x + w*cx_frac - wr, wy - wr,
                      x + w*cx_frac + wr, wy + wr,
                      fill="#222", outline="")


VEHICLE_DRAW = {
    VehicleType.BIKE:      draw_bike,
    VehicleType.CAR:       draw_car,
    VehicleType.AMBULANCE: draw_ambulance,
    VehicleType.TRUCK:     draw_truck,
}


def draw_vehicle_icon(c: tk.Canvas, vtype: VehicleType,
                      x: float, y: float, w: float, h: float) -> None:
    VEHICLE_DRAW[vtype](c, x, y, w, h, VEHICLE_COLOR[vtype])


# ---------------------------------------------------------------------------
class ParkingApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Smart Parking Allocation — CSP Demo")
        self.geometry("1380x820")
        self.minsize(1200, 720)
        self.configure(bg="#f4f6f8")

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel",   font=("Segoe UI", 14, "bold"))
        style.configure("StatBig.TLabel", font=("Segoe UI", 18, "bold"))

        self.lot: ParkingLot = build_sample_lot()
        self.vehicles: List[Vehicle] = []
        self.next_vehicle_id: int = 1
        self.last_result: Optional[SolveResult] = None

        self.current_assignment: Dict[int, int] = {}
        self.try_marker: Optional[Tuple[int, int]] = None
        self.anim_events: List[Event] = []
        self.anim_index: int = 0
        self.anim_after_id: Optional[str] = None
        self.is_playing: bool = False

        self._build_ui()
        self._load_sample_vehicles()
        self._redraw()
        self._refresh_stats()

    # ============================================================= build
    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=10)
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Smart Parking Allocation",
                  style="Title.TLabel").pack(side="left")
        ttk.Label(header,
                  text="   CSP — vehicles assigned to bays under size, "
                       "priority and distance constraints",
                  foreground="#555").pack(side="left")

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body, width=320)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)

        center = ttk.Frame(body)
        center.pack(side="left", fill="both", expand=True)

        right = ttk.Frame(body, width=340)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        self._build_left(left)
        self._build_center(center)
        self._build_right(right)

    def _build_left(self, parent: ttk.Frame) -> None:
        form = ttk.LabelFrame(parent, text="Add vehicle", padding=10)
        form.pack(fill="x")

        ttk.Label(form, text="Plate").grid(row=0, column=0, sticky="w", pady=2)
        self.plate_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.plate_var, width=20).grid(row=0, column=1, pady=2)

        ttk.Label(form, text="Type").grid(row=1, column=0, sticky="w", pady=2)
        self.type_var = tk.StringVar(value="Car")
        ttk.Combobox(form, textvariable=self.type_var, width=18, state="readonly",
                     values=[t.label_text for t in VehicleType]
                     ).grid(row=1, column=1, pady=2)

        ttk.Label(form, text="Priority").grid(row=2, column=0, sticky="w", pady=2)
        self.prio_var = tk.StringVar(value="Normal")
        ttk.Combobox(form, textvariable=self.prio_var, width=18, state="readonly",
                     values=["High", "Medium", "Normal"]
                     ).grid(row=2, column=1, pady=2)

        ttk.Button(form, text="Add vehicle", command=self._add_vehicle).grid(
            row=3, column=0, columnspan=2, pady=(8, 0), sticky="ew"
        )

        listframe = ttk.LabelFrame(parent, text="Vehicles", padding=4)
        listframe.pack(fill="both", expand=True, pady=(8, 0))
        self.vehicle_canvas = tk.Canvas(listframe, bg="white", highlightthickness=0)
        self.vehicle_canvas.pack(side="left", fill="both", expand=True)
        vsb = ttk.Scrollbar(listframe, orient="vertical",
                            command=self.vehicle_canvas.yview)
        vsb.pack(side="right", fill="y")
        self.vehicle_canvas.configure(yscrollcommand=vsb.set)
        self.vehicle_inner = ttk.Frame(self.vehicle_canvas)
        self.vehicle_canvas.create_window((0, 0), window=self.vehicle_inner, anchor="nw")
        self.vehicle_inner.bind(
            "<Configure>",
            lambda _e: self.vehicle_canvas.configure(
                scrollregion=self.vehicle_canvas.bbox("all"),
            ),
        )
        # mouse-wheel scroll
        def _wheel(e):
            self.vehicle_canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")
        self.vehicle_canvas.bind("<Enter>",
                                 lambda _e: self.bind_all("<MouseWheel>", _wheel))
        self.vehicle_canvas.bind("<Leave>",
                                 lambda _e: self.unbind_all("<MouseWheel>"))
        self._selected_vehicle_id: Optional[int] = None

        ttk.Button(parent, text="Remove selected",
                   command=self._remove_selected).pack(fill="x", pady=(6, 0))
        ttk.Button(parent, text="Clear all",
                   command=self._clear_all).pack(fill="x", pady=(2, 0))

        actions = ttk.LabelFrame(parent, text="Run", padding=8)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Load sample vehicles (20)",
                   command=self._load_sample_vehicles).pack(fill="x", pady=2)
        ttk.Button(actions, text="Fill lot with random vehicles",
                   command=self._fill_random).pack(fill="x", pady=2)
        ttk.Button(actions, text="Solve instantly",
                   command=self._solve_instant).pack(fill="x", pady=2)
        ttk.Button(actions, text="Animate solve  ▶",
                   command=self._solve_animated).pack(fill="x", pady=2)
        ttk.Button(actions, text="Pause / Resume",
                   command=self._toggle_pause).pack(fill="x", pady=2)
        ttk.Button(actions, text="Reset",
                   command=self._reset).pack(fill="x", pady=2)

        ttk.Label(actions, text="Animation speed").pack(anchor="w", pady=(8, 0))
        self.speed_var = tk.IntVar(value=300)
        ttk.Scale(actions, from_=1000, to=50, orient="horizontal",
                  variable=self.speed_var).pack(fill="x")

    def _build_center(self, parent: ttk.Frame) -> None:
        lotframe = ttk.LabelFrame(parent,
                                  text="Parking lot  —  entrance on the left",
                                  padding=6)
        lotframe.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(lotframe, bg="#fafbfc", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._redraw())

        # legends
        leg = ttk.Frame(parent)
        leg.pack(fill="x", pady=(6, 0))
        ttk.Label(leg, text="Bay type:").pack(side="left", padx=(4, 4))
        for sz, col in SLOT_STRIPE.items():
            tk.Frame(leg, bg=col, width=14, height=14).pack(side="left", padx=(6, 2))
            ttk.Label(leg, text=SLOT_LABEL[sz]).pack(side="left")
        ttk.Label(leg, text="     Priority:").pack(side="left", padx=(16, 4))
        for pr, col in PRIO_BORDER.items():
            tk.Frame(leg, bg=col, width=14, height=14).pack(side="left", padx=(6, 2))
            ttk.Label(leg, text=pr.label()).pack(side="left")

        # vehicle icons legend
        leg2 = ttk.Frame(parent)
        leg2.pack(fill="x", pady=(4, 0))
        ttk.Label(leg2, text="Vehicles:").pack(side="left", padx=(4, 4))
        for vt in VehicleType:
            mini = tk.Canvas(leg2, width=44, height=26, bg="#fafbfc",
                             highlightthickness=0)
            mini.pack(side="left", padx=(6, 2))
            draw_vehicle_icon(mini, vt, 0, 0, 44, 26)
            ttk.Label(leg2, text=vt.label_text).pack(side="left")

        self.status = tk.StringVar(value="Add vehicles, then press Solve.")
        ttk.Label(parent, textvariable=self.status, anchor="w",
                  foreground="#333").pack(fill="x", pady=(6, 0))

    def _build_right(self, parent: ttk.Frame) -> None:
        stats = ttk.LabelFrame(parent, text="Statistics", padding=10)
        stats.pack(fill="x")

        self.stat_assigned = tk.StringVar(value="0 / 0")
        self.stat_util     = tk.StringVar(value="0 / 24 slots")
        self.stat_total    = tk.StringVar(value="0")
        self.stat_back     = tk.StringVar(value="0")
        self.stat_avg_high = tk.StringVar(value="—")
        self.stat_avg_med  = tk.StringVar(value="—")
        self.stat_avg_norm = tk.StringVar(value="—")

        def card(p, label, var, r, c, color="#333"):
            f = ttk.Frame(p)
            f.grid(row=r, column=c, padx=6, pady=4, sticky="ew")
            ttk.Label(f, text=label, foreground="#666").pack(anchor="w")
            ttk.Label(f, textvariable=var, style="StatBig.TLabel",
                      foreground=color).pack(anchor="w")

        card(stats, "Assigned",      self.stat_assigned, 0, 0)
        card(stats, "Lot use",       self.stat_util,     0, 1)
        card(stats, "Total dist",    self.stat_total,    1, 0)
        card(stats, "Back-tracks",   self.stat_back,     1, 1)
        ttk.Separator(stats, orient="horizontal").grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Label(stats, text="Average distance by priority",
                  foreground="#666").grid(row=3, column=0, columnspan=2, sticky="w")
        card(stats, "High",   self.stat_avg_high, 4, 0, PRIO_BORDER[Priority.HIGH])
        card(stats, "Medium", self.stat_avg_med,  4, 1, PRIO_BORDER[Priority.MEDIUM])
        card(stats, "Normal", self.stat_avg_norm, 5, 0, PRIO_BORDER[Priority.NORMAL])
        stats.columnconfigure(0, weight=1)
        stats.columnconfigure(1, weight=1)

        traceframe = ttk.LabelFrame(parent, text="Solver trace", padding=4)
        traceframe.pack(fill="both", expand=True, pady=(8, 0))
        self.trace = tk.Text(traceframe, height=18, wrap="none",
                             font=("Consolas", 9))
        self.trace.pack(side="left", fill="both", expand=True)
        tsb = ttk.Scrollbar(traceframe, orient="vertical",
                            command=self.trace.yview)
        tsb.pack(side="right", fill="y")
        self.trace.config(yscrollcommand=tsb.set, state="disabled")
        self.trace.tag_configure("try",  foreground="#1f618d")
        self.trace.tag_configure("back", foreground="#a93226")

    # ============================================================== state
    def _add_vehicle(self) -> None:
        plate = self.plate_var.get().strip().upper()
        if not plate:
            messagebox.showwarning("Missing plate", "Please enter a plate number.")
            return
        v = Vehicle(
            id=self.next_vehicle_id,
            plate=plate,
            vtype=VehicleType.from_label(self.type_var.get()),
            priority=Priority.from_str(self.prio_var.get()),
        )
        self.next_vehicle_id += 1
        self.vehicles.append(v)
        self.plate_var.set("")
        self._refresh_vehicle_list()
        self._reset()

    def _remove_selected(self) -> None:
        if self._selected_vehicle_id is None:
            return
        self.vehicles = [v for v in self.vehicles
                         if v.id != self._selected_vehicle_id]
        self._selected_vehicle_id = None
        self._refresh_vehicle_list()
        self._reset()

    def _clear_all(self) -> None:
        self.vehicles.clear()
        self._selected_vehicle_id = None
        self._refresh_vehicle_list()
        self._reset()

    def _load_sample_vehicles(self) -> None:
        # 20 vehicles -> roughly fills a 24-slot lot, with realistic mix.
        spec = [
            # ambulances always high priority
            ("AMB-101", VehicleType.AMBULANCE, Priority.HIGH),
            ("AMB-102", VehicleType.AMBULANCE, Priority.HIGH),
            # VIP / handicap cars
            ("VIP-001", VehicleType.CAR,       Priority.HIGH),
            ("HND-204", VehicleType.BIKE,      Priority.HIGH),
            # staff / employee — medium
            ("STF-301", VehicleType.CAR,       Priority.MEDIUM),
            ("STF-302", VehicleType.CAR,       Priority.MEDIUM),
            ("STF-303", VehicleType.BIKE,      Priority.MEDIUM),
            ("DLV-401", VehicleType.TRUCK,     Priority.MEDIUM),
            # visitors / general public — normal
            ("REG-501", VehicleType.CAR,       Priority.NORMAL),
            ("REG-502", VehicleType.CAR,       Priority.NORMAL),
            ("REG-503", VehicleType.CAR,       Priority.NORMAL),
            ("REG-504", VehicleType.CAR,       Priority.NORMAL),
            ("BIK-601", VehicleType.BIKE,      Priority.NORMAL),
            ("BIK-602", VehicleType.BIKE,      Priority.NORMAL),
            ("BIK-603", VehicleType.BIKE,      Priority.NORMAL),
            ("TRK-701", VehicleType.TRUCK,     Priority.NORMAL),
            ("TRK-702", VehicleType.TRUCK,     Priority.NORMAL),
            ("TRK-703", VehicleType.TRUCK,     Priority.NORMAL),
            ("CAR-801", VehicleType.CAR,       Priority.NORMAL),
            ("CAR-802", VehicleType.CAR,       Priority.NORMAL),
        ]
        self.vehicles = [
            Vehicle(i + 1, plate, vt, pr) for i, (plate, vt, pr) in enumerate(spec)
        ]
        self.next_vehicle_id = len(self.vehicles) + 1
        self._refresh_vehicle_list()
        self._reset()

    def _fill_random(self) -> None:
        self.vehicles.clear()
        prefix = {
            VehicleType.BIKE: "BK", VehicleType.CAR: "CR",
            VehicleType.AMBULANCE: "AMB", VehicleType.TRUCK: "TRK",
        }
        n = len(self.lot.slots)
        target = int(n * 0.9)
        for i in range(target):
            vt = random.choices(
                list(VehicleType),
                weights=[3, 5, 1, 2],  # bike, car, amb, truck
                k=1,
            )[0]
            if vt == VehicleType.AMBULANCE:
                pr = Priority.HIGH
            else:
                pr = random.choices(
                    list(Priority), weights=[1, 2, 5], k=1
                )[0]
            plate = f"{prefix[vt]}-{random.randint(100, 999):03d}"
            self.vehicles.append(Vehicle(i + 1, plate, vt, pr))
        self.next_vehicle_id = len(self.vehicles) + 1
        self._refresh_vehicle_list()
        self._reset()

    def _solve_instant(self) -> None:
        if not self._ensure_vehicles():
            return
        self._stop_animation()
        result = solve(self.vehicles, self.lot)
        self.last_result = result
        self.current_assignment = dict(result.assignment)
        self.try_marker = None
        self._set_trace_from_events(result.events)
        self._refresh_stats()
        self._redraw()
        self._update_status()

    def _solve_animated(self) -> None:
        if not self._ensure_vehicles():
            return
        self._stop_animation()
        result = solve(self.vehicles, self.lot)
        self.last_result = result
        self.anim_events = list(result.events)
        self.anim_index = 0
        self.current_assignment = {}
        self.try_marker = None
        self._set_trace_from_events([])
        self._refresh_stats()
        self._redraw()
        self.is_playing = True
        self._tick_animation()

    def _toggle_pause(self) -> None:
        if not self.anim_events:
            return
        if self.is_playing:
            self.is_playing = False
            if self.anim_after_id:
                self.after_cancel(self.anim_after_id)
                self.anim_after_id = None
        else:
            self.is_playing = True
            self._tick_animation()

    def _reset(self) -> None:
        self._stop_animation()
        self.last_result = None
        self.current_assignment = {}
        self.try_marker = None
        self.status.set("Add vehicles, then press Solve.")
        self._set_trace_from_events([])
        self._refresh_stats()
        self._redraw()

    # ========================================================== animation
    def _stop_animation(self) -> None:
        self.is_playing = False
        if self.anim_after_id:
            self.after_cancel(self.anim_after_id)
            self.anim_after_id = None
        self.anim_events = []
        self.anim_index = 0

    def _tick_animation(self) -> None:
        if not self.is_playing:
            return
        if self.anim_index >= len(self.anim_events):
            if self.last_result:
                self.current_assignment = dict(self.last_result.assignment)
            self.try_marker = None
            self.is_playing = False
            self.anim_after_id = None
            self._redraw()
            self._refresh_stats()
            self._update_status()
            return

        ev = self.anim_events[self.anim_index]
        self.anim_index += 1

        if ev.kind == "try":
            self.current_assignment[ev.vehicle_id] = ev.slot_id
            self.try_marker = (ev.vehicle_id, ev.slot_id)
            self._append_trace(f"TRY  {ev.note}\n", "try")
        else:
            self.current_assignment.pop(ev.vehicle_id, None)
            self.try_marker = None
            self._append_trace(f"BACK {ev.note}\n", "back")

        self._refresh_stats(live=True)
        self._redraw()
        self.anim_after_id = self.after(
            int(self.speed_var.get()), self._tick_animation
        )

    # ============================================================ helpers
    def _ensure_vehicles(self) -> bool:
        if not self.vehicles:
            messagebox.showinfo("No vehicles", "Add some vehicles first.")
            return False
        return True

    def _update_status(self) -> None:
        r = self.last_result
        if not r:
            return
        msg = (f"Assigned {len(r.assignment)}/{len(self.vehicles)}   "
               f"total distance = {r.total_distance}   "
               f"back-tracks = {r.backtracks}")
        if r.unassigned:
            plates = [next(v.plate for v in self.vehicles if v.id == vid)
                      for vid in r.unassigned]
            msg += f"   unassigned: {', '.join(plates)}"
        self.status.set(msg)

    def _set_trace_from_events(self, events: List[Event]) -> None:
        self.trace.config(state="normal")
        self.trace.delete("1.0", tk.END)
        for ev in events:
            tag = "try" if ev.kind == "try" else "back"
            prefix = "TRY  " if ev.kind == "try" else "BACK "
            self.trace.insert(tk.END, f"{prefix}{ev.note}\n", tag)
        self.trace.see(tk.END)
        self.trace.config(state="disabled")

    def _append_trace(self, text: str, tag: str) -> None:
        self.trace.config(state="normal")
        self.trace.insert(tk.END, text, tag)
        self.trace.see(tk.END)
        self.trace.config(state="disabled")

    def _refresh_vehicle_list(self) -> None:
        for child in self.vehicle_inner.winfo_children():
            child.destroy()

        for v in self.vehicles:
            row = tk.Frame(self.vehicle_inner, bg="white",
                           highlightbackground="#e0e0e0", highlightthickness=1)
            row.pack(fill="x", padx=2, pady=2)

            icon = tk.Canvas(row, width=46, height=28, bg="white",
                             highlightthickness=0)
            icon.pack(side="left", padx=4, pady=4)
            draw_vehicle_icon(icon, v.vtype, 0, 0, 46, 28)

            txt = tk.Frame(row, bg="white")
            txt.pack(side="left", fill="x", expand=True, pady=4)
            tk.Label(txt, text=v.plate, bg="white",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(txt, text=f"{v.vtype.label_text}  •  {v.priority.label()}",
                     bg="white", fg="#666",
                     font=("Segoe UI", 8)).pack(anchor="w")

            dot = tk.Canvas(row, width=16, height=28, bg="white",
                            highlightthickness=0)
            dot.pack(side="right", padx=6)
            dot.create_oval(2, 8, 14, 20,
                            fill=PRIO_BORDER[v.priority], outline="")

            def _sel(_e, vid=v.id):
                self._selected_vehicle_id = vid
                self._hl_vehicle_list()
            for w in (row, icon, txt, dot):
                w.bind("<Button-1>", _sel)
                for sub in w.winfo_children():
                    sub.bind("<Button-1>", _sel)
        self._hl_vehicle_list()

    def _hl_vehicle_list(self) -> None:
        for child, v in zip(self.vehicle_inner.winfo_children(), self.vehicles):
            if v.id == self._selected_vehicle_id:
                child.configure(highlightbackground="#2874a6", highlightthickness=2)
            else:
                child.configure(highlightbackground="#e0e0e0", highlightthickness=1)

    def _refresh_stats(self, live: bool = False) -> None:
        assigned = self.current_assignment
        self.stat_assigned.set(f"{len(assigned)} / {len(self.vehicles)}")
        self.stat_util.set(f"{len(assigned)} / {len(self.lot.slots)} slots")
        total = sum(self.lot.slot_by_id(sid).distance for sid in assigned.values())
        self.stat_total.set(str(total))
        if not live and self.last_result:
            self.stat_back.set(str(self.last_result.backtracks))
        elif not assigned:
            self.stat_back.set("0")

        by_prio: Dict[Priority, List[int]] = {p: [] for p in Priority}
        for vid, sid in assigned.items():
            v = next((x for x in self.vehicles if x.id == vid), None)
            if v:
                by_prio[v.priority].append(self.lot.slot_by_id(sid).distance)

        def fmt(lst):
            return f"{sum(lst) / len(lst):.1f}" if lst else "—"

        self.stat_avg_high.set(fmt(by_prio[Priority.HIGH]))
        self.stat_avg_med.set(fmt(by_prio[Priority.MEDIUM]))
        self.stat_avg_norm.set(fmt(by_prio[Priority.NORMAL]))

    # ============================================================ drawing
    def _redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(c.winfo_width(), 600)
        h = max(c.winfo_height(), 400)
        margin_l, margin_t, margin_r, margin_b = 80, 30, 20, 30
        avail_w = w - margin_l - margin_r
        avail_h = h - margin_t - margin_b
        cell = max(80, min(avail_w / self.lot.cols, avail_h / self.lot.rows, 150))

        lot_w = cell * self.lot.cols
        lot_h = cell * self.lot.rows
        entry_x = margin_l - 36
        entry_y = margin_t + lot_h / 2

        # lane background
        c.create_rectangle(
            margin_l - 10, margin_t - 10,
            margin_l + lot_w + 10, margin_t + lot_h + 10,
            fill="#eef0f3", outline="",
        )

        # entrance
        c.create_oval(entry_x - 16, entry_y - 16,
                      entry_x + 16, entry_y + 16,
                      fill="#222", outline="")
        c.create_text(entry_x, entry_y, text="◄", fill="white",
                      font=("Segoe UI", 14, "bold"))
        c.create_text(entry_x, entry_y + 28, text="Entrance",
                      font=("Segoe UI", 9, "bold"), fill="#333")

        vmap = {v.id: v for v in self.vehicles}

        # walking paths from entrance to each assigned slot
        for vid, sid in self.current_assignment.items():
            slot = self.lot.slot_by_id(sid)
            cx = margin_l + slot.col * cell + cell / 2
            cy = margin_t + slot.row * cell + cell / 2
            v = vmap.get(vid)
            if not v:
                continue
            colour = PRIO_BORDER[v.priority]
            is_try = self.try_marker == (vid, sid)
            dash = (4, 3) if is_try else ()
            c.create_line(entry_x + 12, entry_y, cx, cy,
                          fill=colour, width=2, dash=dash)

        # slots
        for slot in self.lot.slots:
            x0 = margin_l + slot.col * cell
            y0 = margin_t + slot.row * cell
            x1, y1 = x0 + cell - 6, y0 + cell - 6

            assigned_vid = next(
                (vid for vid, sid in self.current_assignment.items()
                 if sid == slot.id),
                None,
            )
            is_try = (self.try_marker is not None
                      and self.try_marker[1] == slot.id)

            v = vmap.get(assigned_vid) if assigned_vid is not None else None
            if v:
                fill = PRIO_BG[v.priority]
                border = PRIO_BORDER[v.priority]
                border_w = 3
            else:
                fill = SLOT_FILL[slot.size]
                border = "#bbb"
                border_w = 1

            if is_try and v:
                c.create_rectangle(x0 - 3, y0 - 3, x1 + 3, y1 + 3,
                                   outline="#f1c40f", width=3)
            c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=border,
                               width=border_w)

            # left stripe = bay-type colour
            c.create_rectangle(x0, y0, x0 + 8, y1,
                               fill=SLOT_STRIPE[slot.size], outline="")

            # header
            c.create_text(x0 + 14, y0 + 6, anchor="nw",
                          text=f"#{slot.id}  d={slot.distance}",
                          font=("Segoe UI", 8), fill="#555")
            c.create_text(x1 - 6, y0 + 6, anchor="ne",
                          text=SLOT_LABEL[slot.size],
                          font=("Segoe UI", 8, "italic"), fill="#777")

            if v:
                # draw the vehicle in the slot
                pad = 10
                draw_vehicle_icon(c, v.vtype,
                                  x0 + pad, y0 + 22,
                                  (x1 - x0) - 2 * pad,
                                  (y1 - y0) - 38)
                # plate label
                c.create_text(
                    (x0 + x1) / 2, y1 - 8,
                    text=f"{v.plate}  •  {v.priority.label()}",
                    font=("Segoe UI", 9, "bold"),
                    fill=PRIO_BORDER[v.priority],
                )
            else:
                # show what fits with mini icons
                mini_w = (x1 - x0) - 24
                mini_h = (y1 - y0) - 30
                c.create_text((x0 + x1) / 2, (y0 + y1) / 2 - 6,
                              text="empty",
                              font=("Segoe UI", 10, "italic"),
                              fill="#aaa")
                c.create_text((x0 + x1) / 2, (y0 + y1) / 2 + 12,
                              text=self._fits_text(slot.size),
                              font=("Segoe UI", 8), fill="#999")

    def _fits_text(self, sz: Size) -> str:
        if sz == Size.SMALL:  return "fits: Bike"
        if sz == Size.MEDIUM: return "fits: Bike, Car"
        return "fits: all types"


if __name__ == "__main__":
    ParkingApp().mainloop()
