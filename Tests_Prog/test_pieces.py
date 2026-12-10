"""
test_pieces.py - Test des pièces et de la génération de leurs orientations 2D et 3D.

Vérifie les transformations (normalisation, rotation, miroir) sur la pièce I,
le nombre d'orientations 2D et 3D de chaque pièce, et qu'il y a bien 12 pièces pour 55 billes.
"""

import sys
from pathlib import Path

# Ajout de la racine du projet au sys.path pour pouvoir importer les modules du projet
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Game_Element.orientation3D import generate_catalog_3d
from Game_Element.pieces import PIECES, generate_orientation_catalog, mirror, normalize, rotate

piece = PIECES["I"]["coords"]

print("Original :", piece)
print("Normalisée :", normalize(piece))
print("Rotation 90 :", rotate(piece))
print("Rotation 180 :", rotate(rotate(piece)))
print("Miroir :", mirror(piece))

catalog_2d = generate_orientation_catalog()
catalog_3d = generate_catalog_3d()

for piece_id in PIECES:
    print(
        f"Pièce {piece_id} : {len(catalog_2d[piece_id])} orientations 2D | "
        f"{len(catalog_3d[piece_id])} orientations 3D"
    )

# 12 pièces et 55 billes au total (= nombre de cases de chaque plateau)
assert len(PIECES) == 12
assert sum(len(piece_data["coords"]) for piece_data in PIECES.values()) == 55

print("Les 12 pièces et 55 billes sont vérifiées !")
