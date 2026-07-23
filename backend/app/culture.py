"""
Suggestion (indicative, non contraignante) du stade cultural en fonction
du nombre de jours écoulés depuis la plantation. Le changement réel de
stade reste une confirmation humaine -- voir routes_admin.changer_stade.

Repères calés sur un cycle complet de ~108 jours (variété Sahel 108,
cohérent avec le document d'analyse des besoins du projet) :
- Tallage     : 0  à 25 jours après plantation -- installation, besoin en eau modéré
- Montaison   : 26 à 55 jours -- élongation des tiges, besoin croissant
- Floraison   : 56 à 80 jours -- stade le plus sensible au stress hydrique
- Maturation  : 81 à 108 jours -- drainage progressif avant récolte, besoin en baisse
"""

from datetime import date

SEUILS_JOURS = {
    "tallage": (0, 25),
    "montaison": (26, 55),
    "floraison": (56, 80),
    "maturation": (81, 108),
}

ORDRE_STADES = ["tallage", "montaison", "floraison", "maturation"]

# Humidité du sol cible par défaut (%) selon le stade -- valeurs de départ
# pré-remplies à la création d'une parcelle, ajustables manuellement ensuite.
HUMIDITE_CIBLE_PAR_STADE = {
    "tallage": 55,
    "montaison": 60,
    "floraison": 70,
    "maturation": 40,
}


def jours_depuis_plantation(date_plantation: date) -> int | None:
    if date_plantation is None:
        return None
    return (date.today() - date_plantation).days


def suggerer_stade(date_plantation: date) -> str | None:
    jours = jours_depuis_plantation(date_plantation)
    if jours is None:
        return None
    for stade, (mini, maxi) in SEUILS_JOURS.items():
        if mini <= jours <= maxi:
            return stade
    return "maturation" if jours > 108 else "tallage"


def annoter_parcelle(parcelle):
    """Enrichit l'objet (en mémoire seulement) avec la suggestion de stade -- pas stocké en base."""
    parcelle.stade_suggere = suggerer_stade(parcelle.date_plantation)
    parcelle.jours_depuis_plantation = jours_depuis_plantation(parcelle.date_plantation)
    return parcelle
