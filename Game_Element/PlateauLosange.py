"""
PlateauLosange.py - Plateau en forme de losange (55 cases).

Le losange du livret est un plateau tourné à 45°. Une fois "redressé", il tient dans une
grille orthogonale 9x9 dont certaines cases (marquées "#") ne font pas partie du plateau.
"""

from __future__ import annotations

from .plateau import Board

FORBIDDEN = "#"
FORBIDDEN_CELLS = [
    # y = 0 : "####....#"
    (0, 0), (1, 0), (2, 0), (3, 0), (8, 0),
    # y = 1 : "####....."
    (0, 1), (1, 1), (2, 1), (3, 1),
    # y = 2 : "##......."
    (0, 2), (1, 2),
    # y = 3 : "##......."
    (0, 3), (1, 3),
    # y = 4 : "........." (rien)
    # y = 5 : ".......##"
    (7, 5), (8, 5),
    # y = 6 : ".......##"
    (7, 6), (8, 6),
    # y = 7 : ".....####"
    (5, 7), (6, 7), (7, 7), (8, 7),
    # y = 8 : "#....####"
    (0, 8), (5, 8), (6, 8), (7, 8), (8, 8),
]


class DiamondBoard(Board):
    """Plateau losange : grille 9x9 dont les cases hors du losange sont interdites."""

    HEIGHT = 9
    WIDTH = 9

    def __init__(self):
        super().__init__(width=self.WIDTH, height=self.HEIGHT)
        # On marque les cases inutilisables pour former le losange
        self.forbidden_cells = set(FORBIDDEN_CELLS)

        for x, y in self.forbidden_cells:
            self.grid[y][x] = FORBIDDEN

    def in_board(self, x: int, y: int) -> bool:
        """Une case fait partie du losange si elle est dans la grille 9x9 ET non interdite."""
        return super().in_board(x, y) and (x, y) not in self.forbidden_cells

    def copy(self) -> DiamondBoard:
        """Copie du plateau, en conservant aussi les cases interdites."""
        copied = super().copy()
        copied.forbidden_cells = set(self.forbidden_cells)
        return copied
