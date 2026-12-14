"""Génère les emails J+2 de la série de bienvenue Pacewell (flow « Pacewell · Bienvenue IA »).

Structure du flow dans Klaviyo :
  Pacewell Signup → Email IA (J+0) → Délai 2 jours → Embranchement « score ≥ 70 » ?
      oui → Email « lead chaud » (conseil personnalisé, sélection premium)
      non → Embranchement « segment contient TRAIL » ?
                oui → Email trail          non → Email route

Lancer : python3 klaviyo/flows/generer_bienvenue.py
Réutilise les briques des newsletters (klaviyo/newsletters/generer.py).
"""
import importlib.util
from pathlib import Path

ICI = Path(__file__).parent
spec = importlib.util.spec_from_file_location("briques", ICI.parent / "newsletters" / "generer.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
C, URL = b.C, b.URL
PRENOM = "{% if person.first_name %}, {{ person.first_name }}{% endif %}"

lead = b.page("Ton accompagnement Pacewell", "Un conseiller Pacewell te prépare une sélection sur mesure pour ton objectif.", "Bienvenue · 2/2",
  "\n".join([
    b.bloc(b.h2("Rien que pour toi") + b.titre(f"Ton objectif mérite un vrai plan{PRENOM}") +
           b.para("Vu ton rythme d'entraînement et ton ambition, on aimerait t'accompagner de plus près. Un conseiller Pacewell, lui-même coureur, peut t'appeler 15 minutes pour comprendre ton objectif et te préparer une sélection d'équipement taillée pour toi.", f"color:{C['gris']}")),
    b.bloc(f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:15px;line-height:1.5">
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']}"><strong>Un appel de 15 minutes</strong><br><span style="color:{C['gris']}">au créneau qui t'arrange, sans engagement</span></td></tr>
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']}"><strong>Une sélection sur mesure</strong><br><span style="color:{C['gris']}">chaussures, textile et nutrition adaptés à ton terrain</span></td></tr>
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']};border-bottom:1px solid {C['filet']}"><strong>Un plan d'entraînement offert</strong><br><span style="color:{C['gris']}">jusqu'à ta course objectif</span></td></tr>
        </table>""", "8px 28px 6px"),
    b.bloc(b.bouton("Réserver mon appel conseil", URL), "20px 28px 30px"),
  ]))

trail = b.page("Tes premiers sentiers avec Pacewell", "3 réflexes pour courir en trail en toute confiance, et notre sélection pour débuter.", "Bienvenue · 2/2",
  "\n".join([
    b.bloc(b.visuel("Les sentiers t'attendent", C["trail"], 170), "0 0 0"),
    b.bloc(b.titre(f"3 réflexes pour tes sorties trail{PRENOM}") +
           b.para("Le trail, c'est d'abord du plaisir. Avec ces trois réflexes, chaque sortie se passe mieux, du premier au dernier kilomètre.", f"color:{C['gris']}"), "24px 28px 4px"),
    b.bloc(b.para("<strong>1. Courir à l'effort, pas à l'allure.</strong> En montée, marcher est une stratégie, pas un échec.") +
           b.para("<strong>2. Regarder trois mètres devant.</strong> Tes pieds suivent ton regard : c'est la clé dans les descentes.") +
           b.para("<strong>3. Partir avec de l'eau.</strong> Même pour une heure : une flasque de 500 ml suffit."), "8px 28px 0"),
    b.filet(),
    b.bloc(b.h2("Pour bien t'équiper") + b.produits([
      ("Chaussure", "Summit 5", "Accroche sûre sur terrain gras.", "159 €", C["trail"]),
      ("Hydratation", "Flasque 500 ml", "Souple, se range une fois vide.", "19 €", C["route"]),
      ("Textile", "Veste Ridge Shell", "Imperméable et légère.", "129 €", C["piste"]),
    ]) + '<div style="height:18px"></div>' + b.bouton("Voir la sélection trail", URL, C["trail"]), "18px 28px 30px"),
  ]))

route = b.page("Ton prochain chrono avec Pacewell", "La séance qui fait progresser tous les coureurs sur route, et notre sélection.", "Bienvenue · 2/2",
  "\n".join([
    b.bloc(b.visuel("Chaque kilomètre compte", C["route"], 170), "0 0 0"),
    b.bloc(b.titre(f"La séance qui fait progresser tout le monde{PRENOM}") +
           b.para("Que tu vises un 10 km ou un marathon, une séance revient dans tous les plans : la sortie au seuil. Voici comment la placer dans ta semaine.", f"color:{C['gris']}"), "24px 28px 4px"),
    b.bloc(f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{C['craie']};border-left:4px solid {C['route']};border-radius:4px">
          <tr><td style="padding:16px 18px;font-size:15px;line-height:1.6"><strong>La séance seuil</strong><br>15 min d'échauffement, puis 3 × 8 min à une allure « confortablement difficile » (tu peux dire quelques mots, pas tenir une conversation), 2 min de trot entre chaque. 10 min de retour au calme.</td></tr>
        </table>""", "10px 28px 6px"),
    b.filet(),
    b.bloc(b.h2("Pour aller plus vite") + b.produits([
      ("Chaussure", "Tempo 3", "Amorti réactif pour les séances.", "149 €", C["route"]),
      ("Montre", "Bracelet cardio", "Pour courir à la bonne intensité.", "59 €", C["encre"]),
      ("Nutrition", "Boisson effort", "Pour les sorties de plus d'une heure.", "18 €", C["piste"]),
    ]) + '<div style="height:18px"></div>' + b.bouton("Voir la sélection route", URL, C["route"]), "18px 28px 30px"),
  ]))

for nom, html in [("bienvenue-j2-lead-chaud.html", lead), ("bienvenue-j2-trail.html", trail), ("bienvenue-j2-route.html", route)]:
    (ICI / nom).write_text(html, encoding="utf-8")
    print(nom, len(html))
