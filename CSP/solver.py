"""
solver.py - Moteur de résolution CSP des défis 2D et 3D (IQ Puzzler Pro XXL).

Modélisation du problème de satisfaction de contraintes :
- Variables X : les pièces libres restant à placer
- Domaines D : pour chaque pièce, les couples (orientation, position) valides sur le plateau initial
- Contraintes C : chaque pièce reste dans le plateau et ne chevauche aucune autre pièce

Résolution par Backtracking, guidé par l'heuristique de la case la plus contrainte (MRV)
et accéléré par la consistance de nœud initiale (domaines D) ainsi que le filtrage des "îlots morts".
"""

from __future__ import annotations

import time
from typing import Any

from CSP.defis import Challenge
from Game_Element.orientation3D import CATALOG_3D
from Game_Element.pieces import CATALOG, PIECES
from Game_Element.plateau import Board
from Game_Element.PlateauPyramid import PyramidBoard


def piece_sort_key(letter: str) -> tuple[list[tuple[int, int]], int]:
    """
    Clé de tri heuristique des variables X (utilisée avec reverse=True dans CSPSolver).
    Compare les coordonnées de référence de la pièce puis son nombre d'orientations 2D.
    """
    piece_coords = PIECES[letter]["coords"]
    num_orientations = len(CATALOG[letter])
    return (piece_coords, num_orientations)


