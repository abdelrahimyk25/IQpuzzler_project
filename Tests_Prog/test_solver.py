"""
test_solver.py - Test du solveur CSP sur des défis 2D (rectangle, losange) et 3D (pyramide).

Pour chaque défi : affiche le plateau initial, lance la résolution, vérifie la solution
avec verify_solution(), puis affiche les métriques et le plateau résolu.
"""

import sys
from pathlib import Path

# Ajout de la racine du projet au sys.path pour pouvoir importer les modules du projet
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from CSP.defis import Challenge
from CSP.solver import CSPSolver

# Test sur des défis Rectangle (#1, #25, #64), Losange (#65) et Pyramide 3D (#129, #155)
for challenge_num in (1, 25, 64, 65, 129, 155):
    print(f"================ DÉFI #{challenge_num} ================")
    challenge = Challenge(challenge_num)
    print(
        f"Mode : {challenge.mode} | Difficulté : {challenge.difficulty} | "
        f"Variables X à placer ({len(challenge.free_pieces)}) : {challenge.free_pieces}"
    )
    print("\nPlateau initial :")
    challenge.board.display()

    solver = CSPSolver(challenge, enable_dead_islands=True)
    found, metrics = solver.solve()

    if found:
        matches_booklet = challenge.verify_solution()
        print(
            f"Solution trouvée en {metrics['time_ms']} ms "
            f"({metrics['explored_nodes']} nœuds, {metrics['backtracks']} backtracks) "
            f"| Conforme au livret : {matches_booklet}"
        )
        challenge.board.display()
    else:
        print("Aucune solution trouvée.")
