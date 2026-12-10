"""
jeu_2d_diagonal.py - Affichage du plateau 2D diagonal / losange (grille 9x9) et animation IA.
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

# Coordonnées en pixels (sur l'image 667x392) pour chaque case (ligne, colonne) valide du losange
COORD_LOSANGE = {
    # Ligne 0
    (0, 4): (498, 34),
    (0, 5): (539, 75),
    (0, 6): (580, 115),
    (0, 7): (621, 156),
    # Ligne 1
    (1, 4): (458, 75),
    (1, 5): (499, 115),
    (1, 6): (540, 156),
    (1, 7): (581, 196),
    (1, 8): (621, 236),
    # Ligne 2
    (2, 2): (336, 34),
    (2, 3): (377, 75),
    (2, 4): (417, 115),
    (2, 5): (458, 156),
    (2, 6): (499, 196),
    (2, 7): (540, 236),
    (2, 8): (580, 277),
    # Ligne 3
    (3, 2): (296, 75),
    (3, 3): (336, 115),
    (3, 4): (377, 156),
    (3, 5): (417, 196),
    (3, 6): (458, 236),
    (3, 7): (499, 277),
    (3, 8): (540, 318),
    # Ligne 4
    (4, 0): (174, 34),
    (4, 1): (214, 75),
    (4, 2): (255, 115),
    (4, 3): (296, 156),
    (4, 4): (336, 196),
    (4, 5): (377, 236),
    (4, 6): (417, 277),
    (4, 7): (458, 318),
    (4, 8): (499, 358),
    # Ligne 5
    (5, 0): (133, 75),
    (5, 1): (174, 115),
    (5, 2): (214, 156),
    (5, 3): (255, 196),
    (5, 4): (296, 236),
    (5, 5): (336, 277),
    (5, 6): (377, 318),
    # Ligne 6
    (6, 0): (92, 115),
    (6, 1): (133, 156),
    (6, 2): (174, 196),
    (6, 3): (214, 236),
    (6, 4): (255, 277),
    (6, 5): (296, 318),
    (6, 6): (336, 358),
    # Ligne 7
    (7, 0): (52, 156),
    (7, 1): (92, 196),
    (7, 2): (133, 236),
    (7, 3): (174, 277),
    (7, 4): (214, 318),
    # Ligne 8
    (8, 1): (52, 236),
    (8, 2): (92, 277),
    (8, 3): (133, 318),
    (8, 4): (174, 358),
}


def redessiner_grille_diagonale(plateau, grille):
    """Réinitialise l'image du plateau losange puis dessine les billes posées (ignore '#' et None)."""
    plateau.reinitialiser()
    for ligne in range(9):
        for colonne in range(9):
            lettre = grille[ligne][colonne]
            # Correction du bug : on ignore à la fois les cases interdites ("#") et les cases vides (None)
            if lettre != "#" and lettre is not None:
                coord_x, coord_y = COORD_LOSANGE[(ligne, colonne)]
                couleur = COULEURS_PIECES[lettre]
                boule = Boule(coord_x, coord_y, couleur, 27)
                boule.dessiner(plateau.image_base)


def afficher_plateau_2d_diagonal(
    fenetre,
    id_defi=65,
    mode_partie="ia_seule",
    etat_retour="difficulte_2d_diagonal",
):
    horloge = pygame.time.Clock()

    # Polices
    police_titre = pygame.font.Font(None, 38)
    police_bouton = pygame.font.Font(None, 26)
    police_info = pygame.font.Font(None, 20)

    # Fond du plateau losange
    plateau = Image(0, 0, 667, 392, "plateau_2d_diagonal.png")

    # Session de résolution IA et affichage initial de l'énoncé
    session = SessionResolutionIA(id_defi)
    redessiner_grille_diagonale(plateau, session.grille_actuelle)

    # Boutons affichés une fois la résolution terminée
    bouton_rejouer = Bouton("Rejouer", 0, 0, 165, 38, GRIS_CLAIR, BLEU)
    bouton_menu = Bouton("Retour au menu", 0, 0, 205, 38, GRIS_CLAIR, BLEU)

    premier_affichage_fait = False

    en_cours = True
    while en_cours:
        largeur_f = fenetre.get_width()
        hauteur_f = fenetre.get_height()

        # Positionnement du plateau pour laisser la place au bandeau de métriques et aux boutons
        y_plateau = max(242, (hauteur_f - 140) // 2)
        plateau.rect.center = (largeur_f // 2, y_plateau)

        # Lancement du calcul instantané juste après le premier rendu
        if mode_partie == "ia_seule" and premier_affichage_fait and not session.calcul_termine:
            pygame.event.pump()
            session.lancer_calcul_instantane(pygame.time.get_ticks())

        # Avancement pas à pas de l'animation IA
        if mode_partie == "ia_seule" and session.mettre_a_jour(pygame.time.get_ticks()):
            redessiner_grille_diagonale(plateau, session.grille_actuelle)

        # Positionnement de l'encadré de métriques et des boutons
        largeur_cadre = min(620, largeur_f - 40)
        rect_metriques = pygame.Rect(0, 0, largeur_cadre, 64)
        rect_metriques.midtop = (largeur_f // 2, plateau.rect.bottom + 8)

        espacement_boutons = 20
        largeur_totale_boutons = bouton_rejouer.rect.width + espacement_boutons + bouton_menu.rect.width
        x_boutons = (largeur_f - largeur_totale_boutons) // 2
        y_boutons = rect_metriques.bottom + 8
        bouton_rejouer.rect.topleft = (x_boutons, y_boutons)
        bouton_menu.rect.topleft = (x_boutons + bouton_rejouer.rect.width + espacement_boutons, y_boutons)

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
                redessiner_grille_diagonale(plateau, session.grille_actuelle)
            elif bouton_menu.a_ete_clique(pos_souris, clic_souris):
                return "menu"

        # Affichage
        fenetre.fill(BLANC)

        texte_titre = f"Défi #{session.id_defi} — {session.difficulte} (2D Diagonal)"
        titre = police_titre.render(texte_titre, True, NOIR)
        titre_rect = titre.get_rect(center=(largeur_f // 2, 24))
        fenetre.blit(titre, titre_rect)

        plateau.dessiner(fenetre)

        if mode_partie == "ia_seule":
            if session.animation_terminee:
                dessiner_encadre_metriques(fenetre, rect_metriques, session.metriques, vertical=False)
                bouton_rejouer.dessiner(fenetre, police_bouton)
                bouton_menu.dessiner(fenetre, police_bouton)
            else:
                progression = police_info.render(session.texte_progression(), True, NOIR)
                prog_rect = progression.get_rect(center=(largeur_f // 2, plateau.rect.bottom + 34))
                fenetre.blit(progression, prog_rect)
        else:
            # Point d'extension prévu pour le futur mode Joueur vs IA
            msg = police_info.render("Mode Joueur vs IA : à implémenter", True, NOIR)
            fenetre.blit(msg, msg.get_rect(center=(largeur_f // 2, plateau.rect.bottom + 34)))

        info = police_info.render("Appuie sur ECHAP pour revenir à la sélection de la grille", True, BLEU)
        info_rect = info.get_rect(center=(largeur_f // 2, hauteur_f - 13))
        fenetre.blit(info, info_rect)

        pygame.display.flip()
        premier_affichage_fait = True
        horloge.tick(60)
