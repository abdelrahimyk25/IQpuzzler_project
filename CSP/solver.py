"""
solver.py - Moteur de résolution CSP des défis 2D et 3D (IQ Puzzler Pro XXL).

Modélisation formelle P = (X, D, C) conforme au cours IA41 (CM7) :
- Variables X : les pièces libres restant à placer
- Domaines D : pour chaque pièce, les placements (orientation, position) valides en extension
- Contraintes C :
  * unaires : chaque pièce reste dans les limites du plateau et ne touche aucune pièce fixe
  * binaires : deux pièces ne peuvent pas occuper la même case (aucun chevauchement)

Résolution par Backtracking (Test & Generate) enrichi de :
- consistance de nœud initiale (filtrage des domaines D_i sur le plateau de départ) ;
- filtrage dynamique / Forward Checking (suppression des placements incompatibles après chaque pose) ;
- heuristique MRV exacte (Minimum Remaining Values : plus petit domaine / case la moins couverte) ;
- détection d'îlots morts (coupure d'instanciations non globalement consistantes).
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

from CSP.defis import Challenge
from Game_Element.orientation3D import CATALOG_3D
from Game_Element.pieces import CATALOG, PIECES
from Game_Element.plateau import Board
from Game_Element.PlateauPyramid import PyramidBoard


def piece_sort_key(letter: str) -> tuple[int, int]:
    """
    Clé de tri heuristique des variables X.
    Compare le nombre de billes de la pièce puis son nombre d'orientations 2D.
    """
    num_balls = len(PIECES[letter]["coords"])
    num_orientations = len(CATALOG[letter])
    return (num_balls, num_orientations)


class CSPSolver:
    """
    Moteur de résolution CSP ad hoc (Backtracking + filtrage dynamique + MRV exact)
    pour les modes 2D (rectangle, losange) et 3D (pyramide) du jeu IQ-Puzzler Pro XXL.
    """

    def __init__(self, challenge: Challenge, enable_dead_islands: bool = True):
        self.challenge = challenge
        self.board: Board | PyramidBoard = challenge.board
        self.is_3d = isinstance(self.board, PyramidBoard)
        self.catalog = CATALOG_3D if self.is_3d else CATALOG
        self.enable_dead_islands = enable_dead_islands

        # Tri initial des variables X (plus grandes pièces / plus d'orientations d'abord)
        self.variables_x = sorted(challenge.free_pieces, key=piece_sort_key, reverse=True)

        # Consistance de nœud (Déf. 5/5 du CM7) : génération des domaines finis D en extension
        self.domains_d = self._generate_initial_domains()

        # Ordre vertical du CM7 : variable de plus petit domaine initial d'abord
        self.variables_x.sort(
            key=lambda piece_id: (len(self.domains_d[piece_id]), -len(PIECES[piece_id]["coords"]))
        )

        # Précalcul des couples (placement, ensemble des cases couvertes) pour le filtrage et le MRV
        self._initial_domain_entries = self._build_domain_entries()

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
        Assure la consistance de nœud : non-débordement du plateau, respect des cases
        interdites et compatibilité avec les pièces verrouillées du défi.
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

    def _build_domain_entries(self) -> dict[str, list[tuple[tuple, frozenset[tuple]]]]:
        """
        Associe à chaque placement de D_i l'ensemble (frozenset) des cases absolues
        qu'il occupe sur le plateau, afin de filtrer les domaines et compter le MRV
        sans modifier le plateau à chaque test.
        """
        entries_by_piece: dict[str, list[tuple[tuple, frozenset[tuple]]]] = {}

        for piece_id in self.variables_x:
            entries: list[tuple[tuple, frozenset[tuple]]] = []
            if self.is_3d:
                for placement in self.domains_d[piece_id]:
                    orientation, x0, y0, z0 = placement
                    cells = frozenset((x0 + dx, y0 + dy, z0 + dz) for dx, dy, dz in orientation)
                    entries.append((placement, cells))
            else:
                for placement in self.domains_d[piece_id]:
                    orientation, x0, y0 = placement
                    cells = frozenset((x0 + dx, y0 + dy) for dx, dy in orientation)
                    entries.append((placement, cells))
            entries_by_piece[piece_id] = entries

        return entries_by_piece

    def _get_empty_cells(self) -> frozenset[tuple]:
        """Retourne l'ensemble des coordonnées actuellement vides sur le plateau."""
        if self.is_3d:
            assert isinstance(self.board, PyramidBoard)
            base = self.board.base
            return frozenset(
                (x, y, z)
                for z in range(base)
                for y in range(base - z)
                for x in range(base - z)
                if self.board.grid[z][y][x] is None
            )

        assert isinstance(self.board, Board)
        return frozenset(
            (x, y)
            for y in range(self.board.height)
            for x in range(self.board.width)
            if self.board.grid[y][x] is None
        )

    def _filter_domains(
        self,
        current_domains: dict[str, list[tuple[tuple, frozenset[tuple]]]],
        placed_piece: str,
        occupied_cells: frozenset[tuple],
    ) -> dict[str, list[tuple[tuple, frozenset[tuple]]]] | None:
        """
        Filtrage dynamique des domaines (Forward Checking) : après avoir posé `placed_piece`
        sur `occupied_cells`, retire de chaque domaine restant les placements qui entrent
        en conflit (violation d'une contrainte binaire de non-chevauchement).

        Retourne None dès qu'une variable restante voit son domaine devenir vide (impasse).
        """
        filtered_domains: dict[str, list[tuple[tuple, frozenset[tuple]]]] = {}

        for piece_id, entries in current_domains.items():
            if piece_id == placed_piece:
                continue
            compatible = [entry for entry in entries if occupied_cells.isdisjoint(entry[1])]
            if not compatible:
                return None
            filtered_domains[piece_id] = compatible

        return filtered_domains

    def _select_mrv_branch(
        self,
        current_domains: dict[str, list[tuple[tuple, frozenset[tuple]]]],
        empty_cells: frozenset[tuple],
    ) -> list[tuple[str, tuple, frozenset[tuple]]] | None:
        """
        Heuristique MRV exacte (Minimum Remaining Values — plus petit domaine d'abord, CM7 p. 5) :
        compare la plus petite taille de domaine parmi les pièces restantes et le plus petit
        nombre de placements couvrant une case vide, puis branche sur la contrainte la plus stricte.

        Retourne None si un domaine est vide ou si une case vide ne peut plus être couverte.
        """
        best_piece = min(current_domains, key=lambda piece_id: len(current_domains[piece_id]))
        best_piece_entries = current_domains[best_piece]
        best_piece_count = len(best_piece_entries)

        if best_piece_count == 0:
            return None

        # Coup forcé : inutile de compter les couvertures par case
        if best_piece_count == 1:
            placement, cells = best_piece_entries[0]
            return [(best_piece, placement, cells)]

        cell_counts = dict.fromkeys(empty_cells, 0)
        for entries in current_domains.values():
            for _, cells in entries:
                for cell in cells:
                    cell_counts[cell] += 1

        best_cell = min(cell_counts, key=cell_counts.__getitem__)
        best_cell_count = cell_counts[best_cell]

        if best_cell_count == 0:
            return None

        if best_piece_count <= best_cell_count:
            return [
                (best_piece, placement, cells)
                for placement, cells in best_piece_entries
            ]

        return [
            (piece_id, placement, cells)
            for piece_id, entries in current_domains.items()
            for placement, cells in entries
            if best_cell in cells
        ]

    def _detect_dead_island(self, remaining_pieces: Iterable[str]) -> bool:
        """
        Heuristique ad hoc d'élagage (détection d'instanciations non globalement consistantes) :
        parcourt les composantes connexes de cases vides (BFS) et retourne True s'il existe
        un îlot vide impossible à combler avec les pièces restantes.
        """
        remaining_list = list(remaining_pieces)
        if not remaining_list:
            return False

        empty_islands = self.board.get_empty_islands()
        if not empty_islands:
            return False

        available_sizes = [len(PIECES[piece_id]["coords"]) for piece_id in remaining_list]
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
        Lance la résolution CSP par Backtracking avec MRV exact et filtrage dynamique,
        puis retourne (succès, métriques). Si record_steps vaut True, enregistre chaque
        placement et retrait dans self.steps pour l'animation dans l'interface graphique.
        """
        self.explored_nodes = 0
        self.backtracks = 0
        self.steps = []
        self._record_steps = record_steps
        start_time = time.perf_counter()

        initial_empty_cells = self._get_empty_cells()
        success = self._backtrack(self._initial_domain_entries, initial_empty_cells)

        self.execution_time_ms = round((time.perf_counter() - start_time) * 1000, 3)
        self._record_steps = False
        return success, self.get_metrics(success)

    def _backtrack(
        self,
        current_domains: dict[str, list[tuple[tuple, frozenset[tuple]]]],
        empty_cells: frozenset[tuple],
    ) -> bool:
        """
        Boucle récursive du Backtracking (Test & Generate) avec filtrage dynamique :
        1. Sélectionne la branche la plus contrainte via MRV exact (_select_mrv_branch).
        2. Pose chaque candidat compatible sur le plateau.
        3. Filtre les domaines des pièces restantes (_filter_domains / Forward Checking).
        4. Vérifie éventuellement les îlots morts (_detect_dead_island).
        5. Effectue un retour arrière (remove_piece) en cas d'impasse.
        """
        self.explored_nodes += 1

        # Condition d'arrêt : toutes les cases sont remplies (instanciation complète consistante)
        if not empty_cells:
            return True

        # Il reste des cases vides mais plus aucune pièce : échec de cette branche
        if not current_domains:
            return False

        candidates = self._select_mrv_branch(current_domains, empty_cells)
        if candidates is None:
            return False

        for piece_id, placement, cells in candidates:
            self.board.place_piece(piece_id, *placement, locked=False)
            if self._record_steps:
                self.steps.append(("place", piece_id, self.board.placed_pieces[piece_id]))

            next_domains = self._filter_domains(current_domains, piece_id, cells)
            if next_domains is not None and (
                not self.enable_dead_islands or not self._detect_dead_island(next_domains)
            ):
                if self._backtrack(next_domains, empty_cells - cells):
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
