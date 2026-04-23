from __future__ import annotations

from dataclasses import dataclass
from math import pi, sqrt
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class TransformerInput:
    power_kva: float
    hv_kv: float
    lv_kv: float
    frequency_hz: float = 50.0
    uk_percent: float = 6.0
    temp_rise_c: float = 60.0


@dataclass(frozen=True)
class CostCatalog:
    copper_per_kg: float = 11.0
    steel_core_per_kg: float = 2.8
    steel_tank_per_kg: float = 2.4
    oil_per_liter: float = 1.6
    test_percent: float = 0.025
    logistics_per_kg: float = 0.35
    overhead_percent: float = 0.12


@dataclass(frozen=True)
class DesignVariant:
    flux_density_t: float
    current_density_a_mm2: float
    stacking_factor: float


@dataclass
class TransformerDesign:
    variant: DesignVariant
    electrical: Dict[str, float]
    mechanical: Dict[str, float]
    bom: List[Dict[str, float | str]]
    costs: Dict[str, float]
    total_cost: float


def estimate_electrical(inp: TransformerInput, variant: DesignVariant) -> Dict[str, float]:
    s_va = inp.power_kva * 1000
    i_hv = s_va / (sqrt(3) * inp.hv_kv * 1000)
    i_lv = s_va / (sqrt(3) * inp.lv_kv * 1000)

    # Very compact empirical transformer sizing approximation.
    e_per_turn = 0.45 * sqrt(inp.power_kva)
    turns_hv = max(50.0, (inp.hv_kv * 1000) / e_per_turn)
    turns_lv = max(3.0, (inp.lv_kv * 1000) / e_per_turn)

    area_hv_mm2 = i_hv / variant.current_density_a_mm2
    area_lv_mm2 = i_lv / variant.current_density_a_mm2

    net_core_area_cm2 = (e_per_turn * 10_000) / (4.44 * inp.frequency_hz * variant.flux_density_t)
    core_diameter_mm = sqrt((4 * net_core_area_cm2 * 100) / pi)

    mean_length_turn_hv_m = pi * (core_diameter_mm + 80) / 1000
    mean_length_turn_lv_m = pi * (core_diameter_mm + 40) / 1000

    copper_hv_kg = turns_hv * mean_length_turn_hv_m * area_hv_mm2 * 8.96e-3
    copper_lv_kg = turns_lv * mean_length_turn_lv_m * area_lv_mm2 * 8.96e-3

    return {
        "i_hv_a": i_hv,
        "i_lv_a": i_lv,
        "turns_hv": turns_hv,
        "turns_lv": turns_lv,
        "cond_hv_mm2": area_hv_mm2,
        "cond_lv_mm2": area_lv_mm2,
        "core_area_cm2": net_core_area_cm2,
        "core_diameter_mm": core_diameter_mm,
        "copper_hv_kg": copper_hv_kg,
        "copper_lv_kg": copper_lv_kg,
    }


def estimate_mechanical(inp: TransformerInput, electrical: Dict[str, float], variant: DesignVariant) -> Dict[str, float]:
    core_stack_height_mm = electrical["core_diameter_mm"] * 2.2 / variant.stacking_factor
    core_weight_kg = 3.3 * electrical["core_area_cm2"] * core_stack_height_mm / 1000

    active_part_height_mm = core_stack_height_mm + 220
    active_part_diameter_mm = electrical["core_diameter_mm"] + 260

    tank_length_m = active_part_diameter_mm / 1000 + 0.25
    tank_width_m = active_part_diameter_mm / 1000 + 0.18
    tank_height_m = active_part_height_mm / 1000 + 0.25

    tank_surface_m2 = 2 * (
        tank_length_m * tank_width_m
        + tank_length_m * tank_height_m
        + tank_width_m * tank_height_m
    )
    tank_steel_kg = tank_surface_m2 * 7.85 * 0.006 * 1000

    radiator_area_m2 = max(2.0, inp.power_kva / 100)
    radiator_weight_kg = radiator_area_m2 * 14.0

    oil_volume_l = max(120.0, 0.6 * inp.power_kva + tank_length_m * tank_width_m * tank_height_m * 150)

    cover_weight_kg = tank_length_m * tank_width_m * 7.85 * 0.008 * 1000

    return {
        "core_weight_kg": core_weight_kg,
        "tank_length_m": tank_length_m,
        "tank_width_m": tank_width_m,
        "tank_height_m": tank_height_m,
        "tank_steel_kg": tank_steel_kg,
        "cover_weight_kg": cover_weight_kg,
        "radiator_area_m2": radiator_area_m2,
        "radiator_weight_kg": radiator_weight_kg,
        "oil_volume_l": oil_volume_l,
    }


