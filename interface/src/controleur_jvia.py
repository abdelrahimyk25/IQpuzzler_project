"""
controleur_jvia.py - Logique et interface du mode Joueur vs IA (2 plateaux séparés).

Principe de la partie (compatible 2D orthogonal, 2D diagonal et 3D pyramidal) :
- Le Joueur et l'IA partent exactement du même défi, chacun sur SON PROPRE plateau.
- L'IA calcule sa résolution à l'aide du vrai solveur CSP du projet (CSPSolver).
- La partie se joue tour par tour :
  1. Tour du Joueur (cadre gauche) : pose une pièce libre sur son plateau
     (possibilité aussi de retirer une pièce posée pour corriger une erreur).
  2. Tour de l'IA (cadre droit) : l'IA pose à son tour une pièce de sa solution CSP
     sur son propre plateau.
- Le premier qui complète entièrement son plateau remporte la partie !
"""

import pygame

from CSP.defis import Challenge
from CSP.solver import CSPSolver
from Game_Element.orientation3D import CATALOG_3D
from Game_Element.pieces import CATALOG, mirror, rotate
from controleur_ia import extraire_chemin_solution

# Délai visuel avant que l'IA pose sa pièce (pour bien suivre l'alternance des tours)
DELAI_COUP_IA_MS = 550

# Couleurs de l'interface (cohérentes avec controleur_ia.py)
BLANC = (255, 255, 255)
NOIR = (20, 20, 20)
GRIS_TEXTE = (95, 100, 110)
FOND_CADRE = (242, 246, 252)
FOND_CADRE_INACTIF = (248, 249, 252)
FOND_SELECTION = (218, 236, 255)
BORDURE_GRISE = (185, 192, 205)
BLEU = (50, 150, 250)
VERT_SUCCES = (30, 145, 75)
ROUGE_ECHEC = (205, 45, 45)
ORANGE_IA = (225, 125, 25)
HALO_IA = (255, 255, 255)

# Couleurs RGB officielles des 12 pièces (A..L)
COULEURS_PIECES = {
    "A": (252, 222, 23),
    "B": (240, 144, 11),
    "C": (225, 10, 25),
    "D": (181, 30, 33),
    "E": (234, 112, 166),
    "F": (129, 33, 128),
    "G": (23, 94, 169),
    "H": (25, 157, 218),
    "I": (163, 215, 240),
    "J": (140, 201, 190),
    "K": (18, 142, 94),
    "L": (151, 191, 34),
}


# =====================================================================
# 1. OUTILS GÉOMÉTRIQUES 2D / 3D
# =====================================================================

def classer_plan_3d(forme_3d):
    """Classe une orientation 3D : 0 = À plat, 1 = Incliné diag. 1, 2 = Incliné diag. 2."""
    if all(z == 0 for _, _, z in forme_3d):
        return 0
    if len({x - y for x, y, _ in forme_3d}) == 1:
        return 1
    return 2


def nom_plan_3d(plan):
    """Nom lisible d'un plan 3D pour l'affichage."""
    return {0: "À plat", 1: "Incliné diag. 1", 2: "Incliné diag. 2"}.get(plan, "Incliné 45°")


def orientations_3d_triees(piece_id):
    """Trie les orientations 3D d'une pièce : d'abord à plat, puis les deux plans inclinés."""
    return sorted(CATALOG_3D[piece_id], key=lambda forme: (classer_plan_3d(forme), forme))


def _poser_sur_plateau(plateau, piece_id, forme, ancrage, est_3d):
    """Pose une pièce sur un plateau 2D ou 3D."""
    if est_3d:
        x0, y0, z0 = ancrage
        return plateau.place_piece(piece_id, forme, x0, y0, z0, locked=False)
    x0, y0 = ancrage
    return plateau.place_piece(piece_id, forme, x0, y0, locked=False)


def _peut_poser(plateau, forme, ancrage, est_3d):
    """Vérifie si la forme peut être posée à l'ancrage donné (2D ou 3D)."""
    if est_3d:
        x0, y0, z0 = ancrage
        return plateau.can_place(forme, x0, y0, z0)
    x0, y0 = ancrage
    return plateau.can_place(forme, x0, y0)


