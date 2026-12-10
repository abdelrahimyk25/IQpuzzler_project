"""
controleur_ia.py - Gestion de la résolution IA et de son animation pas à pas dans Pygame.

Fonctionnement en 2 étapes :
1. Résolution instantanée via CSPSolver(record_steps=True) : on récupère immédiatement les
   vraies métriques de performance (temps réel en ms, nœuds explorés, backtracks) ainsi que
   la liste complète des coups effectués (placements et retraits).
2. Relecture visuelle dans la boucle Pygame : les coups sont rejoués un par un sur la grille
   affichée avec un intervalle de temps adaptatif (plus il y a de nœuds/coups, plus le délai
   entre deux coups diminue afin que l'animation dure toujours environ 4 secondes).
"""

import pygame

from CSP.defis import Challenge
from CSP.solver import CSPSolver

# Paramètres temporels de l'animation (en millisecondes)
PAUSE_INITIALE_MS = 600.0        # Pause initiale pour observer l'énoncé avant le premier coup
DUREE_CIBLE_MS = 9000.0          # Durée moyenne visée pour la résolution à l'écran (~9 secondes)
INTERVALLE_MAX_MS = 1100.0       # Délai maximum entre deux coups (~1,1 s par pièce sur les chemins courts)
INTERVALLE_MIN_MS = 25.0         # Délai minimum de sécurité entre deux coups
SEUIL_NOEUDS_CHEMIN_SEUL = 70    # Au-delà de 70 nœuds explorés, on n'anime que le chemin solution

# Couleurs de l'encadré de métriques
FOND_CADRE = (242, 246, 252)
BORDURE_CADRE = (50, 150, 250)
NOIR = (20, 20, 20)
VERT_SUCCES = (30, 140, 75)
ROUGE_ECHEC = (200, 40, 40)


def calculer_intervalle_ms(nb_coups):
    """
    Calcule le temps (en ms) entre deux coups sur l'interface.
    Plus l'IA explore de nœuds (et donc joue de coups), plus cet intervalle est réduit
    pour conserver une durée totale d'animation agréable et quasi constante.
    """
    if nb_coups <= 0:
        return INTERVALLE_MAX_MS

    intervalle = DUREE_CIBLE_MS / nb_coups
    if intervalle > INTERVALLE_MAX_MS:
        return INTERVALLE_MAX_MS
    if intervalle < INTERVALLE_MIN_MS:
        return INTERVALLE_MIN_MS
    return intervalle


def extraire_chemin_solution(coups):
    """
    Filtre l'historique complet du Backtracking pour ne garder que les placements
    du chemin gagnant (chaque retrait annule le dernier placement en cours sur la pile).
    """
    chemin = []
    for action, piece_id, coords in coups:
        if action == "place":
            chemin.append(("place", piece_id, coords))
        elif action == "remove" and chemin:
            chemin.pop()
    return chemin


def copier_grille(grille, est_3d):
    """Retourne une copie indépendante d'une grille 2D ou 3D."""
    if est_3d:
        return [[ligne[:] for ligne in etage] for etage in grille]
    return [ligne[:] for ligne in grille]


