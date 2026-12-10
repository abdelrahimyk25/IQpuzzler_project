"""
orientation3D.py - Génération des orientations 3D des pièces (mode pyramide).

Dans la pyramide IQ-Puzzler Pro, chaque bille de l'étage z + 1 repose dans le creux formé
par 4 billes de l'étage z : (x, y, z), (x + 1, y, z), (x, y + 1, z) et (x + 1, y + 1, z).
L'axe z n'est donc pas perpendiculaire à x et y comme dans un cube classique :
une pièce plane (2D) peut être posée soit à plat sur un étage, soit inclinée à 45°
le long de l'une des deux diagonales de la pyramide.
"""

from __future__ import annotations

from .pieces import PIECES, generate_orientations

# Les 3 plans de pose valides dans la pyramide, définis chacun par deux vecteurs (axis_u, axis_v)
# reliant deux billes voisines à angle droit (90°) dans la grille (x, y, z) :
PYRAMID_PLANES = (
    # 1. Plan horizontal : pièce posée à plat sur un même étage z
    ((1, 0, 0), (0, 1, 0)),
    # 2. Premier plan incliné à 45° : pièce qui monte en diagonale selon (x = y)
    ((0, 0, 1), (-1, -1, 1)),
    # 3. Second plan incliné à 45° : pièce qui monte selon l'autre diagonale (x = -y)
    ((-1, 0, 1), (0, -1, 1)),
)


def normalize_3d(shape) -> tuple[tuple[int, int, int], ...]:
    """Ramène une forme 3D à l'origine (plus petits x, y, z à 0) et trie ses billes."""
    if not shape:
        raise ValueError("une pièce ne peut pas être vide")

    min_x = min(x for x, y, z in shape)
    min_y = min(y for x, y, z in shape)
    min_z = min(z for x, y, z in shape)

    return tuple(sorted((x - min_x, y - min_y, z - min_z) for x, y, z in shape))


def generate_orientations_3d(
    coords_2d,
    allow_mirror: bool = True,
) -> list[tuple[tuple[int, int, int], ...]]:
    """
    Génère toutes les orientations 3D distinctes d'une pièce pour la pyramide.
    On part des orientations 2D de la pièce (rotations + miroir) puis on projette
    chacune d'elles dans les 3 plans valides de la pyramide.
    """
    orientations_2d = generate_orientations(coords_2d, allow_mirror=allow_mirror)
    results = set()

    for shape_2d in orientations_2d:
        for axis_u, axis_v in PYRAMID_PLANES:
            shape_3d = [
                (
                    px * axis_u[0] + py * axis_v[0],
                    px * axis_u[1] + py * axis_v[1],
                    px * axis_u[2] + py * axis_v[2],
                )
                for px, py in shape_2d
            ]
            results.add(normalize_3d(shape_3d))

    return sorted(results)


def generate_catalog_3d(
    allow_mirror: bool = True,
) -> dict[str, list[tuple[tuple[int, int, int], ...]]]:
    """Génère le catalogue des orientations 3D pour les 12 pièces."""
    return {
        piece_id: generate_orientations_3d(piece["coords"], allow_mirror=allow_mirror)
        for piece_id, piece in PIECES.items()
    }


CATALOG_3D = generate_catalog_3d()