class CSPSolver:
    """
    Moteur de résolution CSP ad hoc (Test & Generate / Backtracking)
    pour les modes 2D (rectangle, losange) et 3D (pyramide) du jeu IQ-Puzzler Pro XXL.
    """

    def __init__(self, challenge: Challenge, enable_dead_islands: bool = True):
        self.challenge = challenge
        self.board: Board | PyramidBoard = challenge.board
        self.is_3d = isinstance(self.board, PyramidBoard)
        self.catalog = CATALOG_3D if self.is_3d else CATALOG
        self.enable_dead_islands = enable_dead_islands

        # Tri heuristique des variables X (ordre décroissant selon piece_sort_key)
        self.variables_x = sorted(challenge.free_pieces, key=piece_sort_key, reverse=True)

        # Génération des domaines finis D en extension (consistance de nœud sur le plateau initial)
        self.domains_d = self._generate_initial_domains()

        # Indexation des placements du domaine D par case couverte pour accélérer le Backtracking
        self._placements_by_cell = self._index_domains_by_cell()

        # Métriques d'évaluation de l'IA
        self.explored_nodes: int = 0
        self.backtracks: int = 0
        self.execution_time_ms: float = 0.0

        # Historique des coups (placements et retraits) pour l'animation dans l'interface
        self.steps: list[tuple[str, str, list[tuple]]] = []
        self._record_steps: bool = False

    def _generate_initial_domains(self) -> dict[str, list[tuple]]:
        """
        Construit le domaine D_i de chaque pièce libre X_i sur le plateau de départ.
        Vérifie les 2 contraintes initiales : non-débordement du plateau et compatibilité
        avec les pièces verrouillées du défi (consistance de nœud).
        """
        domains: dict[str, list[tuple]] = {}

        if self.is_3d:
            assert isinstance(self.board, PyramidBoard)
            base = self.board.base
            for piece_id in self.variables_x:
                valid_placements = []
                for orientation in CATALOG_3D[piece_id]:
                    for z in range(base):
                        limit = base - z
                        for y in range(limit):
                            for x in range(limit):
                                if self.board.can_place(orientation, x, y, z):
                                    valid_placements.append((orientation, x, y, z))
                domains[piece_id] = valid_placements
        else:
            assert isinstance(self.board, Board)
            height = self.board.height
            width = self.board.width
            for piece_id in self.variables_x:
                valid_placements = []
                for orientation in CATALOG[piece_id]:
                    for x in range(width):
                        for y in range(height):
                            if self.board.can_place(orientation, x, y):
                                valid_placements.append((orientation, x, y))
                domains[piece_id] = valid_placements

        return domains

    def _index_domains_by_cell(self) -> dict[str, dict[tuple, list[tuple]]]:
        """
        Associe à chaque couple (piece_id, case) la liste des placements du domaine D_i
        qui couvrent cette case. Permet au Backtracking d'exploiter directement les domaines D.
        """
        indexed: dict[str, dict[tuple, list[tuple]]] = {}

        for piece_id, placements in self.domains_d.items():
            by_cell: dict[tuple, list[tuple]] = {}
            if self.is_3d:
                for placement in placements:
                    orientation, x0, y0, z0 = placement
                    for dx, dy, dz in orientation:
                        cell = (x0 + dx, y0 + dy, z0 + dz)
                        by_cell.setdefault(cell, []).append(placement)
            else:
                for placement in placements:
                    orientation, x0, y0 = placement
                    for dx, dy in orientation:
                        cell = (x0 + dx, y0 + dy)
                        by_cell.setdefault(cell, []).append(placement)
            indexed[piece_id] = by_cell

        return indexed

    def _detect_dead_island(self, remaining_pieces: list[str]) -> bool:
        """
        Heuristique ad hoc d'élagage : parcourt les composantes connexes de cases vides (BFS).
        Retourne True s'il existe un îlot vide impossible à combler :
        - Taille strictement inférieure à la plus petite pièce restante.
        - Taille ne pouvant accueillir qu'une seule pièce (< 2 * min_size), alors qu'aucune
          pièce restante n'a exactement cette taille.
        """
        if not remaining_pieces:
            return False

        empty_islands = self.board.get_empty_islands()
        if not empty_islands:
            return False

        available_sizes = [len(PIECES[piece_id]["coords"]) for piece_id in remaining_pieces]
        min_size = min(available_sizes)

        for island in empty_islands:
            island_size = len(island)
            # Coupure immédiate si l'îlot est plus petit que la plus petite pièce disponible
            if island_size < min_size:
                return True
            # Si l'îlot est trop petit pour contenir 2 pièces, une seule pièce doit le remplir exactement
            if island_size < 2 * min_size and island_size not in available_sizes:
                return True

        return False

    def solve(self, record_steps: bool = False) -> tuple[bool, dict[str, Any]]:
        """
        Lance la résolution CSP par Backtracking et retourne (succès, métriques).
        Si record_steps vaut True, enregistre chaque placement et retrait dans self.steps
        afin de pouvoir rejouer la recherche pas à pas dans l'interface graphique.
        """
        self.explored_nodes = 0
        self.backtracks = 0
        self.steps = []
        self._record_steps = record_steps
        start_time = time.perf_counter()

        success = self._backtrack(self.variables_x[:])

        self.execution_time_ms = round((time.perf_counter() - start_time) * 1000, 3)
        self._record_steps = False
        return success, self.get_metrics(success)

    def _backtrack(self, remaining_pieces: list[str]) -> bool:
        """
        Boucle récursive de l'algorithme Test & Generate (Backtracking).
        À chaque nœud, on choisit la case vide la plus contrainte (MRV) et on essaie de la couvrir
        avec les placements valides (issus du domaine initial D) de chaque pièce restante.
        """
        target_cell = self.board.most_constrained_cell()
        self.explored_nodes += 1

        # Condition d'arrêt : toutes les cases sont remplies (instanciation complète consistante)
        if target_cell is None:
            return True

        # Il reste des cases vides mais plus aucune pièce : échec de cette branche
        if not remaining_pieces:
            return False

        # On essaie d'instancier une pièce parmi les variables restantes
        for index, piece_id in enumerate(remaining_pieces):
            next_remaining = remaining_pieces[:index] + remaining_pieces[index + 1:]
            candidate_placements = self._placements_by_cell[piece_id].get(target_cell, ())

            if self.is_3d:
                assert isinstance(self.board, PyramidBoard)
                for orientation, x0, y0, z0 in candidate_placements:
                    if self.board.can_place(orientation, x0, y0, z0):
                        self.board.place_piece(piece_id, orientation, x0, y0, z0, locked=False)
                        if self._record_steps:
                            self.steps.append(("place", piece_id, self.board.placed_pieces[piece_id]))

                        if not self.enable_dead_islands or not self._detect_dead_island(next_remaining):
                            if self._backtrack(next_remaining):
                                return True

                        if self._record_steps:
                            self.steps.append(("remove", piece_id, self.board.placed_pieces[piece_id]))
                        self.board.remove_piece(piece_id)
                        self.backtracks += 1
            else:
                assert isinstance(self.board, Board)
                for orientation, x0, y0 in candidate_placements:
                    if self.board.can_place(orientation, x0, y0):
                        self.board.place_piece(piece_id, orientation, x0, y0, locked=False)
                        if self._record_steps:
                            self.steps.append(("place", piece_id, self.board.placed_pieces[piece_id]))

                        if not self.enable_dead_islands or not self._detect_dead_island(next_remaining):
                            if self._backtrack(next_remaining):
                                return True

                        if self._record_steps:
                            self.steps.append(("remove", piece_id, self.board.placed_pieces[piece_id]))
                        self.board.remove_piece(piece_id)
                        self.backtracks += 1

        return False

    def get_metrics(self, success: bool) -> dict[str, Any]:
        """Retourne un dictionnaire récapitulatif des performances de la résolution."""
        return {
            "challenge_id": self.challenge.challenge_id,
            "difficulty": self.challenge.difficulty,
            "success": success,
            "initial_variables": len(self.variables_x),
            "explored_nodes": self.explored_nodes,
            "backtracks": self.backtracks,
            "time_ms": self.execution_time_ms,
        }
