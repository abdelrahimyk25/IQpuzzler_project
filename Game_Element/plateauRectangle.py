"""
plateauRectangle.py - Plateau rectangulaire classique de 5 lignes x 11 colonnes (55 cases).
"""

from __future__ import annotations

from .plateau import Board

# Dimensions du plateau (5x11)
HEIGHT = 5   # y : 0...4
WIDTH = 11   # x : 0...10


class RectangleBoard(Board):
    """Plateau rectangle : toutes les cases de la grille 11x5 sont utilisables."""

    HEIGHT = HEIGHT
    WIDTH = WIDTH

    def __init__(self):
        super().__init__(width=self.WIDTH, height=self.HEIGHT)
