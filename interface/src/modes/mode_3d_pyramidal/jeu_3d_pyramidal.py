"""
jeu_3d_pyramidal.py - Affichage de la pyramide 3D (5 étages) et animation de la résolution IA.
"""

import pygame

from controleur_ia import SessionResolutionIA, dessiner_encadre_metriques
from ui import Image, Boule, Bouton

# Couleurs de l'interface
BLANC = (255, 255, 255)
NOIR = (0, 0, 0)
GRIS_CLAIR = (200, 200, 200)
BLEU = (50, 150, 250)

# Couleurs RGB des 12 pièces officielles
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

# Coordonnées (x_pixel, y_pixel, rayon) sur l'image 216x471 pour chaque case (étage, ligne, colonne)
COORD_PYRAMIDE = {
    # Étage 0 (5x5)
    (0, 0, 0): (46, 342, 15),
    (0, 0, 1): (77, 342, 15),
    (0, 0, 2): (108, 342, 15),
    (0, 0, 3): (139, 342, 15),
    (0, 0, 4): (170, 342, 15),
    (0, 1, 0): (44, 360, 16),
    (0, 1, 1): (76, 360, 16),
    (0, 1, 2): (108, 360, 16),
    (0, 1, 3): (141, 360, 16),
    (0, 1, 4): (173, 360, 16),
    (0, 2, 0): (40, 380, 17),
    (0, 2, 1): (74, 380, 17),
    (0, 2, 2): (108, 380, 17),
    (0, 2, 3): (142, 380, 17),
    (0, 2, 4): (177, 380, 17),
    (0, 3, 0): (36, 401, 18),
    (0, 3, 1): (73, 401, 18),
    (0, 3, 2): (108, 401, 18),
    (0, 3, 3): (144, 401, 18),
    (0, 3, 4): (180, 401, 18),
    (0, 4, 0): (33, 426, 19),
    (0, 4, 1): (70, 426, 19),
    (0, 4, 2): (108, 426, 19),
    (0, 4, 3): (146, 426, 19),
    (0, 4, 4): (184, 426, 19),
    # Étage 1 (4x4)
    (1, 0, 0): (62, 236, 15),
    (1, 0, 1): (93, 236, 15),
    (1, 0, 2): (124, 236, 15),
    (1, 0, 3): (155, 236, 15),
    (1, 1, 0): (59, 255, 16),
    (1, 1, 1): (92, 255, 16),
    (1, 1, 2): (124, 255, 16),
    (1, 1, 3): (157, 255, 16),
    (1, 2, 0): (57, 274, 17),
    (1, 2, 1): (91, 274, 17),
    (1, 2, 2): (125, 274, 17),
    (1, 2, 3): (159, 274, 17),
    (1, 3, 0): (54, 295, 18),
    (1, 3, 1): (90, 295, 18),
    (1, 3, 2): (127, 295, 18),
    (1, 3, 3): (163, 295, 18),
    # Étage 2 (3x3)
    (2, 0, 0): (77, 153, 15),
    (2, 0, 1): (108, 153, 15),
    (2, 0, 2): (139, 153, 15),
    (2, 1, 0): (75, 173, 16),
    (2, 1, 1): (108, 173, 16),
    (2, 1, 2): (141, 173, 16),
    (2, 2, 0): (74, 192, 17),
    (2, 2, 1): (108, 192, 17),
    (2, 2, 2): (142, 192, 17),
    # Étage 3 (2x2)
    (3, 0, 0): (93, 89, 15),
    (3, 0, 1): (124, 89, 15),
    (3, 1, 0): (92, 109, 16),
    (3, 1, 1): (125, 109, 16),
    # Étage 4 (1x1)
    (4, 0, 0): (108, 24, 15),
}


def redessiner_grille_pyramidale(plateau, grille):
    """Réinitialise l'image de la pyramide puis dessine les billes de l'arrière vers l'avant."""
    plateau.reinitialiser()
    boules = {}
    nb_boules = 5

    for etage in range(5):
        for ligne in range(nb_boules):
            for colonne in range(nb_boules):
                lettre = grille[etage][ligne][colonne]
                if lettre is not None:
                    cle = (etage, ligne, colonne)
                    coord_x, coord_y, rayon = COORD_PYRAMIDE[cle]
                    couleur = COULEURS_PIECES[lettre]
                    boules[cle] = Boule(coord_x, coord_y, couleur, rayon)
        nb_boules -= 1

    # Tri par indice de ligne croissant pour respecter la perspective (arrière-plan vers premier plan)
    for _, boule in sorted(boules.items(), key=lambda item: item[0][1]):
        boule.dessiner(plateau.image_base)


