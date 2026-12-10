"""
plateau.py - Classe abstraite commune aux plateaux 2D (rectangle et losange).

La grille est indexée grid[y][x] (ligne puis colonne) :
- None : case vide
- "A".."L" : case occupée par une bille de la pièce correspondante
Les sous-classes fixent les dimensions et peuvent interdire certaines cases.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque


class Board(ABC):
    """Plateau de jeu 2D : gère la pose / le retrait des pièces et fournit les outils du solveur."""

    @abstractmethod
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

        self.grid = [[None] * self.width for _ in range(self.height)]
        # Pièces posées : {piece_id: liste des coordonnées absolues de ses billes}
        self.placed_pieces = {}
        # Pièces imposées par le défi, qu'on ne doit pas pouvoir retirer
        self.locked_pieces = set()

    def in_board(self, x: int, y: int) -> bool:
        """Vérifie si la case (x, y) fait partie du plateau."""
        return 0 <= x < self.width and 0 <= y < self.height

    def can_place(self, shape, x0: int, y0: int) -> bool:
        """
        Vérifie si une pièce peut être placée.
        - shape : une orientation normalisée (issue de CATALOG)
        - x0, y0 : position du coin haut-gauche de la forme sur le plateau
        """
        for dx, dy in shape:
            # Coordonnée réelle de la bille sur le plateau
            x, y = x0 + dx, y0 + dy
            # Échec si on sort du plateau ou si la case est déjà occupée
            if not self.in_board(x, y) or not self._is_empty(x, y):
                return False
        return True

    def place_piece(self, piece_id: str, shape, x0: int, y0: int, locked: bool = False) -> bool:
        """Pose une pièce sur le plateau. Retourne False si la pose est impossible."""
        # Vérification que la pièce n'est placée qu'une seule fois
        if piece_id in self.placed_pieces:
            return False
        # Vérification avant d'écrire dans la grille
        if not self.can_place(shape, x0, y0):
            return False

        # Calcul des coordonnées absolues de chaque bille
        coords = [(x0 + dx, y0 + dy) for dx, dy in shape]
        for x, y in coords:
            self.grid[y][x] = piece_id

        # On les mémorise pour pouvoir retirer la pièce plus tard
        self.placed_pieces[piece_id] = coords
        # Pièce de défi initial : interdit de la retirer ensuite
        if locked:
            self.locked_pieces.add(piece_id)
        return True

    def remove_piece(self, piece_id: str) -> bool:
        """Retire une pièce du plateau. Retourne False si elle est absente ou verrouillée."""
        # Impossible de retirer une pièce qui n'est pas sur le plateau
        if piece_id not in self.placed_pieces:
            return False
        # On évite de retirer une pièce du défi initial
        if piece_id in self.locked_pieces:
            return False
        # pop() retire l'entrée du dictionnaire et renvoie ses coordonnées
        for x, y in self.placed_pieces.pop(piece_id):
            self.grid[y][x] = None  # on vide les cases
        return True

    def first_empty_cell(self) -> tuple[int, int] | None:
        """Retourne la première case vide (parcours colonne par colonne, de haut en bas)."""
        for x in range(self.width):
            for y in range(self.height):
                if self._is_empty(x, y):
                    return (x, y)
        return None

    def most_constrained_cell(self) -> tuple[int, int] | None:
        """
        Retourne la case vide avec le moins de voisins vides adjacents (MRV géométrique).
        Ultra-rapide à calculer et cible naturellement les goulots d'étranglement.
        """
        best_cell = None
        min_neighbors = float("inf")

        for x in range(self.width):
            for y in range(self.height):
                if self._is_empty(x, y):
                    empty_neighbors = 0

                    # Vérification des 4 directions : gauche, droite, haut, bas
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nx, ny = x + dx, y + dy
                        # Le voisin doit être dans les limites du plateau et vide
                        if self.in_board(nx, ny) and self._is_empty(nx, ny):
                            empty_neighbors += 1

                    # Coupure instantanée : si une case a 0 voisin libre, c'est un trou isolé d'une case.
                    # On la retourne immédiatement pour que le solveur fasse un backtrack tout de suite.
                    if empty_neighbors == 0:
                        return (x, y)

                    if empty_neighbors < min_neighbors:
                        min_neighbors = empty_neighbors
                        best_cell = (x, y)

        return best_cell

    def get_empty_islands(self) -> list[set[tuple[int, int]]]:
        """Parcours en largeur (BFS) : renvoie la liste des zones de cases vides connexes (4 voisins)."""
        islands = []
        visited = set()
        for y in range(self.height):
            for x in range(self.width):
                if self._is_empty(x, y) and (x, y) not in visited:
                    # Nouvelle zone trouvée : on l'explore entièrement à partir de (x, y)
                    island = set()
                    queue = deque([(x, y)])
                    visited.add((x, y))
                    while queue:
                        cx, cy = queue.popleft()
                        island.add((cx, cy))
                        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                            if self.in_board(nx, ny) and self._is_empty(nx, ny) and (nx, ny) not in visited:
                                visited.add((nx, ny))
                                queue.append((nx, ny))
                    islands.append(island)
        return islands

    def is_complete(self) -> bool:
        """Fin de jeu : le plateau est complet quand il n'y a plus aucune case vide."""
        return self.first_empty_cell() is None

    def _is_empty(self, x: int, y: int) -> bool:
        """Vérifie si la case (x, y) est vide."""
        return self.grid[y][x] is None

    def copy(self) -> Board:
        """Retourne une copie indépendante du plateau (grille et pièces posées)."""
        copied = type(self)()
        copied.height = self.height
        copied.width = self.width
        copied.grid = [row[:] for row in self.grid]
        copied.placed_pieces = {piece_id: coords[:] for piece_id, coords in self.placed_pieces.items()}
        copied.locked_pieces = set(self.locked_pieces)
        return copied

    def display(self) -> None:
        """Affiche le plateau dans la console ("." pour une case vide)."""
        for row in self.grid:
            print(" ".join(cell if cell else "." for cell in row))
        print()