def _lire_case(plateau, case, est_3d):
    """Lit le contenu d'une case sur un plateau 2D ou 3D."""
    if est_3d:
        x, y, z = case
        return plateau.grid[z][y][x]
    x, y = case
    return plateau.grid[y][x]


# =====================================================================
# 2. SESSION JOUEUR VS IA (DEUX PLATEAUX INDÉPENDANTS + CSPSOLVER)
# =====================================================================

class SessionJoueurVsIA:
    """
    Gère une partie tour par tour entre le Joueur et l'IA :
    - `self.plateau_joueur` : le plateau du joueur humain
    - `self.plateau_ia`     : le plateau indépendant de l'IA (alimenté par CSPSolver)
    """

    def __init__(self, id_defi):
        self.id_defi = int(id_defi)

        # Solution calculée une seule fois par le solveur CSP du projet
        self.calcul_ia_termine = False
        self.coups_solution_ia = []
        self.metriques_ia = {}

        self.reinitialiser()

    def reinitialiser(self):
        """Remet les deux plateaux sur le défi initial pour démarrer une nouvelle manche."""
        self.defi_joueur = Challenge(self.id_defi)
        self.defi_ia = Challenge(self.id_defi)

        self.plateau_joueur = self.defi_joueur.board
        self.plateau_ia = self.defi_ia.board
        self.est_3d = self.defi_joueur.mode == "pyramide"
        self.difficulte = self.defi_joueur.difficulty
        self.nb_pieces_a_poser = len(self.defi_joueur.free_pieces)

        # État du joueur
        self.pieces_restantes_joueur = list(self.defi_joueur.free_pieces)
        self.historique_joueur = []         # Pile des pièces posées par le joueur (pour Annuler)
        self.nb_coups_joueur = 0

        # État de l'IA
        self.indice_coup_ia = 0
        self.nb_coups_ia = 0
        self.dernier_coup_ia = []           # Coordonnées de la dernière pièce posée par l'IA
        self.temps_action_ia_ms = 0

        # État global de la partie
        self.tour = "joueur"                # "joueur" ou "ia"
        self.partie_terminee = False
        self.gagnant = None                 # "joueur" ou "ia"
        self.raison_fin = ""

        if self.calcul_ia_termine:
            self.message = "À ton tour ! Pose une pièce sur TON plateau."
        else:
            self.message = "Préparation de l'IA (CSPSolver)..."

        # Sélection de la première pièce libre du joueur
        self.piece_selectionnee = None
        self.forme_courante = None
        self.orientations_3d = []
        self.indice_orient_3d = 0
        self._selectionner_premiere_piece()

    def preparer_solution_ia(self):
        """
        Lance le vrai solveur CSP (CSP/solver.py) sur une copie du défi pour préparer
        les coups que l'IA jouera un par un sur son propre plateau.
        """
        if self.calcul_ia_termine:
            return
        defi_calcul = Challenge(self.id_defi)
        solveur = CSPSolver(defi_calcul)
        succes, self.metriques_ia = solveur.solve(record_steps=True)
        if succes:
            self.coups_solution_ia = extraire_chemin_solution(solveur.steps)
        else:
            self.coups_solution_ia = []
        self.calcul_ia_termine = True
        self.message = "À ton tour ! Pose une pièce sur TON plateau."

    def _selectionner_premiere_piece(self):
        """Sélectionne la première pièce libre de la réserve du joueur."""
        if self.pieces_restantes_joueur:
            self.selectionner_piece(self.pieces_restantes_joueur[0])
        else:
            self.piece_selectionnee = None
            self.forme_courante = None

    def selectionner_piece(self, piece_id):
        """Met une pièce libre en main avec son orientation initiale."""
        if piece_id not in self.pieces_restantes_joueur:
            return
        self.piece_selectionnee = piece_id
        if self.est_3d:
            self.orientations_3d = orientations_3d_triees(piece_id)
            self.indice_orient_3d = 0
            self.forme_courante = self.orientations_3d[0]
        else:
            self.forme_courante = CATALOG[piece_id][0]

    def pivoter_piece(self, sens=1):
        """Fait pivoter la pièce en main (90° en 2D, orientation suivante en 3D)."""
        if self.piece_selectionnee is None or self.partie_terminee:
            return
        if self.est_3d:
            self.indice_orient_3d = (self.indice_orient_3d + sens) % len(self.orientations_3d)
            self.forme_courante = self.orientations_3d[self.indice_orient_3d]
        else:
            nb_rotations = 1 if sens >= 0 else 3
            for _ in range(nb_rotations):
                self.forme_courante = rotate(self.forme_courante)

    def basculer_miroir_ou_plan(self):
        """Miroir en 2D, ou saut au plan 3D suivant (À plat / Incliné 1 / Incliné 2)."""
        if self.piece_selectionnee is None or self.partie_terminee:
            return
        if self.est_3d:
            plan_actuel = classer_plan_3d(self.forme_courante)
            plans_dispo = sorted({classer_plan_3d(f) for f in self.orientations_3d})
            suivant = plans_dispo[(plans_dispo.index(plan_actuel) + 1) % len(plans_dispo)]
            for idx, forme in enumerate(self.orientations_3d):
                if classer_plan_3d(forme) == suivant:
                    self.indice_orient_3d = idx
                    self.forme_courante = forme
                    break
        else:
            self.forme_courante = mirror(self.forme_courante)

    def info_orientation_3d(self):
        """Description courte de l'orientation 3D courante."""
        if not self.est_3d or self.forme_courante is None:
            return ""
        plan = nom_plan_3d(classer_plan_3d(self.forme_courante))
        return f"Orient. {self.indice_orient_3d + 1}/{len(self.orientations_3d)} ({plan})"

    def calculer_apercu(self, case_cible):
        """
        Calcule la pose potentielle de la pièce en main sur `case_cible` du plateau du joueur.
        Ancre une bille de la base de la forme directement sous le curseur.
        Retourne (valide, ancrage, coords_billes).
        """
        if (
            case_cible is None
            or self.forme_courante is None
            or self.tour != "joueur"
            or self.partie_terminee
            or not self.calcul_ia_termine
        ):
            return False, None, []

        if self.est_3d:
            cx, cy, cz = case_cible
            dx0, dy0, dz0 = min(self.forme_courante, key=lambda b: (b[2], b[1], b[0]))
            ancrage = (cx - dx0, cy - dy0, cz - dz0)
            x0, y0, z0 = ancrage
            coords = [(x0 + dx, y0 + dy, z0 + dz) for dx, dy, dz in self.forme_courante]
        else:
            cx, cy = case_cible
            dx0, dy0 = min(self.forme_courante, key=lambda b: (b[1], b[0]))
            ancrage = (cx - dx0, cy - dy0)
            x0, y0 = ancrage
            coords = [(x0 + dx, y0 + dy) for dx, dy in self.forme_courante]

        valide = _peut_poser(self.plateau_joueur, self.forme_courante, ancrage, self.est_3d)
        return valide, ancrage, coords

    def retirer_piece_joueur(self, piece_id):
        """Retire une pièce non verrouillée du plateau du joueur et la remet dans sa réserve."""
        if self.partie_terminee or self.tour != "joueur":
            return False
        if self.plateau_joueur.remove_piece(piece_id):
            if piece_id in self.historique_joueur:
                self.historique_joueur.remove(piece_id)
            if piece_id not in self.pieces_restantes_joueur:
                self.pieces_restantes_joueur.append(piece_id)
                self.pieces_restantes_joueur.sort()
            self.selectionner_piece(piece_id)
            self.message = f"Pièce {piece_id} retirée. Repose une pièce sur TON plateau !"
            return True
        return False

    def annuler_dernier_coup_joueur(self):
        """Retire la dernière pièce posée par le joueur sur son plateau."""
        if not self.historique_joueur:
            return False
        return self.retirer_piece_joueur(self.historique_joueur[-1])

    def cliquer_plateau_joueur(self, case_cible, temps_pygame_ms):
        """
        Gère un clic gauche sur le plateau du joueur :
        - Si la pose de la pièce sélectionnée est valide : la pose et passe le tour à l'IA.
        - Sinon, si la case cliquée contient une pièce posée par le joueur : la retire.
        Retourne True si le plateau du joueur a changé.
        """
        if case_cible is None or self.partie_terminee or self.tour != "joueur" or not self.calcul_ia_termine:
            return False

        # 1. Tentative de pose de la pièce en main
        valide, ancrage, _ = self.calculer_apercu(case_cible)
        if valide:
            pid = self.piece_selectionnee
            _poser_sur_plateau(self.plateau_joueur, pid, self.forme_courante, ancrage, self.est_3d)
            self.pieces_restantes_joueur.remove(pid)
            self.historique_joueur.append(pid)
            self.nb_coups_joueur += 1

            # Vérification de victoire du joueur
            if self.plateau_joueur.is_complete():
                self._terminer("joueur", "Tu as complété ton plateau avant l'IA !")
                return True

            # Passage au tour de l'IA
            self._selectionner_premiere_piece()
            self.tour = "ia"
            self.temps_action_ia_ms = temps_pygame_ms + DELAI_COUP_IA_MS
            self.message = f"Tu as posé {pid}. Tour de l'IA..."
            return True

        # 2. Si clic sur une pièce déjà posée par le joueur (non verrouillée) : on la reprend en main
        contenu = _lire_case(self.plateau_joueur, case_cible, self.est_3d)
        if contenu is not None and contenu != "#" and contenu not in self.plateau_joueur.locked_pieces:
            return self.retirer_piece_joueur(contenu)

        self.message = "Pose impossible ici (chevauchement ou hors plateau)."
        return False

    def mettre_a_jour_ia(self, temps_pygame_ms):
        """
        Exécute le tour de l'IA sur SON plateau une fois le délai visuel écoulé.
        Retourne True si le plateau de l'IA a été modifié.
        """
        if self.partie_terminee or self.tour != "ia" or not self.calcul_ia_termine:
            return False
        if temps_pygame_ms < self.temps_action_ia_ms:
            return False

        if self.indice_coup_ia >= len(self.coups_solution_ia):
            self.tour = "joueur"
            self.message = "À ton tour !"
            return False

        _, piece_id, coords = self.coups_solution_ia[self.indice_coup_ia]
        self.indice_coup_ia += 1
        self.nb_coups_ia += 1
        self.dernier_coup_ia = list(coords)

        # Applique le placement directement sur le plateau indépendant de l'IA
        if self.est_3d:
            for x, y, z in coords:
                self.plateau_ia.grid[z][y][x] = piece_id
        else:
            for x, y in coords:
                self.plateau_ia.grid[y][x] = piece_id
        self.plateau_ia.placed_pieces[piece_id] = list(coords)

        # Vérification de victoire de l'IA
        if self.plateau_ia.is_complete():
            temps_csp = self.metriques_ia.get("time_ms", 0.0)
            self._terminer("ia", f"L'IA a terminé son plateau en premier ! (CSP : {temps_csp} ms)")
            return True

        self.tour = "joueur"
        self.message = f"L'IA a posé la pièce {piece_id} sur son plateau. À ton tour !"
        return True

    def _terminer(self, gagnant, raison):
        """Clôture la manche."""
        self.partie_terminee = True
        self.gagnant = gagnant
        self.raison_fin = raison
        self.piece_selectionnee = None
        self.forme_courante = None
        self.message = raison

    def progression_joueur(self):
        """Nombre de pièces libres déjà placées par le joueur."""
        return self.nb_pieces_a_poser - len(self.pieces_restantes_joueur)

    def progression_ia(self):
        """Nombre de pièces libres déjà placées par l'IA."""
        return self.indice_coup_ia


