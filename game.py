from __future__ import annotations
from dataclasses import dataclass, field
import random
import math
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
@dataclass
class Vehicle:
    name: str
    kind: str  # scooter | moto
    price: int
    accel_base: float
    top_end_base: float
    low_torque: float
    mid_torque: float
    high_torque: float
    grip: float
    balance: float
    style: str
    color: str
@dataclass
class Part:
    name: str
    category: str
    cost: int
    accel_mod: float = 0.0
    top_end_mod: float = 0.0
    low_mod: float = 0.0
    mid_mod: float = 0.0
    high_mod: float = 0.0
    launch_rpm_mod: int = 0
    min_stage: int = 0
    max_stage: int = 99
    subcategory: str = ""
def cylinder_stage_from_name(name: str) -> int:
    n = name.lower()
    if "100" in n:
        return 9
    if "94" in n:
        return 8
    if "86" in n:
        return 7
    if "80" in n:
        return 6
    if "77" in n:
        return 5
    if "over trofeo" in n:
        return 5
    if "semi trofeo" in n:
        return 3
    if "trofeo" in n:
        return 4
    if "racing" in n:
        return 3
    if "intermedio" in n and "70" in n:
        return 2
    if "sport" in n and "70" in n:
        return 2
    if "70 base" in n:
        return 1
    if "50" in n:
        return 1
    return 0
def required_crankshaft_keyword(cylinder_name: str) -> str | None:
    n = cylinder_name.lower()
    if any(x in n for x in ("86", "94", "100")):
        return "Corsa Lunga 46"
    if any(x in n for x in ("77", "80")):
        return "Corsa Lunga 44"
    return None
def crankshaft_rank(name: str) -> int:
    n = name.lower()
    if "46" in n:
        return 46
    if "44" in n:
        return 44
    return 0
def part_stage_range(part: Part) -> tuple[int, int]:
    n = part.name.lower()
    c = part.category
    sub = part.subcategory.lower()
    if c == "cilindro":
        st = cylinder_stage_from_name(part.name)
        if "70 base" in n:
            return 1, 2
        return max(0, st - 1), max(1, st)
    if c == "albero":
        if "corsa lunga 46" in n:
            return 6, 9
        if "corsa lunga 44" in n:
            return 4, 7
        if "spalle piene" in n:
            return 2, 5
        return 0, 3
    if c == "scarico":
        if "hyper" in n:
            return 6, 9
        if "over trofeo" in n:
            return 5, 7
        if "trofeo" in n:
            return 4, 6
        if "alti" in n or "stage6" in n:
            return 2, 4
        return 0, 2
    if c == "aspirazione":
        if sub == "filtro":
            return 0, 9
        if sub == "pacco":
            if "vforce" in n or "completo" in n:
                return 2, 7
            return 0, 5
        if sub == "carburatore":
            if "34" in n or "36" in n:
                return 8, 9
            if "32" in n:
                return 6, 9
            if "28" in n or "26" in n:
                return 4, 7
            if "24" in n:
                return 2, 5
            if "21" in n:
                return 1, 3
            return 0, 2
        return 0, 9
    if c == "rulli":
        return 0, 9
    if c in {"variatore", "trasmissione", "frizione", "elettronica"}:
        if "full curve" in n or "stage 2" in n or "hi-speed" in n or "hyper" in n:
            return 6, 9
        if "overrange" in n or "racing" in n or "lunghi" in n:
            return 3, 6
        if "kevlar" in n or "anticipo" in n:
            return 1, 4
        return 0, 3
    return 0, 9
def install_slot(part: Part) -> str:
    if part.category != "aspirazione":
        return part.category
    if part.subcategory == "pacco":
        return "pacchi_lamellari"
    if part.subcategory == "filtro":
        return "filtri_aria"
    return "aspirazione"
def shop_category_label(part: Part) -> str:
    if part.category != "aspirazione":
        return part.category
    if part.subcategory == "pacco":
        return "pacchi lamellari"
    if part.subcategory == "filtro":
        return "filtri aria"
    return "aspirazione"
def slot_label(slot: str) -> str:
    labels = {
        "aspirazione": "aspirazione",
        "pacchi_lamellari": "pacchi lamellari",
        "filtri_aria": "filtri aria",
    }
    return labels.get(slot, slot)