class SessionResolutionIA:
    """Pilote le calcul instantané puis la relecture coup par coup d'un défi."""

    def __init__(self, id_defi):
        self.id_defi = int(id_defi)
        self.defi_initial = Challenge(self.id_defi)
        self.est_3d = self.defi_initial.mode == "pyramide"
        self.difficulte = self.defi_initial.difficulty

        # Grille affichée à l'écran (démarre avec uniquement les pièces fixes du défi)
        self.grille_actuelle = copier_grille(self.defi_initial.board.grid, self.est_3d)

        # Résultats du solveur
        self.calcul_termine = False
        self.succes = False
        self.metriques = {}
        self.coups = []
        self.mode_chemin_seul = False

        # État d'avancement de l'animation
        self.indice_coup = 0
        self.intervalle_ms = INTERVALLE_MAX_MS
        self.temps_depart_ms = 0
        self.animation_terminee = False

    def lancer_calcul_instantane(self, temps_pygame_ms):
        """Exécute le solveur CSP d'une traite pour mesurer ses performances et préparer l'animation."""
        defi_calcul = Challenge(self.id_defi)
        solveur = CSPSolver(defi_calcul)
        self.succes, self.metriques = solveur.solve(record_steps=True)

        # Au-delà de 70 nœuds explorés, on n'affiche que les placements du chemin solution
        nb_noeuds = self.metriques.get("explored_nodes", 0)
        if nb_noeuds > SEUIL_NOEUDS_CHEMIN_SEUL and self.succes:
            self.coups = extraire_chemin_solution(solveur.steps)
            self.mode_chemin_seul = True
        else:
            self.coups = solveur.steps
            self.mode_chemin_seul = False

        self.calcul_termine = True
        self.intervalle_ms = calculer_intervalle_ms(len(self.coups))
        self.indice_coup = 0
        self.temps_depart_ms = temps_pygame_ms + PAUSE_INITIALE_MS
        self.animation_terminee = len(self.coups) == 0

    def rejouer(self, temps_pygame_ms):
        """Remet le plateau à son état initial pour rejouer l'animation sans recalculer."""
        self.grille_actuelle = copier_grille(self.defi_initial.board.grid, self.est_3d)
        self.indice_coup = 0
        self.temps_depart_ms = temps_pygame_ms + PAUSE_INITIALE_MS
        self.animation_terminee = len(self.coups) == 0

    def _appliquer_coup(self, coup):
        """Applique un placement ou un retrait sur la grille affichée."""
        action, piece_id, coords = coup
        valeur = piece_id if action == "place" else None

        if self.est_3d:
            for x, y, z in coords:
                self.grille_actuelle[z][y][x] = valeur
        else:
            for x, y in coords:
                self.grille_actuelle[y][x] = valeur

    def mettre_a_jour(self, temps_pygame_ms):
        """
        Fait avancer l'animation en fonction du temps écoulé.
        Retourne True si la grille a changé (il faut alors redessiner le plateau).
        """
        if not self.calcul_termine or self.animation_terminee:
            return False

        temps_ecoule = temps_pygame_ms - self.temps_depart_ms
        if temps_ecoule < 0:
            return False

        cible = int(temps_ecoule / self.intervalle_ms) + 1
        if cible > len(self.coups):
            cible = len(self.coups)

        if cible <= self.indice_coup:
            return False

        while self.indice_coup < cible:
            self._appliquer_coup(self.coups[self.indice_coup])
            self.indice_coup += 1

        if self.indice_coup >= len(self.coups):
            self.animation_terminee = True

        return True

    def texte_progression(self):
        """Retourne un court texte décrivant l'étape actuelle pendant la résolution."""
        if not self.calcul_termine:
            return "Calcul de la solution par l'IA en cours..."
        if not self.animation_terminee:
            if self.mode_chemin_seul:
                nb_noeuds = self.metriques.get("explored_nodes", 0)
                return (
                    f"Chemin solution ({nb_noeuds} nœuds explorés) — "
                    f"pièce {self.indice_coup} / {len(self.coups)}"
                )
            return f"Résolution IA pas à pas... (coup {self.indice_coup} / {len(self.coups)})"
        return ""


def dessiner_encadre_metriques(fenetre, rect_cadre, metriques, vertical=False):
    """
    Dessine un encadré récapitulatif des métriques de performance de l'IA.
    - vertical=False : bandeau horizontal compact (sous les plateaux 2D)
    - vertical=True  : panneau latéral (à droite de la pyramide 3D)
    """
    pygame.draw.rect(fenetre, FOND_CADRE, rect_cadre, border_radius=10)
    pygame.draw.rect(fenetre, BORDURE_CADRE, rect_cadre, width=2, border_radius=10)

    police_titre = pygame.font.Font(None, 26)
    police_texte = pygame.font.Font(None, 23)

    succes = metriques.get("success", False)
    temps_ms = metriques.get("time_ms", 0.0)
    noeuds = metriques.get("explored_nodes", 0)
    backtracks = metriques.get("backtracks", 0)
    nb_pieces = metriques.get("initial_variables", 0)

    couleur_statut = VERT_SUCCES if succes else ROUGE_ECHEC
    texte_statut = (
        f"Résolu par l'IA en {temps_ms} ms (temps réel de calcul)"
        if succes
        else "Aucune solution trouvée"
    )

    if vertical:
        lignes = [
            ("Résultat : " + ("Succès" if succes else "Échec"), police_titre, couleur_statut),
            (f"Temps réel IA : {temps_ms} ms", police_texte, NOIR),
            (f"Nœuds explorés : {noeuds}", police_texte, NOIR),
            (f"Backtracks : {backtracks}", police_texte, NOIR),
            (f"Pièces libres placées : {nb_pieces}", police_texte, NOIR),
        ]
        pas_y = rect_cadre.height // (len(lignes) + 1)
        for index, (texte, police, couleur) in enumerate(lignes):
            surf = police.render(texte, True, couleur)
            rect_txt = surf.get_rect(
                center=(rect_cadre.centerx, rect_cadre.top + pas_y * (index + 1))
            )
            fenetre.blit(surf, rect_txt)
    else:
        surf_haut = police_titre.render(texte_statut, True, couleur_statut)
        rect_haut = surf_haut.get_rect(
            center=(rect_cadre.centerx, rect_cadre.top + rect_cadre.height // 3)
        )
        fenetre.blit(surf_haut, rect_haut)

        resume = (
            f"Nœuds explorés : {noeuds}   |   "
            f"Backtracks : {backtracks}   |   "
            f"Pièces placées : {nb_pieces}"
        )
        surf_bas = police_texte.render(resume, True, NOIR)
        rect_bas = surf_bas.get_rect(
            center=(rect_cadre.centerx, rect_cadre.top + (2 * rect_cadre.height) // 3)
        )
        fenetre.blit(surf_bas, rect_bas)
