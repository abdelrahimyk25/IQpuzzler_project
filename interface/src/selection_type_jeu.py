"""
selection_type_jeu.py - Écran permettant de choisir entre le mode IA seule et le mode Joueur vs IA.
"""

import pygame
from ui import Bouton

# Couleurs
BLANC = (255, 255, 255)
NOIR = (0, 0, 0)
GRIS_CLAIR = (200, 200, 200)
BLEU = (50, 150, 250)
ORANGE = (220, 120, 20)


def afficher_selection_type_jeu(fenetre):
    horloge = pygame.time.Clock()

    # Polices
    police_titre = pygame.font.Font(None, 48)
    police_bouton = pygame.font.Font(None, 32)
    police_info = pygame.font.Font(None, 24)

    boutons = [
        Bouton("Mode IA seule", 0, 0, 250, 55, GRIS_CLAIR, BLEU),
        Bouton("Joueur vs IA", 0, 0, 250, 55, GRIS_CLAIR, BLEU),
    ]

    message_temporaire = ""

    en_cours = True
    while en_cours:
        # 1. Dimensions actuelles de la fenêtre
        largeur_f = fenetre.get_width()
        hauteur_f = fenetre.get_height()

        # 2. Recalcul des positions centrées pour les 2 boutons
        largeur_b, hauteur_b = 250, 55
        espacement_y = 80

        centre_x = (largeur_f // 2) - (largeur_b // 2)
        y_depart = (hauteur_f // 2) - (espacement_y // 2) - (hauteur_b // 2)

        for i, bouton in enumerate(boutons):
            bouton.rect.x = centre_x
            bouton.rect.y = y_depart + (i * espacement_y)

        # 3. Gestion des événements
        pos_souris = pygame.mouse.get_pos()
        clic_souris = (False, False, False)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quitter"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clic_souris = (True, False, False)

        # 4. Vérification des clics
        for bouton in boutons:
            bouton.verifier_survol(pos_souris)

            if bouton.a_ete_clique(pos_souris, clic_souris):
                if bouton.texte == "Mode IA seule":
                    return ("selection_mode", "ia_seule")
                elif bouton.texte == "Joueur vs IA":
                    # Prévu pour la suite du projet (mode tour par tour Joueur contre IA)
                    message_temporaire = "Le mode Joueur vs IA sera disponible prochainement !"

        # 5. Affichage dynamique
        fenetre.fill(BLANC)

        titre = police_titre.render("Type de Partie", True, NOIR)
        titre_rect = titre.get_rect(center=(largeur_f // 2, int(hauteur_f * 0.15)))
        fenetre.blit(titre, titre_rect)

        for bouton in boutons:
            bouton.dessiner(fenetre, police_bouton)

        if message_temporaire:
            msg = police_info.render(message_temporaire, True, ORANGE)
            msg_rect = msg.get_rect(center=(largeur_f // 2, int(hauteur_f * 0.74)))
            fenetre.blit(msg, msg_rect)

        info = police_info.render("Appuie sur ECHAP pour revenir au menu", True, BLEU)
        info_rect = info.get_rect(center=(largeur_f // 2, int(hauteur_f * 0.85)))
        fenetre.blit(info, info_rect)

        pygame.display.flip()
        horloge.tick(60)
