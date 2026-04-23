# Application de dimensionnement de transformateur

Cette base fournit une **première version** d'une application métier qui calcule :

- Bobinage BT
- Bobinage MT
- Circuit magnétique
- Cuve
- Couvercle
- Panneaux à ondes
- Remplissage d'huile
- Essais, livraison et coût total
- BOM (Bill of Materials)
- Optimisation par algorithme métier (heuristique IA légère)

## Lancer l'application

```bash
python app.py
```

Puis saisir :
- la puissance (kVA)
- la tension MT (kV)
- la tension BT (kV)

L'application retourne une variante optimisée, sa BOM et le coût détaillé.

## Tests

```bash
python -m pytest -q
```

## Notes

Les équations sont des approximations de pré-dimensionnement pour démarrer rapidement un MVP.
Elles peuvent ensuite être enrichies avec vos règles exactes de bureau d'études, vos fournisseurs, vos contraintes d'atelier et vos historiques de fabrication.