@dataclass
class Build:
    vehicle: Vehicle
    money: int = 1200
    installed: dict[str, Part] = field(default_factory=dict)
    owned_vehicles: set[str] = field(default_factory=set)
    setups_by_vehicle: dict[str, tuple[dict[str, Part], float, int]] = field(default_factory=dict)
    roll_weight: float = 5.5
    launch_rpm: int = 5500
    def __post_init__(self) -> None:
        self.owned_vehicles.add(self.vehicle.name)
        self.setups_by_vehicle[self.vehicle.name] = ({}, self.roll_weight, self.launch_rpm)
    def install(self, part: Part) -> str:
        stage = self.current_stage()
        min_stage, max_stage = part_stage_range(part)
        if not (min_stage <= stage <= max_stage):
            return (
                f"Setup non compatibile: {part.name} richiede stage {min_stage}-{max_stage}, "
                f"il tuo è stage {stage}."
            )
        current_cyl = self.installed.get("cilindro")
        if part.category == "cilindro":
            req = required_crankshaft_keyword(part.name)
            if req:
                albero = self.installed.get("albero")
                if not albero or req.lower() not in albero.name.lower():
                    return f"Per montare {part.name} serve un albero dedicato: {req}."
        if part.category == "albero" and current_cyl:
            req = required_crankshaft_keyword(current_cyl.name)
            if req and crankshaft_rank(part.name) < crankshaft_rank(req):
                return f"L'albero selezionato non è compatibile col cilindro montato ({current_cyl.name})."
        if self.money < part.cost:
            return "Soldi insufficienti."
        slot = install_slot(part)
        old = self.installed.get(slot)
        self.money += old.cost // 2 if old else 0
        self.money -= part.cost
        self.installed[slot] = part
        if part.category == "rulli":
            self.roll_weight = float(part.name.replace("g", ""))
        self._recompute_clutch_rpm()
        return f"Installato {part.name}."
    def current_stage(self) -> int:
        cyl = self.installed.get("cilindro")
        if not cyl:
            return 0
        return cylinder_stage_from_name(cyl.name)
    def buy_vehicle(self, vehicle: Vehicle) -> str:
        if vehicle.name in self.owned_vehicles:
            return f"{vehicle.name} già posseduto."
        if self.money < vehicle.price:
            return "Soldi insufficienti per acquistare il mezzo."
        self.money -= vehicle.price
        self.owned_vehicles.add(vehicle.name)
        self.setups_by_vehicle[vehicle.name] = ({}, 5.5, 5500)
        return f"Acquistato {vehicle.name}!"
    def _save_current_setup(self) -> None:
        self.setups_by_vehicle[self.vehicle.name] = (dict(self.installed), self.roll_weight, self.launch_rpm)
    def _load_setup_for(self, vehicle_name: str) -> None:
        installed, roll, rpm = self.setups_by_vehicle.get(vehicle_name, ({}, 5.5, 5500))
        self.installed = dict(installed)
        self.roll_weight = roll
        self.launch_rpm = rpm
        self._recompute_clutch_rpm()
    def select_vehicle(self, vehicle: Vehicle) -> str:
        if vehicle.name not in self.owned_vehicles:
            return "Mezzo non posseduto."
        self._save_current_setup()
        self.vehicle = vehicle
        self._load_setup_for(vehicle.name)
        return f"Selezionato {vehicle.name}."
    def _recompute_clutch_rpm(self) -> None:
        self.launch_rpm = 5500
        frizione = self.installed.get("frizione")
        if frizione:
            self.launch_rpm = max(3500, self.launch_rpm + frizione.launch_rpm_mod)
    def to_dict(self) -> dict[str, object]:
        self._save_current_setup()
        return {
            "vehicle": self.vehicle.name,
            "money": self.money,
            "owned_vehicles": sorted(self.owned_vehicles),
            "setups_by_vehicle": {
                name: {
                    "installed": {slot: part.name for slot, part in installed.items()},
                    "roll_weight": roll,
                    "launch_rpm": rpm,
                }
                for name, (installed, roll, rpm) in self.setups_by_vehicle.items()
            },
        }
    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Build:
        vehicles_by_name = {v.name: v for v in VEHICLES}
        parts_by_name = {p.name: p for p in PARTS}
        vehicle_name = str(data.get("vehicle", ""))
        vehicle = vehicles_by_name.get(vehicle_name, VEHICLES[0])
        build = cls(vehicle=vehicle)
        build.money = int(data.get("money", 1200))
        owned_raw = data.get("owned_vehicles", [])
        if isinstance(owned_raw, list):
            build.owned_vehicles = {name for name in owned_raw if isinstance(name, str) and name in vehicles_by_name}
        else:
            build.owned_vehicles = set()
        build.owned_vehicles.add(vehicle.name)
        setups_loaded: dict[str, tuple[dict[str, Part], float, int]] = {}
        setups_raw = data.get("setups_by_vehicle", {})
        if isinstance(setups_raw, dict):
            for v_name, payload in setups_raw.items():
                if not isinstance(v_name, str) or v_name not in vehicles_by_name or not isinstance(payload, dict):
                    continue
                installed_map: dict[str, Part] = {}
                installed_raw = payload.get("installed", {})
                if isinstance(installed_raw, dict):
                    for slot, part_name in installed_raw.items():
                        if isinstance(slot, str) and isinstance(part_name, str) and part_name in parts_by_name:
                            installed_map[slot] = parts_by_name[part_name]
                roll = float(payload.get("roll_weight", 5.5))
                rpm = int(payload.get("launch_rpm", 5500))
                setups_loaded[v_name] = (installed_map, roll, rpm)
        for owned_name in build.owned_vehicles:
            setups_loaded.setdefault(owned_name, ({}, 5.5, 5500))
        build.setups_by_vehicle = setups_loaded
        build._load_setup_for(vehicle.name)
        return build
    def stats(self) -> dict[str, float]:
        accel = self.vehicle.accel_base
        top_end = self.vehicle.top_end_base
        low = self.vehicle.low_torque
        mid = self.vehicle.mid_torque
        high = self.vehicle.high_torque
        for p in self.installed.values():
            accel += p.accel_mod
            top_end += p.top_end_mod
            low += p.low_mod
            mid += p.mid_mod
            high += p.high_mod
        exhaust = self.installed.get("scarico")
        if exhaust:
            if "Bassi" in exhaust.name and self.roll_weight <= 4.8:
                accel -= 1.4
                top_end += 0.6
            elif "Bassi" in exhaust.name and self.roll_weight >= 6.2:
                accel += 1.0
            if "Alti" in exhaust.name and self.roll_weight <= 4.8:
                accel += 1.3
                top_end += 1.2
            elif "Alti" in exhaust.name and self.roll_weight >= 6.2:
                accel -= 1.0
                top_end -= 0.5
        return {
            "accelerazione": max(1.0, accel),
            "allungo": max(1.0, top_end),
            "coppia_bassi": max(1.0, low),
            "coppia_medi": max(1.0, mid),
            "coppia_alti": max(1.0, high),
            "grip": self.vehicle.grip,
            "bilanciamento": self.vehicle.balance,
            "rpm_attacco": self.launch_rpm,
        }