# =====================================================================
# 3. COMPOSANTS GRAPHIQUES PARTAGÉS (2 CADRES, APERÇU, RÉSERVE)
# =====================================================================

def trouver_case_survolee(pos_souris, rect_plateau, coords_pixels, rayon_detection):
    """Retourne la case du plateau la plus proche du curseur (dans `rayon_detection`), ou None."""
    if not rect_plateau.collidepoint(pos_souris):
        return None

    rx = pos_souris[0] - rect_plateau.left
    ry = pos_souris[1] - rect_plateau.top
    meilleure_case = None
    meilleure_dist2 = rayon_detection * rayon_detection

    for case, (px, py) in coords_pixels.items():
        dist2 = (rx - px) ** 2 + (ry - py) ** 2
        if dist2 <= meilleure_dist2:
            meilleure_dist2 = dist2
            meilleure_case = case

    return meilleure_case


def dessiner_cadre_plateau(fenetre, rect_cadre, titre, est_actif, couleur_active):
    """
    Dessine une des deux "fenêtres" (cadre Joueur ou cadre IA) avec un titre en haut
    et une bordure mise en évidence quand c'est son tour.
    """
    fond = FOND_CADRE if est_actif else FOND_CADRE_INACTIF
    bordure = couleur_active if est_actif else BORDURE_GRISE
    epaisseur = 3 if est_actif else 1

    pygame.draw.rect(fenetre, fond, rect_cadre, border_radius=10)
    pygame.draw.rect(fenetre, bordure, rect_cadre, width=epaisseur, border_radius=10)

    police = pygame.font.Font(None, 22)
    couleur_txt = couleur_active if est_actif else GRIS_TEXTE
    surf = police.render(titre, True, couleur_txt)
    fenetre.blit(surf, surf.get_rect(center=(rect_cadre.centerx, rect_cadre.top + 15)))


