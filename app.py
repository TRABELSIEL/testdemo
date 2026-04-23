from src.transformer_sizing import TransformerInput, optimize_design


def main() -> None:
    print("=== Application de dimensionnement transformateur ===")
    power_kva = float(input("Puissance (kVA): "))
    hv_kv = float(input("Tension MT (kV): "))
    lv_kv = float(input("Tension BT (kV): "))

    design = optimize_design(TransformerInput(power_kva=power_kva, hv_kv=hv_kv, lv_kv=lv_kv))

    print("\n--- Variante optimale (algorithme métier + IA heuristique) ---")
    print(f"B (T): {design.variant.flux_density_t}")
    print(f"J (A/mm²): {design.variant.current_density_a_mm2}")
    print(f"Facteur d'empilage: {design.variant.stacking_factor}")

    print("\n--- BOM ---")
    for line in design.bom:
        print(f"- {line['item']}: {line['qty']} {line['unit']}")

    print("\n--- Coûts ---")
    for k, v in design.costs.items():
        print(f"- {k}: {v:,.2f}")
    print(f"TOTAL optimisé (avec pénalités métier): {design.total_cost:,.2f}")


if __name__ == "__main__":
    main()