VEHICLES = [
    Vehicle("Yamaha Aerox", "scooter", 0, 6.8, 7.0, 5.8, 6.8, 6.4, 7.1, 6.5, "aerox", "#2f83ff"),
    Vehicle("MBK Booster", "scooter", 0, 7.2, 6.1, 7.5, 6.2, 5.5, 6.2, 7.8, "booster", "#ff9f1c"),
    Vehicle("Malaguti Phantom F12", "scooter", 0, 6.5, 7.3, 5.9, 6.9, 7.1, 7.0, 6.2, "phantom", "#e63946"),
    Vehicle("Gilera Runner SP", "scooter", 2200, 7.1, 7.4, 6.4, 7.0, 6.8, 7.4, 6.8, "runner", "#5e60ce"),
    Vehicle("Piaggio Zip SP", "scooter", 1600, 7.4, 6.2, 7.1, 6.5, 5.8, 6.8, 7.6, "zip", "#ff006e"),
    Vehicle("Aprilia SR 50", "scooter", 2500, 6.9, 7.6, 6.1, 6.9, 7.2, 7.2, 6.6, "sr", "#3a86ff"),
    Vehicle("Yamaha MT-125", "moto", 6500, 8.2, 8.4, 7.4, 8.0, 7.9, 8.0, 7.1, "moto_naked", "#264653"),
    Vehicle("KTM Duke 125", "moto", 6900, 8.6, 8.2, 7.8, 8.1, 7.5, 7.9, 7.0, "moto_naked", "#f77f00"),
    Vehicle("Aprilia RS 125", "moto", 7800, 8.1, 8.9, 6.9, 7.8, 8.5, 8.3, 6.8, "moto_sport", "#d90429"),
]
PARTS = [
    Part("Cilindro 50 Sport", "cilindro", 450, 0.8, 0.6, 0.6, 0.7, 0.4),
    Part("Cilindro 70 Base", "cilindro", 700, 1.2, 0.8, 1.2, 1.0, 0.3),
    Part("Cilindro 70 Intermedio", "cilindro", 820, 1.1, 1.1, 0.8, 1.0, 0.8),
    Part("Cilindro 70 Semi Trofeo", "cilindro", 980, 0.9, 1.8, -0.6, 0.7, 1.8),
    Part("Cilindro 70 Trofeo", "cilindro", 1280, 0.6, 2.2, -1.0, 0.6, 2.4),
    Part("Cilindro 70 Over Trofeo", "cilindro", 1650, 0.4, 2.8, -1.5, 0.5, 3.0),
    Part("Cilindro 77", "cilindro", 1700, 0.7, 2.6, -0.8, 0.8, 2.6),
    Part("Cilindro 80 Corsa Lunga", "cilindro", 1850, 0.7, 3.0, -1.0, 0.8, 3.2),
    Part("Cilindro 86 Factory", "cilindro", 2300, 0.5, 3.4, -1.3, 0.7, 3.8),
    Part("Cilindro 94 MHR", "cilindro", 2900, 0.2, 3.8, -1.6, 0.7, 4.4),
    Part("Cilindro 100 2Fast", "cilindro", 3600, -0.2, 4.2, -2.0, 0.5, 5.0),
    Part("Albero Originale Rinforzato", "albero", 420, 0.2, 0.1, 0.2, 0.2, 0.0),
    Part("Albero Spalle Piene Racing", "albero", 920, 0.1, 0.4, 0.0, 0.3, 0.4),
    Part("Albero Corsa Lunga 44", "albero", 1450, 0.2, 0.9, 0.1, 0.4, 0.9),
    Part("Albero Corsa Lunga 46 HPC", "albero", 2100, 0.1, 1.4, -0.1, 0.4, 1.5),
    Part("Scarico Bassi/Medi", "scarico", 350, 1.0, -0.4, 1.2, 0.7, -0.6),
    Part("Marmitta Stage6 Pro", "scarico", 680, 0.2, 1.2, -0.6, 0.4, 1.5),
    Part("Scarico Alti Regimi", "scarico", 760, -0.3, 1.9, -1.1, 0.3, 2.0),
    Part("Marmitta Trofeo", "scarico", 1150, -0.9, 2.5, -1.6, 0.1, 2.7),
    Part("Marmitta Over Trofeo", "scarico", 1550, -1.2, 3.0, -1.9, 0.1, 3.4),
    Part("Espansione HyperRace", "scarico", 2200, -1.6, 3.7, -2.3, -0.1, 4.0),
    Part("Pacco Lamellare VL14", "aspirazione", 420, 0.2, 0.5, 0.4, 0.5, 0.4, subcategory="pacco"),
    Part("Valvola lamellare VForce", "aspirazione", 680, 0.3, 0.7, 0.2, 0.6, 0.7, subcategory="pacco"),
    Part("Pacco completo aspirazione", "aspirazione", 950, 0.4, 1.0, 0.1, 0.7, 1.0, subcategory="pacco"),
    Part("Filtro aria aperto", "aspirazione", 180, 0.2, 0.1, 0.2, 0.1, 0.0, subcategory="filtro"),
    Part("Filtro conico racing", "aspirazione", 420, 0.2, 0.3, 0.0, 0.2, 0.4, subcategory="filtro"),
    Part("Carburatore 19", "aspirazione", 240, 0.8, 0.2, 0.4, 0.5, 0.2, subcategory="carburatore"),
    Part("Carburatore 21", "aspirazione", 320, 0.9, 0.4, 0.2, 0.5, 0.5, subcategory="carburatore"),
    Part("Carburatore 24", "aspirazione", 530, 0.5, 1.0, -0.4, 0.4, 1.2, subcategory="carburatore"),
    Part("Carburatore 26", "aspirazione", 650, 0.3, 1.2, -0.5, 0.4, 1.5, subcategory="carburatore"),
    Part("Carburatore 28 PWK", "aspirazione", 840, 0.1, 1.6, -0.8, 0.4, 2.0, subcategory="carburatore"),
    Part("Corpo farfallato 32", "aspirazione", 980, 0.0, 2.0, -1.1, 0.5, 2.4, subcategory="carburatore"),
    Part("Corpo farfallato 36", "aspirazione", 1400, -0.2, 2.4, -1.4, 0.5, 2.9, subcategory="carburatore"),
    Part("Variatore Sport", "variatore", 410, 0.8, 0.3, 0.4, 0.4, 0.1),
    Part("Variatore Overrange", "variatore", 560, 0.3, 1.2, 0.0, 0.3, 0.8),
    Part("Variatore Hi-Speed", "variatore", 760, 0.2, 1.5, -0.1, 0.4, 1.0),
    Part("Variatore Hyper Transmission", "variatore", 1400, 0.0, 2.1, -0.2, 0.4, 1.8),
    Part("Rapporti corti", "trasmissione", 480, 0.9, -0.5, 0.7, 0.4, -0.4),
    Part("Rapporti lunghi", "trasmissione", 620, -0.2, 1.4, -0.1, 0.2, 0.9),
    Part("Cinghia kevlar", "trasmissione", 420, 0.2, 0.5, 0.1, 0.3, 0.3),
    Part("Coppia conica racing", "trasmissione", 1100, -0.2, 2.0, -0.3, 0.3, 1.6),
    Part("4.2g", "rulli", 110, 0.6, 0.8),
    Part("5.5g", "rulli", 110, 0.4, 0.2),
    Part("7.0g", "rulli", 110, 1.0, -0.4),
    Part("Frizione Intermedia", "frizione", 280, 0.4, 0.0, 0.0, 0.0, 0.0, 200),
    Part("Frizione Racing", "frizione", 430, 0.2, 0.2, 0.0, 0.0, 0.0, 1300),
    Part("Molle frizione dure", "frizione", 300, 0.1, 0.0, 0.1, 0.1, 0.0, 900),
    Part("Frizione stage 2", "frizione", 620, 0.2, 0.4, 0.0, 0.2, 0.3, 1600),
    Part("Centralina anticipo", "elettronica", 720, 0.2, 1.0, -0.2, 0.5, 1.2),
    Part("Accensione racing", "elettronica", 980, 0.0, 1.5, -0.4, 0.6, 1.7),
    Part("CDI full curve", "elettronica", 1180, -0.1, 2.0, -0.6, 0.6, 2.2),
]
CATEGORY_ORDER = [
    "cilindro",
    "albero",
    "scarico",
    "aspirazione",
    "pacchi lamellari",
    "filtri aria",
    "variatore",
    "trasmissione",
    "rulli",
    "frizione",
    "elettronica",
]
DIFFICULTIES = {
    "novellino": {"opp": 0.72, "reward": 0.8, "penalty": 0.65, "min_band": 0},
    "meccanico": {"opp": 1.0, "reward": 1.05, "penalty": 1.0, "min_band": 1},
    "preparatore": {"opp": 1.2, "reward": 1.4, "penalty": 1.25, "min_band": 2},
}
class GameEngine:
    def __init__(self, starter: Vehicle):
        self.build = Build(vehicle=starter)
    def opponent_stats(self) -> dict[str, float]:
        return {
            "accelerazione": random.uniform(6.8, 9.8),
            "allungo": random.uniform(6.5, 9.5),
            "coppia_bassi": random.uniform(6.0, 9.4),
            "grip": random.uniform(5.8, 8.4),
            "bilanciamento": random.uniform(5.8, 8.4),
        }
class ScooterTuningGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Scooter Tuning - Race Garage")
        self.root.geometry("1280x760")
        self.engine: GameEngine | None = None
        self.w_pressed = False
        self.s_pressed = False
        self.active_mode: str | None = None
        self.after_id: str | None = None
        self.log_text = tk.StringVar(value="Premi il pulsante per avviare la carriera.")
        self.vehicle_images: dict[str, tk.PhotoImage] = {}
        self.starter_vehicle = next((v for v in VEHICLES if v.name == "Yamaha Aerox"), next(v for v in VEHICLES if v.price == 0))
        self.start_overlay: ttk.Frame | None = None
        self._load_vehicle_images()
        self._build_layout()
        self._populate_shop()
        self._bind_keys()
        self._show_start_overlay()
    def _load_vehicle_images(self) -> None:
        base_dir = Path(__file__).resolve().parent
        aerox_candidates = (
            base_dir / "assets" / "yamaha_aerox.png",
            base_dir / "yamaha_aerox.png",
            Path("assets/yamaha_aerox.png"),
            Path("yamaha_aerox.png"),
        )
        for path in aerox_candidates:
            if not path.exists():
                continue
            try:
                img = tk.PhotoImage(file=str(path))
                # L'immagine allegata è grande: riduzione per adattarla al canvas gara.
                self.vehicle_images["aerox"] = img.subsample(3, 3)
                break
            except tk.TclError:
                continue
    def _bind_keys(self) -> None:
        for key in ("w", "W"):
            self.root.bind(f"<KeyPress-{key}>", lambda _: self._set_w(True))
            self.root.bind(f"<KeyRelease-{key}>", lambda _: self._set_w(False))
        for key in ("s", "S"):
            self.root.bind(f"<KeyPress-{key}>", lambda _: self._set_s(True))
            self.root.bind(f"<KeyRelease-{key}>", lambda _: self._set_s(False))
        self.root.bind("<KeyPress-r>", lambda _: self.start_sprint_race())
        self.root.bind("<KeyPress-R>", lambda _: self.start_sprint_race())
        self.root.bind("<KeyPress-i>", lambda _: self.start_wheelie_race())
        self.root.bind("<KeyPress-I>", lambda _: self.start_wheelie_race())
    def _set_w(self, v: bool) -> None:
        self.w_pressed = v
    def _set_s(self, v: bool) -> None:
        self.s_pressed = v
    def _show_start_overlay(self) -> None:
        if self.start_overlay is not None:
            return
        self.start_overlay = ttk.Frame(self.root, padding=28)
        self.start_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        card = ttk.Frame(self.start_overlay, padding=22)
        card.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(card, text="Scooter Tuning - Race Garage", font=("Arial", 17, "bold")).pack(pady=(0, 8))
        ttk.Label(card, text=f"Mezzo iniziale: {self.starter_vehicle.name}", foreground="#444").pack(pady=(0, 14))
        ttk.Button(card, text="Avvia carriera", command=self.start_game).pack(fill="x")
    def _build_layout(self) -> None:
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)
        left = ttk.Frame(main)
        center = ttk.Frame(main)
        right = ttk.Frame(main)
        left.pack(side="left", fill="y")
        center.pack(side="left", fill="both", expand=True, padx=8)
        right.pack(side="left", fill="y")
        ttk.Label(left, text="Mezzo iniziale", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Label(left, text=f"Starter carriera: {self.starter_vehicle.name}", foreground="#444").pack(anchor="w", pady=(2, 6))
        ttk.Button(left, text="Avvia gara sparo [R]", command=self.start_sprint_race).pack(fill="x", pady=2)
        ttk.Button(left, text="Avvia gara impennata [I]", command=self.start_wheelie_race).pack(fill="x", pady=2)
        ttk.Label(left, text="Difficoltà gare", font=("Arial", 10, "bold")).pack(anchor="w", pady=(6, 0))
        self.difficulty_combo = ttk.Combobox(left, values=["novellino", "meccanico", "preparatore"], state="readonly", width=18)
        self.difficulty_combo.set("meccanico")
        self.difficulty_combo.pack(anchor="w", pady=3)
        ttk.Label(left, text="W gas | S freno", foreground="#333").pack(anchor="w", pady=(2, 8))
        ttk.Label(left, text="Menu moto / mezzi", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Button(left, text="Apri concessionario", command=self.open_dealer_menu).pack(fill="x", pady=(4, 6))
        ttk.Label(left, text="(concessionario in finestra interattiva)", foreground="#555").pack(anchor="w", pady=(0, 6))
        ttk.Label(left, text="Negozio pezzi", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Button(left, text="Apri negozio", command=self.open_shop_menu).pack(fill="x", pady=4)
        ttk.Label(left, text="(il negozio si apre in una finestra interattiva)", foreground="#555").pack(anchor="w", pady=(0, 6))
        ttk.Label(left, text="Progressi", font=("Arial", 11, "bold")).pack(anchor="w")
        ttk.Button(left, text="Salva partita", command=self.save_game).pack(fill="x", pady=(4, 2))
        ttk.Button(left, text="Carica partita", command=self.load_game).pack(fill="x", pady=(0, 6))
        self.canvas = tk.Canvas(center, bg="#9ad0ff", width=700, height=440)
        self.canvas.pack(fill="both", expand=True)
        self.overlay = ttk.Label(center, text="Area gara", font=("Arial", 13, "bold"))
        self.overlay.pack(fill="x", pady=6)
        self.stats_text = tk.Text(right, width=44, height=31)
        self.stats_text.pack(fill="both", expand=True)
        self.stats_text.tag_configure("good", foreground="#198754")
        self.stats_text.tag_configure("bad", foreground="#d62828")
        self.stats_text.tag_configure("neutral", foreground="#000")
        self.stats_text.configure(state="disabled")
        graph_box = ttk.LabelFrame(right, text="Curve motore (coppia / cavalli)")
        graph_box.pack(fill="x", pady=(6, 6))
        self.graph_canvas = tk.Canvas(graph_box, width=320, height=180, bg="#ffffff", highlightthickness=1, highlightbackground="#c9c9c9")
        self.graph_canvas.pack(fill="x", padx=4, pady=4)
        ttk.Label(right, textvariable=self.log_text, wraplength=300, justify="left").pack(fill="x", pady=4)
    def _populate_shop(self) -> None:
        ordered = sorted(PARTS, key=lambda p: (CATEGORY_ORDER.index(p.category) if p.category in CATEGORY_ORDER else 99, *part_stage_range(p), p.name.lower()))
        self.shop_parts = ordered
        self.shop_parts_by_category: dict[str, list[Part]] = {}
        for part in ordered:
            self.shop_parts_by_category.setdefault(shop_category_label(part), []).append(part)
    def open_shop_menu(self) -> None:
        if not self.ensure_game():
            return
        win = tk.Toplevel(self.root)
        win.title("Negozio")
        win.geometry("1360x620")
        left = ttk.Frame(win, padding=8)
        left.pack(side="left", fill="y")
        mid = ttk.Frame(win, padding=8)
        mid.pack(side="left", fill="both", expand=True)
        right = ttk.LabelFrame(win, text="Confronto specifiche", padding=8)
        right.pack(side="left", fill="y", padx=(0, 8), pady=8)
        ttk.Label(left, text="Categorie", font=("Arial", 11, "bold")).pack(anchor="w")
        cat_list = tk.Listbox(left, width=22, height=20)
        cat_list.pack(fill="y", pady=4)
        categories = [c for c in CATEGORY_ORDER if c in self.shop_parts_by_category]
        for c in categories:
            cat_list.insert(tk.END, c.title())
        ttk.Label(mid, text="Pezzi disponibili", font=("Arial", 11, "bold")).pack(anchor="w")
        tree = ttk.Treeview(mid, columns=("nome", "costo", "spec", "rpm"), show="headings", height=20)
        tree.heading("nome", text="Nome")
        tree.heading("costo", text="€")
        tree.heading("spec", text="Specifiche")
        tree.heading("rpm", text="RPM")
        tree.column("nome", width=280, anchor="w")
        tree.column("costo", width=70, anchor="center")
        tree.column("spec", width=460, anchor="w")
        tree.column("rpm", width=90, anchor="center")
        tree.pack(fill="both", expand=True)
        compare_text = tk.Text(right, width=34, height=24)
        compare_text.pack(fill="both", expand=True)
        compare_text.tag_configure("good", foreground="#198754")
        compare_text.tag_configure("bad", foreground="#d62828")
        compare_text.tag_configure("neutral", foreground="#1f2937")
        compare_text.configure(state="disabled")
        selected_part: dict[str, Part | None] = {"part": None}
        def fill_parts(category: str) -> None:
            for i in tree.get_children():
                tree.delete(i)
            for idx, part in enumerate(self.shop_parts_by_category.get(category, [])):
                min_stage, max_stage = part_stage_range(part)
                specs = f"A{part.accel_mod:+.1f} L{part.top_end_mod:+.1f} B/M/A {part.low_mod:+.1f}/{part.mid_mod:+.1f}/{part.high_mod:+.1f} | stg {min_stage}-{max_stage}"
                tree.insert("", "end", iid=str(idx), values=(part.name, part.cost, specs, part.launch_rpm_mod))
        def render_compare(part: Part | None) -> None:
            base = self.engine.build.stats()
            compare_text.configure(state="normal")
            compare_text.delete("1.0", tk.END)
            compare_text.insert(tk.END, f"Mezzo: {self.engine.build.vehicle.name}\n", "neutral")
            compare_text.insert(tk.END, f"Soldi: {self.engine.build.money}€\n\n", "neutral")
            if not part:
                compare_text.insert(tk.END, "Seleziona un pezzo per vedere il confronto.\n", "neutral")
                compare_text.configure(state="disabled")
                return
            compare_text.insert(tk.END, f"Pezzo: {part.name}\n", "neutral")
            compare_text.insert(tk.END, f"Categoria: {part.category}\n\n", "neutral")
            # preview temporaneo
            slot = install_slot(part)
            old = self.engine.build.installed.get(slot)
            old_roll = self.engine.build.roll_weight
            old_rpm = self.engine.build.launch_rpm
            self.engine.build.installed[slot] = part
            if part.category == "rulli":
                self.engine.build.roll_weight = float(part.name.replace("g", ""))
            self.engine.build._recompute_clutch_rpm()
            preview = self.engine.build.stats()
            if old:
                self.engine.build.installed[slot] = old
            else:
                del self.engine.build.installed[slot]
            self.engine.build.roll_weight = old_roll
            self.engine.build.launch_rpm = old_rpm
            fields = [
                ("accelerazione", "Accelerazione"),
                ("allungo", "Allungo"),
                ("coppia_bassi", "Coppia bassi"),
                ("coppia_medi", "Coppia medi"),
                ("coppia_alti", "Coppia alti"),
                ("rpm_attacco", "RPM attacco"),
            ]
            for key, label in fields:
                b = base[key]
                d = preview[key] - b
                if d > 0.01:
                    compare_text.insert(tk.END, f"{label}: {b:.2f}  ↑ +{d:.2f}\n", "good")
                elif d < -0.01:
                    compare_text.insert(tk.END, f"{label}: {b:.2f}  ↓ {d:.2f}\n", "bad")
                else:
                    compare_text.insert(tk.END, f"{label}: {b:.2f}  = +0.00\n", "neutral")
            compare_text.configure(state="disabled")
        def on_cat_select(_: object = None) -> None:
            sel = cat_list.curselection()
            if not sel:
                return
            fill_parts(categories[sel[0]])
            selected_part["part"] = None
            render_compare(None)
        def on_part_select(_: object = None) -> None:
            cat_sel = cat_list.curselection()
            part_sel = tree.selection()
            if not cat_sel or not part_sel:
                selected_part["part"] = None
                render_compare(None)
                return
            category = categories[cat_sel[0]]
            selected_part["part"] = self.shop_parts_by_category[category][int(part_sel[0])]
            render_compare(selected_part["part"])
        def buy_and_close() -> None:
            part = selected_part["part"]
            if not part:
                messagebox.showinfo("Negozio", "Seleziona un pezzo da comprare.", parent=win)
                return
            self.log_text.set(self.engine.build.install(part))
            self.refresh_stats_with_preview()
            win.destroy()
        tree.bind("<<TreeviewSelect>>", on_part_select)
        cat_list.bind("<<ListboxSelect>>", on_cat_select)
        btns = ttk.Frame(mid)
        btns.pack(fill="x", pady=(6, 0))
        ttk.Button(btns, text="Compra e monta", command=buy_and_close).pack(side="left")
        ttk.Button(btns, text="Chiudi", command=win.destroy).pack(side="left", padx=6)
        if categories:
            cat_list.selection_set(0)
            on_cat_select()
    def _vehicle_rows(self) -> list[tuple[int, Vehicle, str]]:
        rows: list[tuple[int, Vehicle, str]] = []
        if not self.engine:
            return rows
        for idx, v in enumerate(VEHICLES):
            if v.name in self.engine.build.owned_vehicles:
                state = "SELEZIONATO" if self.engine.build.vehicle.name == v.name else "Posseduto"
            else:
                state = "Da comprare"
            rows.append((idx, v, state))
        return rows
    def _refresh_vehicle_menu(self) -> None:
        # mantenuto per compatibilità con chiamate esistenti
        return
    def open_dealer_menu(self) -> None:
        if not self.ensure_game():
            return
        win = tk.Toplevel(self.root)
        win.title("Concessionario")
        win.geometry("760x460")
        ttk.Label(win, text="Concessionario moto/scooter", font=("Arial", 12, "bold")).pack(anchor="w", padx=8, pady=(8, 4))
        tree = ttk.Treeview(win, columns=("nome", "tipo", "prezzo", "stato"), show="headings", height=14)
        for c, w, a in (("nome", 260, "w"), ("tipo", 90, "center"), ("prezzo", 90, "center"), ("stato", 130, "center")):
            tree.heading(c, text=c.capitalize())
            tree.column(c, width=w, anchor=a)
        tree.pack(fill="both", expand=True, padx=8, pady=4)
        def refill() -> None:
            for i in tree.get_children():
                tree.delete(i)
            for idx, v, state in self._vehicle_rows():
                tree.insert("", "end", iid=str(idx), values=(v.name, v.kind, v.price, state))
        def selected_vehicle() -> Vehicle | None:
            sel = tree.selection()
            if not sel:
                return None
            return VEHICLES[int(sel[0])]
        def buy_vehicle() -> None:
            v = selected_vehicle()
            if not v:
                messagebox.showinfo("Concessionario", "Seleziona un mezzo.", parent=win)
                return
            self.log_text.set(self.engine.build.buy_vehicle(v))
            refill()
            self.refresh_stats_with_preview()
        def select_vehicle() -> None:
            v = selected_vehicle()
            if not v:
                messagebox.showinfo("Concessionario", "Seleziona un mezzo.", parent=win)
                return
            self.log_text.set(self.engine.build.select_vehicle(v))
            refill()
            self.refresh_stats_with_preview()
        btns = ttk.Frame(win)
        btns.pack(fill="x", padx=8, pady=(4, 8))
        ttk.Button(btns, text="Compra mezzo", command=buy_vehicle).pack(side="left")
        ttk.Button(btns, text="Seleziona mezzo", command=select_vehicle).pack(side="left", padx=6)
        ttk.Button(btns, text="Chiudi", command=win.destroy).pack(side="left", padx=6)
        refill()
    def save_game(self) -> None:
        if not self.ensure_game():
            return
        path = filedialog.asksaveasfilename(
            title="Salva partita",
            defaultextension=".json",
            filetypes=[("Save files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        payload = {
            "version": 1,
            "difficulty": self.difficulty_combo.get(),
            "build": self.engine.build.to_dict(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        self.log_text.set(f"Partita salvata in: {path}")
    def load_game(self) -> None:
        path = filedialog.askopenfilename(
            title="Carica partita",
            filetypes=[("Save files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if not isinstance(payload, dict) or "build" not in payload:
                raise ValueError("Formato salvataggio non valido")
            loaded_build = Build.from_dict(payload["build"])
            self.engine = GameEngine(loaded_build.vehicle)
            self.engine.build = loaded_build
            difficulty = payload.get("difficulty", "meccanico")
            if difficulty in ("novellino", "meccanico", "preparatore"):
                self.difficulty_combo.set(difficulty)
            if self.start_overlay is not None:
                self.start_overlay.destroy()
                self.start_overlay = None
            self.log_text.set(f"Partita caricata da: {path}")
            self.refresh_stats_with_preview()
        except Exception as exc:
            messagebox.showerror("Caricamento fallito", f"Impossibile caricare il file\n{exc}")
    def start_game(self) -> None:
        if self.engine:
            return
        starter = self.starter_vehicle
        self.engine = GameEngine(starter)
        self.log_text.set(f"Carriera avviata con {starter.name}.")
        if self.start_overlay is not None:
            self.start_overlay.destroy()
            self.start_overlay = None
        self._refresh_vehicle_menu()
        self.refresh_stats_with_preview()
    def ensure_game(self) -> bool:
        if not self.engine:
            messagebox.showwarning("Attenzione", "Prima avvia la carriera dalla schermata iniziale.")
            return False
        return True
    def refresh_stats_with_preview(self) -> None:
        if not self.engine:
            return
        base = self.engine.build.stats()
        self.stats_text.configure(state="normal")
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert(tk.END, f"Mezzo: {self.engine.build.vehicle.name}\nSoldi: {self.engine.build.money}€\nStage attuale: {self.engine.build.current_stage()}\n\n", "neutral")
        self.stats_text.insert(tk.END, "Montaggio attuale:\n", "neutral")
        if self.engine.build.installed:
            for cat, part in sorted(self.engine.build.installed.items()):
                self.stats_text.insert(tk.END, f"- {slot_label(cat)}: {part.name}\n", "neutral")
        else:
            self.stats_text.insert(tk.END, "- Nessun pezzo montato\n", "neutral")
        self.stats_text.insert(tk.END, "\n", "neutral")
        for key, label in [("accelerazione", "Accelerazione"), ("allungo", "Allungo"), ("coppia_bassi", "Bassi"), ("coppia_medi", "Medi"), ("coppia_alti", "Alti"), ("rpm_attacco", "RPM attacco")]:
            v = base[key]
            self.stats_text.insert(tk.END, f"{label}: {v:.2f}\n", "neutral")
        self.stats_text.configure(state="disabled")
        self._draw_engine_graph(base)
    def _estimate_engine_curves(self, stats: dict[str, float]) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        rpm_points = [3000, 4500, 6000, 7500, 9000, 10500, 12000]
        torque_curve: list[tuple[float, float]] = []
        hp_curve: list[tuple[float, float]] = []
        low = stats["coppia_bassi"]
        mid = stats["coppia_medi"]
        high = stats["coppia_alti"]
        for rpm in rpm_points:
            if rpm <= 5000:
                t = low * (0.85 + (rpm - 3000) / 5000)
            elif rpm <= 8500:
                t = mid * (0.95 + (rpm - 5000) / 12000)
            else:
                t = high * (0.9 + (12000 - rpm) / 24000)
            t = max(1.0, t)
            hp = max(0.4, (t * rpm) / 7023.0 - 1.8)
            torque_curve.append((rpm, t))
            hp_curve.append((rpm, hp))
        return torque_curve, hp_curve
    def _draw_engine_graph(self, stats: dict[str, float]) -> None:
        c = self.graph_canvas
        c.delete("all")
        w = int(c.winfo_width() or 320)
        h = int(c.winfo_height() or 180)
        pad_l, pad_r, pad_t, pad_b = 34, 34, 24, 24
        c.create_rectangle(0, 0, w, h, fill="#ffffff", outline="")
        c.create_rectangle(pad_l, pad_t, w - pad_r, h - pad_b, outline="#b8c1cc")
        torque, hp = self._estimate_engine_curves(stats)
        max_torque = max(v for _, v in torque) * 1.15
        max_hp = max(v for _, v in hp) * 1.15
        min_rpm, max_rpm = torque[0][0], torque[-1][0]
        def x_of(rpm: float) -> float:
            return pad_l + (rpm - min_rpm) / (max_rpm - min_rpm) * (w - pad_l - pad_r)
        def y_tq(val: float) -> float:
            return h - pad_b - (val / max_torque) * (h - pad_t - pad_b)
        def y_hp(val: float) -> float:
            return h - pad_b - (val / max_hp) * (h - pad_t - pad_b)
        for rpm in (3000, 6000, 9000, 12000):
            x = x_of(rpm)
            c.create_line(x, pad_t, x, h - pad_b, fill="#eef1f5")
            c.create_text(x, h - 10, text=str(int(rpm/1000)) + "k", fill="#7d8794", font=("Arial", 8))
        for frac in (0.25, 0.5, 0.75):
            y = h - pad_b - frac * (h - pad_t - pad_b)
            c.create_line(pad_l, y, w - pad_r, y, fill="#eef1f5")
        tq_points = [(x_of(r), y_tq(v)) for r, v in torque]
        hp_points = [(x_of(r), y_hp(v)) for r, v in hp]
        c.create_line(*[coord for p in tq_points for coord in p], fill="#2563eb", width=2, smooth=True)
        c.create_line(*[coord for p in hp_points for coord in p], fill="#dc2626", width=2, smooth=True)
        # Assi: sinistra coppia, destra cavalli
        for frac in (0.0, 0.5, 1.0):
            tq_val = max_torque * frac
            hp_val = max_hp * frac
            y = h - pad_b - frac * (h - pad_t - pad_b)
            c.create_text(18, y, text=f"{tq_val:.1f}", fill="#2563eb", font=("Arial", 8))
            c.create_text(w - 16, y, text=f"{hp_val:.1f}", fill="#dc2626", font=("Arial", 8))
        c.create_text(17, pad_t - 8, text="Nm", fill="#2563eb", font=("Arial", 8, "bold"))
        c.create_text(w - 16, pad_t - 8, text="HP", fill="#dc2626", font=("Arial", 8, "bold"))
        c.create_text(pad_l + 52, pad_t + 10, text="Coppia", fill="#2563eb", font=("Arial", 9, "bold"))
        c.create_text(pad_l + 120, pad_t + 10, text="Cavalli", fill="#dc2626", font=("Arial", 9, "bold"))
    def _draw_scene(self, bg_offset: float) -> tuple[float, float]:
        self.canvas.delete("all")
        w, h = self.canvas.winfo_width() or 700, self.canvas.winfo_height() or 440
        lane1, lane2 = h * 0.67, h * 0.84
        self.canvas.create_rectangle(0, 0, w, h * 0.56, fill="#90d5ff", outline="")
        self.canvas.create_rectangle(0, h * 0.56, w, h, fill="#333", outline="")
        self.canvas.create_rectangle(0, lane1 - 30, w, lane1 + 18, fill="#4a4d52", outline="")
        self.canvas.create_rectangle(0, lane2 - 30, w, lane2 + 18, fill="#3f4248", outline="")
        for i in range(-2, 14):
            x = (i * 120 + bg_offset) % (w + 120) - 120
            self.canvas.create_rectangle(x, lane1 - 8, x + 55, lane1 - 2, fill="white", outline="")
            self.canvas.create_rectangle(x, lane2 - 8, x + 55, lane2 - 2, fill="white", outline="")
        return lane1 + 6, lane2 + 6
    def _draw_vehicle(self, x: float, ground_y: float, vehicle: Vehicle, angle: float = 0.0, wheelie: bool = False) -> None:
        if vehicle.style == "aerox" and not wheelie and abs(angle) < 0.001 and "aerox" in self.vehicle_images:
            self.canvas.create_image(x, ground_y - 72, image=self.vehicle_images["aerox"], anchor="center")
            return
        rear_x, front_x = x - 24, x + 30
        rear_y = ground_y - 13
        rear_center = (rear_x, rear_y)
        theta = math.radians(-(max(0.0, min(89.0, angle)) if wheelie else angle))
        def rot(px: float, py: float) -> tuple[float, float]:
            dx, dy = px - rear_center[0], py - rear_center[1]
            rx = rear_center[0] + dx * math.cos(theta) - dy * math.sin(theta)
            ry = rear_center[1] + dx * math.sin(theta) + dy * math.cos(theta)
            return rx, ry
        front_cx, front_cy = rot(front_x, rear_y)
        wheel_r = 12
        self.canvas.create_oval(rear_x - wheel_r, rear_y - wheel_r, rear_x + wheel_r, rear_y + wheel_r, fill="#111")
        self.canvas.create_oval(front_cx - wheel_r, front_cy - wheel_r, front_cx + wheel_r, front_cy + wheel_r, fill="#111")
        c = vehicle.color
        if vehicle.style in ("aerox", "phantom", "runner", "sr"):
            body = [(x - 44, rear_y - 14), (x + 38, rear_y - 18), (x + 16, rear_y + 3), (x - 30, rear_y + 7)]
        elif vehicle.style in ("booster", "zip"):
            body = [(x - 42, rear_y - 10), (x + 24, rear_y - 10), (x + 20, rear_y + 8), (x - 30, rear_y + 10)]
        else:  # moto
            body = [(x - 48, rear_y - 16), (x + 44, rear_y - 20), (x + 30, rear_y + 4), (x - 35, rear_y + 9)]
        body_rot = [rot(px, py) for px, py in body]
        self.canvas.create_polygon(*[coord for p in body_rot for coord in p], fill=c, outline="#111")
    def _cancel_loop(self) -> None:
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
    def _difficulty_settings(self) -> dict[str, float]:
        level = (self.difficulty_combo.get() if hasattr(self, "difficulty_combo") else "meccanico").lower()
        return DIFFICULTIES.get(level, DIFFICULTIES["meccanico"])
    def _current_cylinder_band(self) -> int:
        if not self.engine:
            return 0
        st = self.engine.build.current_stage()
        if st <= 3:
            return 0
        if st <= 6:
            return 1
        return 2
    def _can_win_selected_difficulty(self) -> bool:
        diff = self._difficulty_settings()
        return self._current_cylinder_band() >= int(diff.get("min_band", 0))
    def start_sprint_race(self) -> None:
        if not self.ensure_game():
            return
        self._cancel_loop()
        self.active_mode = "sprint"
        self.player_x = self.enemy_x = 110.0
        self.player_speed = self.enemy_speed = 0.0
        self.enemy_vehicle = random.choice(VEHICLES)
        diff = self._difficulty_settings()
        self.sprint_allowed_win = self._can_win_selected_difficulty()
        self.enemy_stats = self.engine.opponent_stats()
        self.enemy_stats["accelerazione"] *= diff["opp"]
        self.enemy_stats["allungo"] *= diff["opp"]
        self.enemy_stats["coppia_bassi"] *= diff["opp"]
        self.sprint_player_cap = 1.0 if self.sprint_allowed_win else 0.9
        self.sprint_enemy_boost = 1.0 if self.sprint_allowed_win else 1.2
        self.bg_offset = 0.0
        self.sprint_time = 0.0
        self.overlay.configure(text="Sparo: 3..2..1.. Tieni W")
        self.countdown = 3
        self._sprint_countdown_tick()
    def _sprint_countdown_tick(self) -> None:
        y1, y2 = self._draw_scene(self.bg_offset)
        self._draw_vehicle(self.player_x, y1, self.engine.build.vehicle)
        self._draw_vehicle(self.enemy_x, y2, self.enemy_vehicle)
        self.canvas.create_text(520, 80, text=str(self.countdown), font=("Arial", 66, "bold"), fill="white")
        self.countdown -= 1
        self.after_id = self.root.after(800, self._sprint_countdown_tick) if self.countdown >= 0 else self.root.after(60, self._sprint_loop)
    def _sprint_loop(self) -> None:
        if self.active_mode != "sprint":
            return
        dt = 0.03
        st = self.engine.build.stats()
        p_top = (19 + st["allungo"] * 2.8) * self.sprint_player_cap
        e_top = (19 + self.enemy_stats["allungo"] * 2.7) * self.sprint_enemy_boost
        player_throttle = 1.0 if self.w_pressed else 0.15
        enemy_throttle = random.uniform(0.58, 0.94)
        accel_eff = max(0.35, 1.0 - self.player_speed / max(1.0, p_top))
        enemy_accel_eff = max(0.35, 1.0 - self.enemy_speed / max(1.0, e_top))
        self.player_speed = min(p_top, self.player_speed + st["accelerazione"] * player_throttle * (0.65 + accel_eff) * dt * 4.3)
        self.enemy_speed = min(e_top, self.enemy_speed + self.enemy_stats["accelerazione"] * self.sprint_enemy_boost * enemy_throttle * (0.65 + enemy_accel_eff) * dt * 4.1)
        if not self.sprint_allowed_win:
            self.enemy_speed = max(self.enemy_speed, min(e_top, self.player_speed + 0.35))
        self.player_x += self.player_speed * dt * 9.2
        self.enemy_x += self.enemy_speed * dt * 9.2
        self.bg_offset -= max(2.5, self.player_speed * 0.7)
        y1, y2 = self._draw_scene(self.bg_offset)
        self._draw_vehicle(self.player_x, y1, self.engine.build.vehicle)
        self._draw_vehicle(self.enemy_x, y2, self.enemy_vehicle)
        finish = 1180
        self.canvas.create_line(finish, 230, finish, 430, fill="#ffd60a", width=4, dash=(10, 8))
        # Tachimetro calibrato su target realistici in base al mezzo/setup
        if self.engine.build.vehicle.kind == "moto":
            dial_max = 180.0
            target_kmh = 85.0 + st["allungo"] * 8.0 + st["coppia_alti"] * 3.0
        else:
            dial_max = 140.0
            target_kmh = 50.0 + st["allungo"] * 6.0 + st["coppia_alti"] * 2.0
        speed_ratio = self.player_speed / max(1.0, p_top)
        kmh = max(0.0, min(target_kmh, target_kmh * speed_ratio) - 35.0)
        self.canvas.create_oval(35, 25, 185, 175, fill="#0f1720", outline="#8ea1b0", width=2)
        self.canvas.create_arc(50, 40, 170, 160, start=30, extent=300, style="arc", outline="#6c7a86", width=3)
        speed_norm = max(0.0, min(1.0, kmh / dial_max))
        needle_angle = 210 - (speed_norm * 240)
        nx = 110 + 48 * math.cos(math.radians(needle_angle))
        ny = 100 - 48 * math.sin(math.radians(needle_angle))
        self.canvas.create_line(110, 100, nx, ny, fill="#ff3b30", width=3)
        self.canvas.create_oval(104, 94, 116, 106, fill="#dce1e6", outline="")
        self.canvas.create_text(110, 135, text=f"{kmh:.0f} km/h", fill="#ffffff", font=("Arial", 12, "bold"))
        self.canvas.create_text(110, 152, text=f"TACHIMETRO max {int(dial_max)}", fill="#9fb3c8", font=("Arial", 8, "bold"))
        self.sprint_time += dt
        if self.player_x >= finish or self.enemy_x >= finish or self.sprint_time > 24:
            self.active_mode = None
            diff = self._difficulty_settings()
            allowed = self.sprint_allowed_win
            if not allowed and self.player_x >= self.enemy_x:
                self.enemy_x = self.player_x + 6
            if self.player_x > self.enemy_x and allowed:
                gain = int((220 + (self.player_x - self.enemy_x) * 0.55) * diff["reward"])
                self.engine.build.money += gain
                self.log_text.set(f"Vittoria sparo ({self.difficulty_combo.get()}) +{gain}€")
            else:
                malus = int(90 * diff["penalty"])
                self.engine.build.money = max(0, self.engine.build.money - malus)
                if not allowed:
                    self.log_text.set(f"Sconfitta sparo: serve cilindro più spinto per {self.difficulty_combo.get()} (-{malus}€)")
                else:
                    self.log_text.set(f"Sconfitta sparo ({self.difficulty_combo.get()}) -{malus}€")
            self.refresh_stats_with_preview()
            return
        self.after_id = self.root.after(int(dt * 1000), self._sprint_loop)
    def start_wheelie_race(self) -> None:
        if not self.ensure_game():
            return
        self._cancel_loop()
        self.active_mode = "wheelie"
        self.overlay.configure(text="Impennata Flappy: W tiene su, oltre 90° = schienata")
        st = self.engine.build.stats()
        diff = self._difficulty_settings()
        enemy = self.engine.opponent_stats()
        enemy["accelerazione"] *= diff["opp"]
        enemy["coppia_bassi"] *= diff["opp"]
        enemy["grip"] *= diff["opp"]
        enemy["bilanciamento"] *= diff["opp"]
        self.enemy_vehicle = random.choice(VEHICLES)
        self.player_angle = self.enemy_angle = 0.0
        self.player_vel = self.enemy_vel = 0.0
        self.player_time = self.enemy_time = 0.0
        self.player_alive = self.enemy_alive = True
        self.wheelie_elapsed = 0.0
        self.wheelie_gravity = 40.0
        self.player_lift = 66.0 + st["coppia_bassi"] * 1.8 + st["accelerazione"] * 1.3
        self.enemy_lift = 54.0 + enemy["coppia_bassi"] * 1.6 + enemy["accelerazione"] * 1.1
        self.enemy_target = 34.0 + diff["opp"] * 6.0
        self.after_id = self.root.after(35, self._wheelie_loop)
    def _wheelie_loop(self) -> None:
        if self.active_mode != "wheelie":
            return
        dt = 0.03
        self.wheelie_elapsed += dt
        if self.player_alive:
            gas = 1.0 if self.w_pressed else 0.0
            brake = 1.0 if self.s_pressed else 0.0
            self.player_vel += (-self.wheelie_gravity + gas * self.player_lift - brake * 28.0) * dt
            self.player_vel *= 0.985
            self.player_angle += self.player_vel * dt * 3.2
            if self.player_angle > 2.0:
                self.player_time += dt
            if (self.wheelie_elapsed > 0.45 and self.player_angle <= -2.0) or self.player_angle >= 90.0:
                self.player_alive = False
        if self.enemy_alive:
            ai_gas = 1.0 if self.enemy_angle < self.enemy_target else 0.0
            ai_brake = 0.45 if self.enemy_angle > self.enemy_target + 15 else 0.0
            ai_jitter = random.uniform(-6.0, 6.0)
            self.enemy_vel += (-self.wheelie_gravity + ai_gas * self.enemy_lift - ai_brake * 24.0 + ai_jitter) * dt
            self.enemy_vel *= 0.986
            self.enemy_angle += self.enemy_vel * dt * 3.0
            if self.enemy_angle > 2.0:
                self.enemy_time += dt
            if (self.wheelie_elapsed > 0.45 and self.enemy_angle <= -2.0) or self.enemy_angle >= 90.0:
                self.enemy_alive = False
        if self.wheelie_elapsed > 30:
            self.player_alive = False
            self.enemy_alive = False
        self.bg_offset = getattr(self, "bg_offset", 0.0) - 2.5
        y1, y2 = self._draw_scene(self.bg_offset)
        self._draw_vehicle(280, y1, self.engine.build.vehicle, angle=self.player_angle, wheelie=True)
        self._draw_vehicle(280, y2, self.enemy_vehicle, angle=self.enemy_angle, wheelie=True)
        self.canvas.create_text(250, 235, text=f"Tu {self.player_time:.1f}s | ang {self.player_angle:.1f}°", fill="white", font=("Arial", 12, "bold"))
        self.canvas.create_text(250, 305, text=f"Rivale {self.enemy_time:.1f}s | ang {self.enemy_angle:.1f}°", fill="white", font=("Arial", 12, "bold"))
        if not self.player_alive and not self.enemy_alive:
            self.active_mode = None
            diff = self._difficulty_settings()
            if self.player_time >= self.enemy_time:
                gain = int((220 + (self.player_time - self.enemy_time) * 75) * diff["reward"])
                self.engine.build.money += gain
                self.log_text.set(f"Vittoria impennata ({self.difficulty_combo.get()}) +{gain}€")
            else:
                malus = int(80 * diff["penalty"])
                self.engine.build.money = max(0, self.engine.build.money - malus)
                self.log_text.set(f"Sconfitta impennata ({self.difficulty_combo.get()}) -{malus}€")
            self.refresh_stats_with_preview()
            return
        self.after_id = self.root.after(int(dt * 1000), self._wheelie_loop)
def main() -> None:
    root = tk.Tk()
    ScooterTuningGUI(root)
    root.mainloop()
if __name__ == "__main__":
    main()
