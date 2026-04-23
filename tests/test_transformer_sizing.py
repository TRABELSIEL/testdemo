from src.transformer_sizing import TransformerInput, evaluate_design, optimize_design, DesignVariant


def test_evaluate_design_generates_bom_and_cost():
    inp = TransformerInput(power_kva=1000, hv_kv=20, lv_kv=0.4)
    variant = DesignVariant(flux_density_t=1.55, current_density_a_mm2=2.2, stacking_factor=0.92)

    design = evaluate_design(inp, variant)

    assert len(design.bom) == 7
    assert design.costs["copper"] > 0
    assert design.total_cost > 0


def test_optimize_design_returns_plausible_variant():
    inp = TransformerInput(power_kva=630, hv_kv=15, lv_kv=0.4)
    best = optimize_design(inp)

    assert best.variant.flux_density_t in (1.45, 1.50, 1.55, 1.60)
    assert best.mechanical["oil_volume_l"] >= 120
    assert best.total_cost > 0