def build_bom(electrical: Dict[str, float], mechanical: Dict[str, float]) -> List[Dict[str, float | str]]:
    return [
        {"item": "Bobinage MT (Cuivre)", "qty": round(electrical["copper_hv_kg"], 2), "unit": "kg"},
        {"item": "Bobinage BT (Cuivre)", "qty": round(electrical["copper_lv_kg"], 2), "unit": "kg"},
        {"item": "Circuit magnétique", "qty": round(mechanical["core_weight_kg"], 2), "unit": "kg"},
        {"item": "Cuve", "qty": round(mechanical["tank_steel_kg"], 2), "unit": "kg"},
        {"item": "Couvercle", "qty": round(mechanical["cover_weight_kg"], 2), "unit": "kg"},
        {"item": "Panneaux à ondes", "qty": round(mechanical["radiator_weight_kg"], 2), "unit": "kg"},
        {"item": "Remplissage huile", "qty": round(mechanical["oil_volume_l"], 2), "unit": "L"},
    ]


def estimate_costs(
    inp: TransformerInput,
    electrical: Dict[str, float],
    mechanical: Dict[str, float],
    catalog: CostCatalog,
) -> Tuple[Dict[str, float], float]:
    copper_total_kg = electrical["copper_hv_kg"] + electrical["copper_lv_kg"]
    core_kg = mechanical["core_weight_kg"]
    tank_total_kg = mechanical["tank_steel_kg"] + mechanical["cover_weight_kg"] + mechanical["radiator_weight_kg"]

    costs = {
        "copper": copper_total_kg * catalog.copper_per_kg,
        "core": core_kg * catalog.steel_core_per_kg,
        "tank_cover_radiator": tank_total_kg * catalog.steel_tank_per_kg,
        "oil": mechanical["oil_volume_l"] * catalog.oil_per_liter,
    }

    subtotal = sum(costs.values())
    costs["tests"] = subtotal * catalog.test_percent
    costs["delivery"] = (copper_total_kg + core_kg + tank_total_kg) * catalog.logistics_per_kg
    costs["overhead"] = subtotal * catalog.overhead_percent

    total = sum(costs.values())
    return costs, total


def evaluate_design(inp: TransformerInput, variant: DesignVariant, catalog: CostCatalog | None = None) -> TransformerDesign:
    catalog = catalog or CostCatalog()
    electrical = estimate_electrical(inp, variant)
    mechanical = estimate_mechanical(inp, electrical, variant)
    bom = build_bom(electrical, mechanical)
    costs, total = estimate_costs(inp, electrical, mechanical, catalog)
    return TransformerDesign(variant, electrical, mechanical, bom, costs, total)


def optimize_design(inp: TransformerInput, max_iter: int = 200) -> TransformerDesign:
    # Business-aware heuristic search (lightweight AI-style optimization)
    candidate_grid = [
        DesignVariant(b, j, k)
        for b in (1.45, 1.50, 1.55, 1.60)
        for j in (1.8, 2.0, 2.2, 2.4)
        for k in (0.90, 0.92, 0.94)
    ]

    best: TransformerDesign | None = None
    count = 0
    for variant in candidate_grid:
        if count >= max_iter:
            break
        design = evaluate_design(inp, variant)

        # Penalty terms to preserve technical realism.
        penalties = 0.0
        if design.electrical["cond_lv_mm2"] < 5:
            penalties += 15_000
        if design.mechanical["oil_volume_l"] < 150:
            penalties += 12_000
        if design.mechanical["tank_height_m"] > 3.0:
            penalties += 7_000

        score = design.total_cost + penalties
        if best is None or score < best.total_cost:
            design.total_cost = score
            best = design
        count += 1

    if best is None:
        raise RuntimeError("Impossible de générer une variante optimale.")

    return best