def afficher_plateau_3d_pyramidal(
    fenetre,
    id_defi=129,
    mode_partie="ia_seule",
    etat_retour="difficulte_3d_pyramidal",
):
    horloge = pygame.time.Clock()

    # Polices
    police_titre = pygame.font.Font(None, 40)
    police_bouton = pygame.font.Font(None, 28)
    police_info = pygame.font.Font(None, 22)

    # Fond du plateau pyramidal (étroit et haut : 216x471)
    plateau = Image(0, 0, 216, 471, "plateau_3d_pyramidal.png")

    # Session de résolution IA et affichage initial de l'énoncé
    session = SessionResolutionIA(id_defi)
    redessiner_grille_pyramidale(plateau, session.grille_actuelle)

    # Boutons affichés à droite de la pyramide une fois la résolution terminée
    bouton_rejouer = Bouton("Rejouer", 0, 0, 220, 44, GRIS_CLAIR, BLEU)
    bouton_menu = Bouton("Retour au menu", 0, 0, 220, 44, GRIS_CLAIR, BLEU)

    premier_affichage_fait = False

    en_cours = True
    while en_cours:
        largeur_f = fenetre.get_width()
        hauteur_f = fenetre.get_height()

        # La pyramide est placée à gauche pour laisser un panneau lisible à droite
        plateau.rect.center = (int(largeur_f * 0.27), hauteur_f // 2 + 8)
        centre_droite_x = int(largeur_f * 0.66)

        # Lancement du calcul instantané juste après le premier rendu
        if mode_partie == "ia_seule" and premier_affichage_fait and not session.calcul_termine:
            pygame.event.pump()
            session.lancer_calcul_instantane(pygame.time.get_ticks())

        # Avancement pas à pas de l'animation IA
        if mode_partie == "ia_seule" and session.mettre_a_jour(pygame.time.get_ticks()):
            redessiner_grille_pyramidale(plateau, session.grille_actuelle)

        # Positionnement du panneau latéral de métriques et des boutons à droite
        largeur_cadre = min(360, int(largeur_f * 0.45))
        rect_metriques = pygame.Rect(0, 0, largeur_cadre, 210)
        rect_metriques.center = (centre_droite_x, hauteur_f // 2 - 45)

        bouton_rejouer.rect.midtop = (centre_droite_x, rect_metriques.bottom + 18)
        bouton_menu.rect.midtop = (centre_droite_x, bouton_rejouer.rect.bottom + 12)

        # Gestion des événements
        pos_souris = pygame.mouse.get_pos()
        clic_souris = (False, False, False)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quitter"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return etat_retour
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clic_souris = (True, False, False)

        if mode_partie == "ia_seule" and session.animation_terminee:
            bouton_rejouer.verifier_survol(pos_souris)
            bouton_menu.verifier_survol(pos_souris)

            if bouton_rejouer.a_ete_clique(pos_souris, clic_souris):
                session.rejouer(pygame.time.get_ticks())
                redessiner_grille_pyramidale(plateau, session.grille_actuelle)
            elif bouton_menu.a_ete_clique(pos_souris, clic_souris):
                return "menu"

        # Affichage
        fenetre.fill(BLANC)

        texte_titre = f"Défi #{session.id_defi} — {session.difficulte} (3D Pyramidal)"
        titre = police_titre.render(texte_titre, True, NOIR)
        titre_rect = titre.get_rect(center=(largeur_f // 2, 26))
        fenetre.blit(titre, titre_rect)

        plateau.dessiner(fenetre)

        if mode_partie == "ia_seule":
            if session.animation_terminee:
                dessiner_encadre_metriques(fenetre, rect_metriques, session.metriques, vertical=True)
                bouton_rejouer.dessiner(fenetre, police_bouton)
                bouton_menu.dessiner(fenetre, police_bouton)
            else:
                progression = police_info.render(session.texte_progression(), True, NOIR)
                prog_rect = progression.get_rect(center=(centre_droite_x, hauteur_f // 2))
                fenetre.blit(progression, prog_rect)
        else:
            # Point d'extension prévu pour le futur mode Joueur vs IA
            msg = police_info.render("Mode Joueur vs IA : à implémenter", True, NOIR)
            fenetre.blit(msg, msg.get_rect(center=(centre_droite_x, hauteur_f // 2)))

        info = police_info.render("Appuie sur ECHAP pour revenir à la sélection de la grille", True, BLEU)
        info_rect = info.get_rect(center=(largeur_f // 2, hauteur_f - 16))
        fenetre.blit(info, info_rect)

        pygame.display.flip()
        premier_affichage_fait = True
        horloge.tick(60)
