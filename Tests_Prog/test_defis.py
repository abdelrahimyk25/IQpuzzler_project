"""
test_defis.py - Test du chargement d'un défi depuis defis.json.

Affiche les pièces libres, la première case vide, le plateau avec les pièces fixes
et la solution attendue du livret pour un défi 2D (#1) et un défi 3D (#129).
"""

import sys
from pathlib import Path

# Ajout de la racine du projet au sys.path pour pouvoir importer les modules du projet
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from CSP.defis import Challenge

# Test d'extraction des données pour le défi #1 (Rectangle)
challenge = Challenge(1)
print("=" * 45)
print(f"Extraction de {challenge}")
print("Pièces libres restantes à placer :", challenge.free_pieces)
print("Première case vide :", challenge.board.first_empty_cell())
print("\nPlateau avec pièces fixes posées :")
challenge.board.display()
print("Solution attendue :")
for row in challenge.solution:
    print(" ", row)
print("=" * 45)

# Test d'extraction des données pour le défi #129 (Pyramide 3D)
pyramid_challenge = Challenge(129)
print(f"Extraction de {pyramid_challenge}")
print("Pièces libres restantes à placer :", pyramid_challenge.free_pieces)
print("Première case vide :", pyramid_challenge.board.first_empty_cell())
print("\nPyramide avec pièces fixes posées :")
pyramid_challenge.board.display()
print("=" * 45)
