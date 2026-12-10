"""
jeu_2d_orthogonal.py - Affichage du plateau 2D orthogonal (5x11) et animation de la résolution IA.
"""

import pygame

from controleur_ia import SessionResolutionIA, dessiner_encadre_metriques
from ui import Image, Boule, Bouton

# Couleurs de l'interface
BLANC = (255, 255, 255)
NOIR = (0, 0, 0)
GRIS_CLAIR = (200, 200, 200)
BLEU = (50, 150, 250)

# Coordonnées en pixels (sur l'image du plateau 594x281) des colonnes 0..10 et lignes 0..4
COORD_X = {
    0: 40,
    1: 93,
    2: 145,
    3: 197,
    4: 249,
    5: 301,
    6: 354,
    7: 406,
    8: 458,
    9: 510,
    10: 563,
}

COORD_Y = {
    0: 34,
    1: 87,
    2: 140,
    3: 192,
    4: 245,
}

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


def redessiner_grille_orthogonale(plateau, grille):
    """Réinitialise l'image du plateau puis dessine toutes les billes présentes dans la grille 5x11."""
    plateau.reinitialiser()
    for ligne in range(5):
        for colonne in range(11):
            lettre = grille[ligne][colonne]
            if lettre is not None:
                coord_x = COORD_X[colonne]
                coord_y = COORD_Y[ligne]
                couleur = COULEURS_PIECES[lettre]
                boule = Boule(coord_x, coord_y, couleur, 25)
                boule.dessiner(plateau.image_base)


def afficher_plateau_2d_orthogonal(
    fenetre,
    id_defi=1,
    mode_partie="ia_seule",
    etat_retour="difficulte_2d_orthogonal",
):
    horloge = pygame.time.Clock()

    # Polices
    police_titre = pygame.font.Font(None, 42)
    police_bouton = pygame.font.Font(None, 28)
    police_info = pygame.font.Font(None, 22)

    # Fond du plateau
    plateau = Image(0, 0, 594, 281, "plateau_2d_orthogonal.png")

    # Session de résolution IA et affichage initial de l'énoncé
    session = SessionResolutionIA(id_defi)
    redessiner_grille_orthogonale(plateau, session.grille_actuelle)

    # Boutons affichés une fois la résolution terminée
    bouton_rejouer = Bouton("Rejouer", 0, 0, 170, 42, GRIS_CLAIR, BLEU)
    bouton_menu = Bouton("Retour au menu", 0, 0, 210, 42, GRIS_CLAIR, BLEU)

    premier_affichage_fait = False

    en_cours = True
    while en_cours:
        largeur_f = fenetre.get_width()
        hauteur_f = fenetre.get_height()

        # Positionnement du plateau légèrement au-dessus du centre pour laisser la place aux métriques
        y_plateau = max(195, (hauteur_f - 170) // 2)
        plateau.rect.center = (largeur_f // 2, y_plateau)

        # Lancement du calcul instantané juste après le premier rendu de l'énoncé
        if mode_partie == "ia_seule" and premier_affichage_fait and not session.calcul_termine:
            pygame.event.pump()
            session.lancer_calcul_instantane(pygame.time.get_ticks())

        # Avancement pas à pas de l'animation IA
        if mode_partie == "ia_seule" and session.mettre_a_jour(pygame.time.get_ticks()):
            redessiner_grille_orthogonale(plateau, session.grille_actuelle)

        # Positionnement de l'encadré de métriques et des boutons de fin
        largeur_cadre = min(594, largeur_f - 40)
        rect_metriques = pygame.Rect(0, 0, largeur_cadre, 70)
        rect_metriques.midtop = (largeur_f // 2, plateau.rect.bottom + 14)

        espacement_boutons = 20
        largeur_totale_boutons = bouton_rejouer.rect.width + espacement_boutons + bouton_menu.rect.width
        x_boutons = (largeur_f - largeur_totale_boutons) // 2
        y_boutons = rect_metriques.bottom + 12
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
                redessiner_grille_orthogonale(plateau, session.grille_actuelle)
            elif bouton_menu.a_ete_clique(pos_souris, clic_souris):
                return "menu"

        # Affichage
        fenetre.fill(BLANC)

        texte_titre = f"Défi #{session.id_defi} — {session.difficulte} (2D Orthogonal)"
        titre = police_titre.render(texte_titre, True, NOIR)
        titre_rect = titre.get_rect(center=(largeur_f // 2, 28))
        fenetre.blit(titre, titre_rect)

        plateau.dessiner(fenetre)

        if mode_partie == "ia_seule":
            if session.animation_terminee:
                dessiner_encadre_metriques(fenetre, rect_metriques, session.metriques, vertical=False)
                bouton_rejouer.dessiner(fenetre, police_bouton)
                bouton_menu.dessiner(fenetre, police_bouton)
            else:
                progression = police_info.render(session.texte_progression(), True, NOIR)
                prog_rect = progression.get_rect(center=(largeur_f // 2, plateau.rect.bottom + 36))
                fenetre.blit(progression, prog_rect)
        else:
            # Point d'extension prévu pour le futur mode Joueur vs IA
            msg = police_info.render("Mode Joueur vs IA : à implémenter", True, NOIR)
            fenetre.blit(msg, msg.get_rect(center=(largeur_f // 2, plateau.rect.bottom + 36)))

        info = police_info.render("Appuie sur ECHAP pour revenir à la sélection de la grille", True, BLEU)
        info_rect = info.get_rect(center=(largeur_f // 2, hauteur_f - 16))
        fenetre.blit(info, info_rect)

        pygame.display.flip()
        premier_affichage_fait = True
        horloge.tick(60)
