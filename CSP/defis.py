"""
defis.py - Gestionnaire de défis 2D et 3D pour le solveur (IQ Puzzler Pro XXL).

Classe Challenge compacte et épurée pour alimenter directement le solveur :
- Initialise le plateau adapté (RectangleBoard, DiamondBoard ou PyramidBoard)
  avec les pièces fixes déjà posées et verrouillées
- Isole les pièces libres restantes à placer
- Permet de vérifier la solution trouvée par rapport aux règles et au livret officiel

Exécution du test intégré depuis la racine du projet : python -m CSP.defis
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from Game_Element.orientation3D import CATALOG_3D, normalize_3d
from Game_Element.pieces import CATALOG, PIECES, normalize
from Game_Element.plateau import Board
from Game_Element.PlateauLosange import DiamondBoard
from Game_Element.PlateauPyramid import PyramidBoard
from Game_Element.plateauRectangle import RectangleBoard

CHALLENGES_FILE = Path(__file__).parent / "defis.json"


class Challenge:
    """
    Modélise un défi du jeu (2D ou 3D) et prépare le problème pour le solveur.

    Attributs accessibles par le solveur :
    - id : int (numéro du défi, de 1 à 188)
    - challenge_id : int (alias normalisé pour le solveur)
    - difficulty : str ("Starter", "Junior", "Expert", "Master", "Wizard")
    - mode : str ("rectangle", "losange" ou "pyramide")
    - board : Board | PyramidBoard (avec les pièces fixes posées et verrouillées)
    - fixed_pieces : list[dict] (pièces initiales imposées par l'énoncé)
    - free_pieces : list[str] (liste des pièces restant à placer, ex : ['C', 'F', 'L'])
    - solution : list (grille de la solution officielle du livret)
    """

    def __init__(self, challenge_id: int | str, json_file: str | Path = CHALLENGES_FILE):
        self.id = int(challenge_id)
        self.challenge_id = self.id

        # 1. Chargement des données depuis defis.json
        with open(json_file, "r", encoding="utf-8") as file:
            all_challenges = json.load(file)

        key = str(challenge_id)
        if key not in all_challenges:
            raise ValueError(f"Défi #{challenge_id} non trouvé dans {json_file}")

        data = all_challenges[key]
        self.mode = data.get("mode", "rectangle")
        self.difficulty = data.get("difficulte", "Inconnue")
        self.fixed_pieces = data.get("pieces_initiales", [])
        self.solution = data.get("solution_grille", [])

        # 2. Instanciation directe du bon plateau selon le mode
        self.board: Board | PyramidBoard
        if self.mode == "losange":
            self.board = DiamondBoard()
        elif self.mode == "rectangle":
            self.board = RectangleBoard()
        elif self.mode == "pyramide":
            self.board = PyramidBoard()
        else:
            raise ValueError(f"Mode de jeu inconnu : {self.mode}")

        # Pose des pièces imposées par le défi (verrouillées : le solveur ne peut pas les retirer)
        fixed_ids = set()
        for piece_data in self.fixed_pieces:
            piece_id = piece_data["id"]

            if self.mode == "pyramide":
                positions = [tuple(pos) for pos in piece_data["positions"]]
                x0 = min(x for x, y, z in positions)
                y0 = min(y for x, y, z in positions)
                z0 = min(z for x, y, z in positions)
                shape_3d = normalize_3d(positions)
                placed = self.board.place_piece(piece_id, shape_3d, x0, y0, z0, locked=True)
            else:
                x0, y0 = piece_data["x"], piece_data["y"]
                shape_2d = [tuple(coord) for coord in piece_data["forme"]]
                placed = self.board.place_piece(piece_id, shape_2d, x0, y0, locked=True)

            if not placed:
                raise ValueError(f"Impossible de poser la pièce initiale {piece_id} du défi #{self.id}")
            fixed_ids.add(piece_id)

        # 3. Détermination des pièces libres restantes
        self.free_pieces = sorted(set(PIECES.keys()) - fixed_ids)
        self.pieces_to_place = {piece_id: PIECES[piece_id]["coords"] for piece_id in self.free_pieces}

    def verify_solution(self, check_booklet: bool = True) -> bool:
        """
        Vérifie la validité de la solution présente sur le plateau :
        1. Le plateau est entièrement rempli et les 12 pièces (A..L) sont toutes posées.
        2. Chaque pièce posée possède une forme géométrique valide (2D ou 3D).
        3. Si check_booklet vaut True, vérifie en plus que la grille obtenue correspond
           case par case à la solution officielle du livret (solution_grille).
        """
        if not self.board.is_complete():
            return False

        if set(self.board.placed_pieces.keys()) != set(PIECES.keys()):
            return False

        # Vérification géométrique de chaque pièce posée
        if self.mode == "pyramide":
            for piece_id, coords in self.board.placed_pieces.items():
                if normalize_3d(coords) not in CATALOG_3D[piece_id]:
                    return False
                for x, y, z in coords:
                    if self.board.grid[z][y][x] != piece_id:
                        return False
        else:
            for piece_id, coords in self.board.placed_pieces.items():
                if normalize(coords) not in CATALOG[piece_id]:
                    return False
                for x, y in coords:
                    if self.board.grid[y][x] != piece_id:
                        return False

        if not check_booklet or not self.solution:
            return True

        # Comparaison case par case avec la solution officielle du livret
        if self.mode == "pyramide":
            assert isinstance(self.board, PyramidBoard)
            for z, level_rows in enumerate(self.solution):
                for y, row_str in enumerate(level_rows):
                    expected_row = row_str.split()
                    for x, expected_piece in enumerate(expected_row):
                        if self.board.grid[z][y][x] != expected_piece:
                            return False
        else:
            assert isinstance(self.board, Board)
            for y, row_str in enumerate(self.solution):
                expected_row = row_str.split()
                for x, expected_piece in enumerate(expected_row):
                    if self.board.in_board(x, y) and self.board.grid[y][x] != expected_piece:
                        return False

        return True

    def get_solver_data(self) -> dict[str, Any]:
        """Retourne un dictionnaire clé en main contenant tout ce dont le solveur a besoin."""
        return {
            "id": self.id,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "board": self.board,
            "free_pieces": self.free_pieces,
            "fixed_pieces": self.fixed_pieces,
            "solution": self.solution,
            "first_empty_cell": self.board.first_empty_cell(),
        }

    def __repr__(self) -> str:
        return (
            f"Challenge(id={self.id}, mode='{self.mode}', difficulty='{self.difficulty}', "
            f"fixed={len(self.fixed_pieces)}, free={len(self.free_pieces)})"
        )


if __name__ == "__main__":
    challenge_1 = Challenge(1)
    print("Défi #1 (Rectangle)  :", challenge_1)
    print("Pièces libres #1     :", challenge_1.free_pieces)

    challenge_65 = Challenge(65)
    print("Défi #65 (Losange)   :", challenge_65)
    print("Type plateau #65     :", type(challenge_65.board).__name__)
    print("Pièces libres #65    :", challenge_65.free_pieces)

    challenge_129 = Challenge(129)
    print("Défi #129 (Pyramide) :", challenge_129)
    print("Type plateau #129    :", type(challenge_129.board).__name__)
    print("Pièces libres #129   :", challenge_129.free_pieces)
