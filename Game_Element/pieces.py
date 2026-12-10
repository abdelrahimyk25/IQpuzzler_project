"""
pieces.py - Définition des 12 pièces du jeu et génération de leurs orientations 2D.

Chaque pièce est représentée par un nom, une couleur et les coordonnées (x, y) de ses billes :
- x : numéro de colonne
- y : numéro de ligne

Le catalogue CATALOG contient, pour chaque pièce, toutes ses orientations distinctes
(4 rotations x 2 faces), ce qui correspond au domaine "forme" de chaque variable du CSP.
"""

from __future__ import annotations

PIECES = {
    # A - Jaune (5 billes)
    # . . ● .
    # ● ● ● ●
    "A": {"name": "Yellow", "color": "#F1C40F", "coords": [(2, 0), (0, 1), (1, 1), (2, 1), (3, 1)]},

    # B - Orange (5 billes)
    # . . ●
    # ● ● ●
    # . ● .
    "B": {"name": "Orange", "color": "#E67E22", "coords": [(2, 0), (0, 1), (1, 1), (2, 1), (1, 2)]},

    # C - Rouge vif (5 billes)
    # ● ● ● ●
    # . . . ●
    "C": {"name": "Red", "color": "#E74C3C", "coords": [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1)]},

    # D - Rouge bordeaux (4 billes)
    # . ●
    # ● ●
    # ● .
    "D": {"name": "Burgundy", "color": "#922B21", "coords": [(1, 0), (0, 1), (1, 1), (0, 2)]},

    # E - Rose (5 billes)
    # ● .
    # ● .
    # ● ●
    # . ●
    "E": {"name": "Pink", "color": "#E84393", "coords": [(0, 0), (0, 1), (0, 2), (1, 2), (1, 3)]},

    # F - Violet foncé (5 billes)
    # . . ●
    # . ● ●
    # ● ● .
    "F": {"name": "Purple", "color": "#8E44AD", "coords": [(2, 0), (1, 1), (2, 1), (0, 2), (1, 2)]},

    # G - Bleu foncé (4 billes)
    # ● ● ●
    # ● . .
    "G": {"name": "DarkBlue", "color": "#1B1464", "coords": [(0, 0), (1, 0), (2, 0), (0, 1)]},

    # H - Bleu cyan (5 billes en grand L)
    # . . ●
    # . . ●
    # ● ● ●
    "H": {"name": "Cyan", "color": "#00CEC9", "coords": [(2, 0), (2, 1), (0, 2), (1, 2), (2, 2)]},

    # I - Bleu ciel (3 billes en petit coin)
    # ● ●
    # . ●
    "I": {"name": "SkyBlue", "color": "#74B9FF", "coords": [(0, 0), (1, 0), (1, 1)]},

    # J - Turquoise pâle (5 billes : carré de 4 + 1 au-dessus)
    # ● .
    # ● ●
    # ● ●
    "J": {"name": "Turquoise", "color": "#55E6C1", "coords": [(0, 0), (0, 1), (1, 1), (0, 2), (1, 2)]},

    # K - Vert émeraude (4 billes en T)
    # ● ● ●
    # . ● .
    "K": {"name": "Emerald", "color": "#27AE60", "coords": [(0, 0), (1, 0), (2, 0), (1, 1)]},

    # L - Vert pomme (5 billes en U vertical)
    # ● ●
    # . ●
    # ● ●
    "L": {"name": "AppleGreen", "color": "#A8E6CF", "coords": [(0, 0), (1, 0), (1, 1), (0, 2), (1, 2)]},
}

# Dictionnaire des couleurs des pièces : {piece_id: couleur}
PIECE_COLORS = {
    piece_id: piece["color"]
    for piece_id, piece in PIECES.items()
}


def normalize(piece) -> tuple[tuple[int, int], ...]:
    """
    Ramène une forme dans le coin haut-gauche pour éviter les coordonnées négatives
    après une rotation ou une réflexion.
    On soustrait à chaque bille le plus petit x et le plus petit y de la forme.
    """
    min_x = min(x for x, y in piece)
    min_y = min(y for x, y in piece)

    result = []
    for x, y in piece:
        new_x = x - min_x
        new_y = y - min_y
        result.append((new_x, new_y))

    # tuple + sorted : même ordre des billes pour deux formes identiques (permet d'éliminer les doublons)
    return tuple(sorted(result))


def rotate(piece) -> tuple[tuple[int, int], ...]:
    """Rotation de 90° : (x, y) -> (-y, x), puis normalisation."""
    result = []
    for x, y in piece:
        new_y = x
        new_x = -y
        result.append((new_x, new_y))

    return normalize(result)


def mirror(piece) -> tuple[tuple[int, int], ...]:
    """Réflexion (retournement de la pièce) : (x, y) -> (-x, y), puis normalisation."""
    result = []
    for x, y in piece:
        new_x = -x
        result.append((new_x, y))

    return normalize(result)


def generate_orientations(piece, allow_mirror: bool = True) -> list[tuple[tuple[int, int], ...]]:
    """
    Génère toutes les orientations distinctes d'une pièce :
    rotations de 0°, 90°, 180° et 270° de la pièce originale (et de son reflet si autorisé).
    """
    orientations = set()  # le set élimine les orientations en double (pièces symétriques)

    mirror_states = (False, True) if allow_mirror else (False,)
    for is_reflected in mirror_states:
        if is_reflected:
            shape = mirror(piece)
        else:
            shape = normalize(piece)

        for _ in range(4):
            orientations.add(shape)
            shape = rotate(shape)

    return sorted(orientations)


def generate_orientation_catalog() -> dict[str, list[tuple[tuple[int, int], ...]]]:
    """Génère le catalogue de toutes les orientations 2D possibles pour les 12 pièces."""
    catalog = {}

    for piece_id, piece in PIECES.items():
        catalog[piece_id] = generate_orientations(piece["coords"])

    return catalog


CATALOG = generate_orientation_catalog()
