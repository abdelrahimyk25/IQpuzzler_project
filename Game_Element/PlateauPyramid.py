"""
PlateauPyramid.py - Plateau 3D en forme de pyramide (mode pyramide).

La pyramide est composée de niveaux carrés empilés : le niveau z a une taille (base - z) x (base - z).
Avec base = 5 : 5x5 + 4x4 + 3x3 + 2x2 + 1x1 = 55 cases.
La grille est indexée grid[z][y][x] (niveau, ligne, colonne).

Cette classe reprend la même interface que Board (2D) avec une coordonnée z en plus.
"""

from __future__ import annotations

from collections import deque

# Dans la pyramide, une bille (x, y, z) touche jusqu'à 12 billes voisines :
# - 4 sur le même étage (dz = 0)
# - 4 sur l'étage du dessus qui reposent sur elle (dz = +1)
# - 4 sur l'étage du dessous sur lesquelles elle repose (dz = -1)
NEIGHBOR_OFFSETS_3D = (
    (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
    (0, 0, 1), (-1, 0, 1), (0, -1, 1), (-1, -1, 1),
    (0, 0, -1), (1, 0, -1), (0, 1, -1), (1, 1, -1),
)


class PyramidBoard:
    """Plateau pyramide : gère la pose / le retrait des pièces en 3D."""

    BASE = 5

    def __init__(self, base: int = BASE):
        if not isinstance(base, int) or base <= 0:
            raise ValueError("la base doit être un entier positif")
        self.base = base
        # Un niveau carré par valeur de z, de plus en plus petit en montant
        self.grid = [[[None for _ in range(base - z)] for _ in range(base - z)] for z in range(base)]
        self.placed_pieces = {}
        self.locked_pieces = set()

    def in_board(self, x: int, y: int, z: int) -> bool:
        """Vérifie si la case (x, y, z) existe : au niveau z, x et y vont de 0 à base - z - 1."""
        return 0 <= z < self.base and 0 <= x < self.base - z and 0 <= y < self.base - z

    def can_place(self, shape, x0: int, y0: int, z0: int) -> bool:
        """Vérifie que toutes les billes de la forme tombent sur des cases vides de la pyramide."""
        if not shape:
            return False
        for dx, dy, dz in shape:
            if not self._is_empty(x0 + dx, y0 + dy, z0 + dz):
                return False
        return True

    def place_piece(
        self,
        piece_id: str,
        shape,
        x0: int,
        y0: int,
        z0: int,
        locked: bool = False,
    ) -> bool:
        """Pose une pièce sur le plateau. Retourne False si la pose est impossible."""
        if piece_id in self.placed_pieces or not self.can_place(shape, x0, y0, z0):
            return False

        coords = [(x0 + dx, y0 + dy, z0 + dz) for dx, dy, dz in shape]
        for x, y, z in coords:
            self.grid[z][y][x] = piece_id
        self.placed_pieces[piece_id] = coords

        if locked:
            self.locked_pieces.add(piece_id)
        return True

    def remove_piece(self, piece_id: str) -> bool:
        """Retire une pièce du plateau. Retourne False si elle est absente ou verrouillée."""
        if piece_id not in self.placed_pieces or piece_id in self.locked_pieces:
            return False
        for x, y, z in self.placed_pieces.pop(piece_id):
            self.grid[z][y][x] = None
        return True

    def first_empty_cell(self) -> tuple[int, int, int] | None:
        """Retourne la première case vide (du niveau le plus bas vers le sommet)."""
        for z in range(self.base):
            for y in range(self.base - z):
                for x in range(self.base - z):
                    if self._is_empty(x, y, z):
                        return (x, y, z)
        return None

    def most_constrained_cell(self) -> tuple[int, int, int] | None:
        """Retourne la case vide avec le moins de voisins vides (même heuristique MRV que le 2D)."""
        best_cell = None
        min_neighbors = float("inf")

        for z in range(self.base):
            for y in range(self.base - z):
                for x in range(self.base - z):
                    if not self._is_empty(x, y, z):
                        continue

                    empty_neighbors = 0
                    for nx, ny, nz in self._neighbors(x, y, z):
                        if self.grid[nz][ny][nx] is None:
                            empty_neighbors += 1

                    # Case isolée : impossible à remplir, on la renvoie tout de suite
                    if empty_neighbors == 0:
                        return (x, y, z)
                    if empty_neighbors < min_neighbors:
                        min_neighbors = empty_neighbors
                        best_cell = (x, y, z)

        return best_cell

    def get_empty_islands(self) -> list[set[tuple[int, int, int]]]:
        """Parcours en largeur (BFS) : renvoie la liste des zones de cases vides connexes en 3D."""
        islands = []
        visited = set()

        for z in range(self.base):
            for y in range(self.base - z):
                for x in range(self.base - z):
                    start = (x, y, z)
                    if not self._is_empty(x, y, z) or start in visited:
                        continue

                    # Nouvelle zone trouvée : on l'explore entièrement à partir de "start"
                    queue = deque([start])
                    island = set()
                    visited.add(start)
                    while queue:
                        cx, cy, cz = queue.popleft()
                        island.add((cx, cy, cz))
                        for nx, ny, nz in self._neighbors(cx, cy, cz):
                            if (nx, ny, nz) not in visited and self.grid[nz][ny][nx] is None:
                                visited.add((nx, ny, nz))
                                queue.append((nx, ny, nz))
                    islands.append(island)

        return islands

    def _neighbors(self, x: int, y: int, z: int):
        """Générateur des billes voisines (jusqu'à 12 contacts physiques) qui existent dans la pyramide."""
        for dx, dy, dz in NEIGHBOR_OFFSETS_3D:
            nx, ny, nz = x + dx, y + dy, z + dz
            if self.in_board(nx, ny, nz):
                yield nx, ny, nz

    def is_complete(self) -> bool:
        """Fin de jeu : le plateau est complet quand il n'y a plus aucune case vide."""
        return self.first_empty_cell() is None

    def _is_empty(self, x: int, y: int, z: int) -> bool:
        """Vérifie que la case existe et qu'elle est vide."""
        return self.in_board(x, y, z) and self.grid[z][y][x] is None

    def copy(self) -> PyramidBoard:
        """Retourne une copie indépendante du plateau (grille et pièces posées)."""
        copied = type(self)(self.base)
        copied.grid = [[row[:] for row in level] for level in self.grid]
        copied.placed_pieces = {piece_id: coords[:] for piece_id, coords in self.placed_pieces.items()}
        copied.locked_pieces = set(self.locked_pieces)
        return copied

    def display(self) -> None:
        """Affiche la pyramide niveau par niveau ("." pour une case vide)."""
        for z, level in enumerate(self.grid):
            print(f"Niveau {z} ({self.base - z}x{self.base - z})")
            for row in level:
                print(" ".join(str(cell) if cell is not None else "." for cell in row))
            print()
