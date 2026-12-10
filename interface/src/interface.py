"""
interface.py - Point d'entrée de l'interface graphique Pygame (machine à états).
"""

from pathlib import Path
import sys

# Configuration automatique des chemins d'import (interface/src et racine du projet)
DOSSIER_SRC = Path(__file__).resolve().parent
RACINE_PROJET = DOSSIER_SRC.parent.parent
for chemin in (str(DOSSIER_SRC), str(RACINE_PROJET)):
    if chemin not in sys.path:
        sys.path.insert(0, chemin)

import pygame

# Protection globale contre un bug interne connu de Pygame 2.6.1 sous Windows
# (KeyError: 0 / SystemError dans pygame.event.get() lié aux événements matériels SDL)
_pygame_event_get_original = pygame.event.get


def _pygame_event_get_securise(*args, **kwargs):
    try:
        return _pygame_event_get_original(*args, **kwargs)
    except (KeyError, SystemError):
        try:
            pygame.event.clear()
        except Exception:
            pass
        return []


pygame.event.get = _pygame_event_get_securise

from menu_principal import afficher_menu_principal
from selection_type_jeu import afficher_selection_type_jeu
from selection_mode import afficher_selection_mode

from modes.mode_2d_orthogonal.difficulte.difficulte_2d_orthogonal import afficher_difficulte_2d_orthogonal
from modes.mode_2d_diagonal.difficulte.difficulte_2d_diagonal import afficher_difficulte_2d_diagonal
from modes.mode_3d_pyramidal.difficulte.difficulte_3d_pyramidal import afficher_difficulte_3d_pyramidal

from modes.mode_2d_orthogonal.grilles.starter_orthogonal import afficher_grilles_starter_2d_orthogonal
from modes.mode_2d_orthogonal.grilles.junior_orthogonal import afficher_grilles_junior_2d_orthogonal
from modes.mode_2d_orthogonal.grilles.expert_orthogonal import afficher_grilles_expert_2d_orthogonal
from modes.mode_2d_orthogonal.grilles.master_orthogonal import afficher_grilles_master_2d_orthogonal
from modes.mode_2d_orthogonal.grilles.wizard_orthogonal import afficher_grilles_wizard_2d_orthogonal

from modes.mode_3d_pyramidal.grilles.starter_pyramidal import afficher_grilles_starter_3d_pyramidal
from modes.mode_3d_pyramidal.grilles.junior_pyramidal import afficher_grilles_junior_3d_pyramidal
from modes.mode_3d_pyramidal.grilles.expert_pyramidal import afficher_grilles_expert_3d_pyramidal
from modes.mode_3d_pyramidal.grilles.master_pyramidal import afficher_grilles_master_3d_pyramidal
from modes.mode_3d_pyramidal.grilles.wizard_pyramidal import afficher_grilles_wizard_3d_pyramidal

from modes.mode_2d_diagonal.grilles.starter_diagonal import afficher_grilles_starter_2d_diagonal
from modes.mode_2d_diagonal.grilles.junior_diagonal import afficher_grilles_junior_2d_diagonal
from modes.mode_2d_diagonal.grilles.expert_diagonal import afficher_grilles_expert_2d_diagonal
from modes.mode_2d_diagonal.grilles.master_diagonal import afficher_grilles_master_2d_diagonal
from modes.mode_2d_diagonal.grilles.wizard_diagonal import afficher_grilles_wizard_2d_diagonal

from modes.mode_2d_orthogonal.jeu_2d_orthogonal import afficher_plateau_2d_orthogonal
from modes.mode_2d_diagonal.jeu_2d_diagonal import afficher_plateau_2d_diagonal
from modes.mode_3d_pyramidal.jeu_3d_pyramidal import afficher_plateau_3d_pyramidal


