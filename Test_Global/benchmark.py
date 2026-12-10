"""
benchmark.py - Banc d'essai et statistiques de performance du solveur (IQ Puzzler Pro XXL).
Rôle : Membre 3 (Banque de défis, Tests & Benchmark).

Fonctionnalités :
- Exécute et évalue le solveur sur les modes RECTANGLE (1-64), LOSANGE (65-128) ou PYRAMIDE (129-188).
- Trie par niveau de difficulté : Starter, Junior, Expert, Master, Wizard.
- Vérifie la validité de chaque solution trouvée et sa conformité au livret officiel.
- Calcule et affiche les moyennes (temps de calcul, nœuds explorés, taux de succès).

Utilisation : python Test_Global/benchmark.py --mode rectangle
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

# Force l'UTF-8 pour afficher correctement les accents et les symboles dans la console Windows
sys.stdout.reconfigure(encoding="utf-8")

# Ajout de la racine du projet au sys.path pour les imports des modules frères
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from CSP.defis import Challenge
from CSP.solver import CSPSolver

CHALLENGES_FILE = PROJECT_ROOT / "CSP" / "defis.json"
DIFFICULTIES = ["Starter", "Junior", "Expert", "Master", "Wizard"]


def run_benchmark(target_mode: str = "losange") -> None:
    """Lance le solveur sur tous les défis du mode choisi et calcule les moyennes par difficulté."""
    with open(CHALLENGES_FILE, "r", encoding="utf-8") as file:
        all_challenges = json.load(file)

    # 1. Regroupement des défis du mode par difficulté
    groups: dict[str, list[int]] = {difficulty: [] for difficulty in DIFFICULTIES}
    for challenge_id_str, data in all_challenges.items():
        if data.get("mode") == target_mode:
            difficulty = data.get("difficulte", "Starter").capitalize()
            if difficulty in groups:
                groups[difficulty].append(int(challenge_id_str))

    difficulty_stats = {}

    print("=" * 72)
    print(f"   BANC D'ESSAI AUTOMATISÉ - MODE {target_mode.upper()} (IQ-PUZZLER PRO)")
    print("=" * 72)

    # 2. Exécution niveau par niveau
    for difficulty in DIFFICULTIES:
        challenge_ids = sorted(groups[difficulty])
        if not challenge_ids:
            continue

        print(f"\n▶ [{difficulty.upper()}] ({len(challenge_ids)} défis)")
        print("-" * 72)

        times_list = []
        nodes_list = []
        success_count = 0

        for challenge_id in challenge_ids:
            try:
                # Challenge instancie directement le bon plateau (rectangle, losange ou pyramide)
                challenge = Challenge(challenge_id)
                start_time = time.perf_counter()
                solver = CSPSolver(challenge)
                solved, metrics = solver.solve()
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                nodes = metrics.get("explored_nodes", 0)
                is_valid = solved and challenge.verify_solution(check_booklet=False)
                matches_booklet = is_valid and challenge.verify_solution(check_booklet=True)
            except Exception:
                # Un défi invalide (ou une erreur du solveur) est compté comme un échec
                is_valid, matches_booklet, elapsed_ms, nodes = False, False, 0.0, 0

            if is_valid:
                success_count += 1
                times_list.append(elapsed_ms)
                nodes_list.append(nodes)
                note = "" if matches_booklet else " (variante valide)"
                status_label = f"✅ SUCCÈS{note}"
            else:
                status_label = "❌ ÉCHEC "

            print(
                f"  Défi #{challenge_id:03d} | {status_label:<28} | "
                f"Temps: {elapsed_ms:8.2f} ms | Nœuds: {nodes:6d}"
            )

        # Calcul des moyennes pour la difficulté (uniquement sur les défis réussis)
        num_ok = len(times_list)
        difficulty_stats[difficulty] = {
            "total": len(challenge_ids),
            "success": success_count,
            "rate": (success_count / len(challenge_ids)) * 100.0,
            "avg_time": sum(times_list) / num_ok if num_ok else 0.0,
            "avg_nodes": sum(nodes_list) / num_ok if num_ok else 0.0,
        }

    # 3. Tableau de synthèse final
    print("\n" + "=" * 72)
    print(f"       SYNTHÈSE DES MOYENNES PAR DIFFICULTÉ ({target_mode.upper()})")
    print("=" * 72)
    print(f"{'Difficulté':<12} | {'Succès':<10} | {'Taux':<8} | {'Temps moyen':<14} | {'Nœuds moy.'}")
    print("-" * 72)

    for difficulty, stats in difficulty_stats.items():
        print(
            f"{difficulty:<12} | {stats['success']:>2d}/{stats['total']:<2d}      | "
            f"{stats['rate']:>5.1f} % | {stats['avg_time']:>9.2f} ms   | {stats['avg_nodes']:>9.1f}"
        )
    print("=" * 72)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark IQ-Puzzler Pro")
    parser.add_argument(
        "--mode",
        choices=["rectangle", "losange", "pyramide"],
        default="losange",
        help="Mode de jeu à tester",
    )
    parsed_args = parser.parse_args()

    run_benchmark(target_mode=parsed_args.mode)
