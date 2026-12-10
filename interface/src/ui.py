"""
ui.py - Composants graphiques Pygame de l'interface (boutons, images et billes).
"""

from pathlib import Path
import pygame

NOIR = (0, 0, 0)
DOSSIER_ASSETS = Path(__file__).resolve().parent / "assets"


def resoudre_chemin_asset(chemin):
    """
    Retourne un chemin valide vers un fichier du dossier assets/,
    quel que soit le dossier depuis lequel le programme est lancé.
    """
    chemin_obj = Path(chemin)
    if chemin_obj.is_file():
        return str(chemin_obj)
    return str(DOSSIER_ASSETS / chemin_obj.name)


class Bouton:
    """Bouton rectangulaire avec texte et changement de couleur au survol."""

    def __init__(self, texte, x, y, largeur, hauteur, couleur_base, couleur_survol):
        self.texte = texte
        self.rect = pygame.Rect(x, y, largeur, hauteur)
        self.couleur_base = couleur_base
        self.couleur_survol = couleur_survol
        self.est_survole = False

    def dessiner(self, surface, police):
        couleur = self.couleur_survol if self.est_survole else self.couleur_base
        pygame.draw.rect(surface, couleur, self.rect, border_radius=10)

        texte_surface = police.render(self.texte, True, NOIR)
        texte_rect = texte_surface.get_rect(center=self.rect.center)
        surface.blit(texte_surface, texte_rect)

    def verifier_survol(self, pos_souris):
        self.est_survole = self.rect.collidepoint(pos_souris)

    def a_ete_clique(self, pos_souris, clic_souris):
        return self.est_survole and clic_souris[0]


class Bouton_image:
    """Bouton illustré par une image (utilisé pour les miniatures des 188 défis)."""

    def __init__(
        self,
        texte,
        x,
        y,
        largeur,
        hauteur,
        chemin_img_base,
        chemin_img_survol=None,
    ):
        self.texte = texte
        self.rect = pygame.Rect(x, y, largeur, hauteur)
        self.est_survole = False

        # Chargement et redimensionnement de l'image de base
        vrai_chemin_base = resoudre_chemin_asset(chemin_img_base)
        img_base = pygame.image.load(vrai_chemin_base).convert_alpha()
        self.image_base = pygame.transform.scale(img_base, (largeur, hauteur))

        # Chargement de l'image au survol (optionnel)
        if chemin_img_survol:
            vrai_chemin_survol = resoudre_chemin_asset(chemin_img_survol)
            img_survol = pygame.image.load(vrai_chemin_survol).convert_alpha()
            self.image_survol = pygame.transform.scale(img_survol, (largeur, hauteur))
        else:
            self.image_survol = self.image_base

    def dessiner(self, surface, police):
        image_active = self.image_survol if self.est_survole else self.image_base
        surface.blit(image_active, self.rect)

        # Petit cadre bleu au survol pour bien repérer la grille pointée par la souris
        if self.est_survole:
            pygame.draw.rect(surface, (50, 150, 250), self.rect, width=3, border_radius=6)

    def verifier_survol(self, pos_souris):
        self.est_survole = self.rect.collidepoint(pos_souris)

    def a_ete_clique(self, pos_souris, clic_souris):
        return self.est_survole and clic_souris[0]


class Image:
    """Image redimensionnée (utilisée pour le fond des plateaux 2D et 3D)."""

    def __init__(self, x, y, largeur, hauteur, chemin_img_base):
        self.rect = pygame.Rect(x, y, largeur, hauteur)

        vrai_chemin = resoudre_chemin_asset(chemin_img_base)
        img_base = pygame.image.load(vrai_chemin).convert_alpha()
        self.image_vierge = pygame.transform.scale(img_base, (largeur, hauteur))
        self.image_base = self.image_vierge.copy()

    def reinitialiser(self):
        """Remet l'image du plateau à vierge avant de redessiner les billes actuelles."""
        self.image_base = self.image_vierge.copy()

    def dessiner(self, surface):
        surface.blit(self.image_base, self.rect)


class Boule:
    """Bille colorée dessinée sur la surface du plateau."""

    def __init__(self, x, y, couleur, rayon=15):
        self.x = x
        self.y = y
        self.couleur = couleur
        self.rayon = rayon

    def dessiner(self, surface):
        pygame.draw.circle(surface, self.couleur, (self.x, self.y), self.rayon)