def dessiner_bandeau_statut(fenetre, rect_bandeau, session):
    """Affiche le tour en cours (Joueur ou IA) ou l'annonce du vainqueur en fin de partie."""
    if session.partie_terminee:
        bordure = VERT_SUCCES if session.gagnant == "joueur" else ROUGE_ECHEC
        ligne1 = "VICTOIRE DU JOUEUR !" if session.gagnant == "joueur" else "VICTOIRE DE L'IA !"
        ligne2 = session.raison_fin
        couleur_l1, couleur_l2 = bordure, NOIR
    elif session.tour == "ia":
        bordure = ORANGE_IA
        ligne1 = "TOUR DE L'IA"
        ligne2 = session.message
        couleur_l1, couleur_l2 = ORANGE_IA, NOIR
    else:
        bordure = BLEU
        ligne1 = "TOUR DU JOUEUR"
        ligne2 = session.message
        couleur_l1, couleur_l2 = BLEU, NOIR

    pygame.draw.rect(fenetre, FOND_CADRE, rect_bandeau, border_radius=8)
    pygame.draw.rect(fenetre, bordure, rect_bandeau, width=2, border_radius=8)

    p1 = pygame.font.Font(None, 24)
    p2 = pygame.font.Font(None, 20)
    fenetre.blit(p1.render(ligne1, True, couleur_l1), p1.render(ligne1, True, couleur_l1).get_rect(
        center=(rect_bandeau.centerx, rect_bandeau.top + rect_bandeau.height // 3)
    ))
    fenetre.blit(p2.render(ligne2, True, couleur_l2), p2.render(ligne2, True, couleur_l2).get_rect(
        center=(rect_bandeau.centerx, rect_bandeau.top + (2 * rect_bandeau.height) // 3 + 2)
    ))


def dessiner_halo_dernier_coup_ia(fenetre, rect_plateau_ia, session, coords_pixels, rayon_ou_dict):
    """Entoure en blanc les billes du dernier coup joué par l'IA sur son plateau."""
    if not session.dernier_coup_ia:
        return
    for case in session.dernier_coup_ia:
        if case in coords_pixels:
            px, py = coords_pixels[case]
            rayon = rayon_ou_dict[case] if isinstance(rayon_ou_dict, dict) else rayon_ou_dict
            centre = (rect_plateau_ia.left + px, rect_plateau_ia.top + py)
            pygame.draw.circle(fenetre, HALO_IA, centre, max(4, rayon - 1), width=2)


def dessiner_apercu_piece(fenetre, rect_plateau_j, session, case_cible, coords_pixels, rayon_ou_dict):
    """
    Dessine un aperçu semi-transparent de la pièce tenue par le joueur sur SON plateau :
    - Couleur de la pièce + contour vert si la pose est valide
    - Rouge translucide si la pose est invalide
    """
    valide, _, coords = session.calculer_apercu(case_cible)
    if not coords:
        return

    calque = pygame.Surface(rect_plateau_j.size, pygame.SRCALPHA)
    couleur_piece = COULEURS_PIECES[session.piece_selectionnee]
    remplissage = (*couleur_piece, 185) if valide else (225, 50, 50, 155)
    contour = (35, 190, 80, 255) if valide else (190, 25, 25, 255)

    # En 3D, on trie par indice de ligne croissant pour respecter la perspective
    cases = sorted(coords, key=lambda c: c[1]) if session.est_3d else coords
    for case in cases:
        if case in coords_pixels:
            px, py = coords_pixels[case]
            rayon = rayon_ou_dict[case] if isinstance(rayon_ou_dict, dict) else rayon_ou_dict
            pygame.draw.circle(calque, remplissage, (px, py), rayon)
            pygame.draw.circle(calque, contour, (px, py), rayon, width=2)

    fenetre.blit(calque, rect_plateau_j.topleft)


def _forme_miniature(session, piece_id):
    """Forme 2D à afficher dans la carte d'une pièce (suit la rotation courante en 2D)."""
    if not session.est_3d and piece_id == session.piece_selectionnee and session.forme_courante:
        return session.forme_courante
    return CATALOG[piece_id][0]


def dessiner_reserve_pieces(fenetre, rect_zone, session, pos_souris):
    """
    Dessine la réserve des pièces libres du joueur dans `rect_zone`.
    Retourne {piece_id: pygame.Rect} pour la détection des clics.
    """
    pygame.draw.rect(fenetre, FOND_CADRE, rect_zone, border_radius=10)
    pygame.draw.rect(fenetre, BORDURE_GRISE, rect_zone, width=1, border_radius=10)

    cartes = {}
    pieces = session.pieces_restantes_joueur
    if not pieces:
        police = pygame.font.Font(None, 24)
        txt = police.render("Toutes tes pièces sont posées !", True, VERT_SUCCES)
        fenetre.blit(txt, txt.get_rect(center=rect_zone.center))
        return cartes

    nb = len(pieces)
    if rect_zone.width < 420:
        nb_cols = min(3, max(2, (nb + 1) // 2)) if nb > 3 else nb
    else:
        nb_cols = nb if nb <= 5 else (nb + 1) // 2
    nb_lignes = (nb + nb_cols - 1) // nb_cols

    marge = 7
    larg_carte = (rect_zone.width - marge * (nb_cols + 1)) // nb_cols
    haut_carte = (rect_zone.height - marge * (nb_lignes + 1)) // nb_lignes
    police_lettre = pygame.font.Font(None, 20)

    for idx, pid in enumerate(pieces):
        ligne = idx // nb_cols
        col = idx % nb_cols
        x = rect_zone.left + marge + col * (larg_carte + marge)
        y = rect_zone.top + marge + ligne * (haut_carte + marge)
        rect_carte = pygame.Rect(x, y, larg_carte, haut_carte)
        cartes[pid] = rect_carte

        est_sel = (pid == session.piece_selectionnee)
        survole = rect_carte.collidepoint(pos_souris) and not session.partie_terminee

        if est_sel:
            fond, bord, ep = FOND_SELECTION, BLEU, 3
        elif survole:
            fond, bord, ep = BLANC, BLEU, 2
        else:
            fond, bord, ep = BLANC, BORDURE_GRISE, 1

        pygame.draw.rect(fenetre, fond, rect_carte, border_radius=7)
        pygame.draw.rect(fenetre, bord, rect_carte, width=ep, border_radius=7)

        fenetre.blit(police_lettre.render(pid, True, NOIR), (rect_carte.left + 6, rect_carte.top + 4))

        # Dessin miniature de la pièce
        forme = _forme_miniature(session, pid)
        max_x = max(bx for bx, _ in forme) + 1
        max_y = max(by for _, by in forme) + 1

        pas_x = (larg_carte - 26) / max(1, max_x)
        pas_y = (haut_carte - 14) / max(1, max_y)
        pas = max(7, min(18, int(min(pas_x, pas_y))))
        rayon = max(3, pas // 2 - 1)

        orig_x = rect_carte.centerx + 4 - (max_x * pas) // 2
        orig_y = rect_carte.centery - (max_y * pas) // 2
        couleur_bille = COULEURS_PIECES[pid]

        for bx, by in forme:
            cx = orig_x + bx * pas + pas // 2
            cy = orig_y + by * pas + pas // 2
            pygame.draw.circle(fenetre, couleur_bille, (cx, cy), rayon)
            pygame.draw.circle(fenetre, (40, 40, 40), (cx, cy), rayon, width=1)

    return cartes