def lancer_interface():
    # 1. Initialisation ciblée (affichage + polices uniquement, sans joystick ni audio,
    #    pour éviter les événements matériels fantômes de Pygame 2.6.1 au démarrage)
    pygame.display.init()
    pygame.font.init()
    largeur, hauteur = 800, 600
    fenetre = pygame.display.set_mode((largeur, hauteur), pygame.RESIZABLE)
    pygame.display.set_caption("IQ PUZZLER PRO XXL")
    pygame.event.clear()

    # 2. État initial et contexte de la partie sélectionnée
    etat_actuel = "menu"
    mode_partie = "ia_seule"          # "ia_seule" ou "joueur_vs_ia" (prévu pour la suite)
    id_defi_actuel = 1
    dernier_ecran_grilles = "starter_orthogonal"

    # Table de correspondance pour éviter une longue chaîne de elif sur les écrans de menus/grilles
    ecrans_navigation = {
        "menu": afficher_menu_principal,
        "selection_type_jeu": afficher_selection_type_jeu,
        "selection_mode": afficher_selection_mode,
        "difficulte_2d_orthogonal": afficher_difficulte_2d_orthogonal,
        "difficulte_2d_diagonal": afficher_difficulte_2d_diagonal,
        "difficulte_3d_pyramidal": afficher_difficulte_3d_pyramidal,
        "starter_orthogonal": afficher_grilles_starter_2d_orthogonal,
        "junior_orthogonal": afficher_grilles_junior_2d_orthogonal,
        "expert_orthogonal": afficher_grilles_expert_2d_orthogonal,
        "master_orthogonal": afficher_grilles_master_2d_orthogonal,
        "wizard_orthogonal": afficher_grilles_wizard_2d_orthogonal,
        "starter_diagonal": afficher_grilles_starter_2d_diagonal,
        "junior_diagonal": afficher_grilles_junior_2d_diagonal,
        "expert_diagonal": afficher_grilles_expert_2d_diagonal,
        "master_diagonal": afficher_grilles_master_2d_diagonal,
        "wizard_diagonal": afficher_grilles_wizard_2d_diagonal,
        "starter_pyramidal": afficher_grilles_starter_3d_pyramidal,
        "junior_pyramidal": afficher_grilles_junior_3d_pyramidal,
        "expert_pyramidal": afficher_grilles_expert_3d_pyramidal,
        "master_pyramidal": afficher_grilles_master_3d_pyramidal,
        "wizard_pyramidal": afficher_grilles_wizard_3d_pyramidal,
    }

    # 3. Boucle centrale d'orchestration
    while etat_actuel != "quitter":
        if etat_actuel in ecrans_navigation:
            resultat = ecrans_navigation[etat_actuel](fenetre)

            # Certains écrans renvoient un tuple :
            # - selection_type_jeu -> ("selection_mode", "ia_seule")
            # - écrans grilles     -> ("jeu_...", id_defi)
            if isinstance(resultat, tuple):
                prochain_etat, valeur = resultat
                if etat_actuel == "selection_type_jeu":
                    mode_partie = valeur
                else:
                    dernier_ecran_grilles = etat_actuel
                    id_defi_actuel = int(valeur)
                etat_actuel = prochain_etat
            else:
                etat_actuel = resultat

        elif etat_actuel == "jeu_2d_orthogonal":
            etat_actuel = afficher_plateau_2d_orthogonal(
                fenetre,
                id_defi=id_defi_actuel,
                mode_partie=mode_partie,
                etat_retour=dernier_ecran_grilles,
            )

        elif etat_actuel == "jeu_2d_diagonal":
            etat_actuel = afficher_plateau_2d_diagonal(
                fenetre,
                id_defi=id_defi_actuel,
                mode_partie=mode_partie,
                etat_retour=dernier_ecran_grilles,
            )

        elif etat_actuel == "jeu_3d_pyramidal":
            etat_actuel = afficher_plateau_3d_pyramidal(
                fenetre,
                id_defi=id_defi_actuel,
                mode_partie=mode_partie,
                etat_retour=dernier_ecran_grilles,
            )

        else:
            etat_actuel = "menu"

    # 4. Nettoyage de fin
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    lancer_interface()
