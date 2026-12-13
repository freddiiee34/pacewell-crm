"""Génère les newsletters types Pacewell pour Klaviyo (HTML en tableaux, styles en ligne).

Lancer : python3 klaviyo/newsletters/generer.py
Chaque fichier s'importe dans Klaviyo : Contenu > Modèles > Créer > Importer un modèle d'e-mail.
Les balises {{ ... }} et {% ... %} sont le langage de modèles de Klaviyo (variables et conditions).
"""
from pathlib import Path

ICI = Path(__file__).parent
C = {"encre": "#10213a", "craie": "#e8ebee", "piste": "#ff5a1f", "gris": "#5b6676", "filet": "#dde1e6",
     "trail": "#2f5d46", "route": "#1f4fd1"}
POLICE = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def page(titre, preheader, etiquette, corps):
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{titre}</title></head>
<body style="margin:0;padding:0;background:{C['craie']}">
<div style="display:none;max-height:0;overflow:hidden">{preheader}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{C['craie']}">
  <tr><td align="center" style="padding:28px 12px">
    <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;background:#ffffff;border-radius:6px;overflow:hidden;font-family:{POLICE};color:{C['encre']}">
      <tr><td style="background:{C['encre']};padding:18px 28px">
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
          <td style="font-size:18px;font-weight:800;color:#ffffff;letter-spacing:-0.3px">pacewell</td>
          <td align="right" style="font-size:12px;color:#aab4c3;letter-spacing:.06em;text-transform:uppercase">{etiquette}</td>
        </tr></table>
      </td></tr>
{corps}
      <tr><td style="padding:22px 28px;background:#f4f6f8;font-size:12px;line-height:1.6;color:{C['gris']}">
        Tu reçois cet email parce que tu t'es inscrit{{% if person.first_name %}}, {{{{ person.first_name }}}}{{% endif %}}, sur pacewell.simondelrue.fr.<br>
        Pacewell est une marque fictive : cet email fait partie d'une démonstration de Simon Delrue, développeur web &amp; IA.<br>
        <a href="{{% unsubscribe_link %}}" style="color:{C['gris']}">Se désinscrire</a> · <a href="{{% manage_preferences_link %}}" style="color:{C['gris']}">Gérer mes préférences</a>
      </td></tr>
    </table>
  </td></tr>
</table>
</body></html>
"""


def bloc(html, padding="26px 28px 6px"):
    return f'      <tr><td style="padding:{padding}">{html}</td></tr>'


def titre(t, taille=26):
    return f'<h1 style="margin:0 0 12px;font-size:{taille}px;line-height:1.2;letter-spacing:-0.4px">{t}</h1>'


def h2(t):
    return f'<p style="margin:0 0 10px;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:{C["piste"]}">{t}</p>'


def para(t, style=""):
    return f'<p style="margin:0 0 14px;font-size:16px;line-height:1.6;{style}">{t}</p>'


def bouton(libelle, lien, couleur=None):
    couleur = couleur or C["piste"]
    return f"""<table role="presentation" cellpadding="0" cellspacing="0"><tr>
          <td style="background:{couleur};border-radius:4px"><a href="{lien}" style="display:inline-block;padding:13px 22px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none">{libelle}</a></td>
        </tr></table>"""


def visuel(texte, fond, hauteur=180):
    # Visuel typographique (pas d'image externe) : à remplacer par une vraie photo dans Klaviyo.
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
          <td height="{hauteur}" align="center" valign="middle" style="background:{fond};border-radius:4px;font-size:30px;font-weight:800;color:#ffffff;letter-spacing:-0.5px;padding:0 20px">{texte}</td>
        </tr></table>"""


def produits(liste):
    cellules = "".join(f"""
          <td width="33%" valign="top" style="padding:0 6px">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
              <tr><td height="110" align="center" valign="middle" style="background:{fond};border-radius:4px;font-size:13px;font-weight:700;color:#ffffff">{cat}</td></tr>
              <tr><td style="padding:10px 2px 0;font-size:14px;font-weight:700">{nom}</td></tr>
              <tr><td style="padding:2px 2px 0;font-size:13px;color:{C['gris']}">{desc}</td></tr>
              <tr><td style="padding:8px 2px 0;font-size:14px;font-weight:700;color:{C['piste']}">{prix}</td></tr>
            </table>
          </td>""" for cat, nom, desc, prix, fond in liste)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 -6px"><tr>{cellules}\n        </tr></table>'


def filet():
    return f'      <tr><td style="padding:18px 28px 4px"><div style="border-top:1px solid {C["filet"]}"></div></td></tr>'


URL = "https://pacewell.simondelrue.fr"
SEG = "person|lookup:'segment'"

# --- 1. Newsletter mensuelle « Le Dossard », personnalisée par segment -------------------------
conseil = f"""{{% if {SEG} == 'TRAIL_ENDURANCE' %}}{para("<strong>Pour ton ultra :</strong> cette semaine, une sortie longue de 3 h en terrain vallonné, en mangeant toutes les 45 minutes. Ton estomac s'entraîne aussi.")}
{{% elif {SEG} == 'TRAIL_DECOUVERTE' %}}{para("<strong>Pour tes sentiers :</strong> choisis une boucle de 8 à 10 km avec un peu de dénivelé, et marche sans complexe dans les montées raides.")}
{{% elif {SEG} == 'ROUTE_PERF' %}}{para("<strong>Pour ton chrono :</strong> 6 × 1 000 m à allure semi, 2 minutes de récupération. Une séance clé à placer en milieu de semaine.")}
{{% else %}}{para("<strong>Pour bien démarrer :</strong> trois sorties de 30 minutes cette semaine, en alternant 4 minutes de course et 1 minute de marche.")}
{{% endif %}}"""
n1 = page("Le Dossard · décembre", "Ton plan d'entraînement du mois, nos coups de cœur et la course à ne pas manquer.", "Le Dossard · n°12",
  "\n".join([
    bloc(titre("Salut{% if person.first_name %} {{ person.first_name }}{% endif %}, voici ton Dossard de décembre") +
         para("Décembre, c'est le mois où l'on pose les bases de la saison. Au programme : une séance taillée pour ton profil, trois équipements testés par l'équipe et une course pour finir l'année en beauté.", f"color:{C['gris']}")),
    bloc(visuel("Hiver = saison de fond", C["encre"]), "8px 28px 6px"),
    bloc(h2("Ta séance du mois") + conseil, "22px 28px 6px"),
    filet(),
    bloc(h2("Testé par l'équipe") + produits([
      ("Trail", "Veste Ridge Shell", "Imperméable, 210 g, se range dans sa poche.", "129 €", C["trail"]),
      ("Route", "Chaussure Tempo 3", "Amorti réactif pour les sorties rapides.", "149 €", C["route"]),
      ("Nutrition", "Gel Endurance x12", "Glucides 2:1, goût agrumes.", "24 €", C["piste"]),
    ]) + '<div style="height:18px"></div>' + bouton("Voir la sélection d'hiver", URL), "18px 28px 10px"),
    filet(),
    bloc(h2("La course du mois") + para("<strong>La Pacewell de Noël, 20 décembre.</strong> 12, 24 ou 42 km sur les sentiers des Flandres, entre coureurs de la communauté. Ambiance de fin d'année et vin chaud à l'arrivée.") +
         bouton("Découvrir la course", URL, C["encre"]), "18px 28px 28px"),
  ]))

# --- 2. Lancement produit ----------------------------------------------------------------------
n2 = page("Nouveau : Summit 5", "La chaussure de trail qui tient de 20 à 100 km. Disponible dès aujourd'hui.", "Nouveauté",
  "\n".join([
    bloc(visuel("SUMMIT 5", C["trail"], 220), "0 0 0"),
    bloc(titre("La Summit 5 est arrivée", 30) +
         para("Conçue avec des traileurs du Nord, testée sur 2 000 km de sentiers boueux. Une chaussure pensée pour les longues distances, sans sacrifier la vivacité sur les sentiers techniques.", f"color:{C['gris']}"), "26px 28px 4px"),
    bloc(f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:15px">
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']}"><strong>Accroche</strong></td><td align="right" style="padding:10px 0;border-top:1px solid {C['filet']};color:{C['gris']}">crampons de 5 mm, gomme collante</td></tr>
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']}"><strong>Amorti</strong></td><td align="right" style="padding:10px 0;border-top:1px solid {C['filet']};color:{C['gris']}">mousse double densité</td></tr>
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']}"><strong>Poids</strong></td><td align="right" style="padding:10px 0;border-top:1px solid {C['filet']};color:{C['gris']}">285 g en 42</td></tr>
          <tr><td style="padding:10px 0;border-top:1px solid {C['filet']};border-bottom:1px solid {C['filet']}"><strong>Drop</strong></td><td align="right" style="padding:10px 0;border-top:1px solid {C['filet']};border-bottom:1px solid {C['filet']};color:{C['gris']}">6 mm</td></tr>
        </table>""", "10px 28px 6px"),
    bloc(f"""{{% if {SEG} == 'TRAIL_ENDURANCE' or {SEG} == 'TRAIL_DECOUVERTE' %}}{para("Tu cours sur les sentiers : c'est exactement pour toi qu'on l'a dessinée.", "font-weight:700")}
{{% else %}}{para("Tu cours surtout sur route ? La Summit 5 est la porte d'entrée idéale vers tes premiers sentiers.", "font-weight:700")}
{{% endif %}}""" + bouton("Découvrir la Summit 5 · 159 €", URL), "16px 28px 30px"),
  ]))

# --- 3. Contenu éditorial : guide ---------------------------------------------------------------
etapes = [("1", "Choisir sa distance", "Un premier ultra se prépare sur 6 à 9 mois, après au moins un marathon ou un trail de 40 km."),
          ("2", "Construire le volume", "Augmente ton kilométrage de 10 % par semaine au maximum, avec une semaine plus légère toutes les quatre."),
          ("3", "Travailler le dénivelé", "Une séance de côtes par semaine, et des sorties longues sur le relief de ta course."),
          ("4", "Tester ton matériel", "Chaussures, sac, frontale, nutrition : rien de nouveau le jour J.")]
lignes = "".join(f"""
          <tr>
            <td width="44" valign="top" style="padding:12px 0"><span style="display:inline-block;width:30px;height:30px;line-height:30px;text-align:center;border-radius:99px;background:{C['craie']};font-weight:800;font-size:14px">{n}</span></td>
            <td valign="top" style="padding:12px 0;border-bottom:1px solid {C['filet']}"><strong style="font-size:16px">{t}</strong><br><span style="font-size:15px;line-height:1.55;color:{C['gris']}">{d}</span></td>
          </tr>""" for n, t, d in etapes)
n3 = page("Guide : ton premier ultra", "Les 4 étapes pour préparer sereinement ton premier ultra-trail.", "Guide",
  "\n".join([
    bloc(h2("Guide Pacewell") + titre("Préparer son premier ultra en 4 étapes", 28) +
         para("Passer la barre des 50 km, c'est surtout une question de patience. Voici la méthode qu'on conseille à nos clients, testée sur des dizaines de premiers ultras.", f"color:{C['gris']}")),
    bloc(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{lignes}\n        </table>', "6px 28px 6px"),
    bloc(f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{C['craie']};border-left:4px solid {C['piste']};border-radius:4px">
          <tr><td style="padding:16px 18px;font-size:15px;line-height:1.55"><strong>Le conseil de l'équipe</strong><br>Le jour J, pars plus lentement que tu ne le crois nécessaire. Les ultras se gagnent dans la deuxième moitié.</td></tr>
        </table>""", "18px 28px 6px"),
    bloc(bouton("Télécharger le plan de 24 semaines", URL), "18px 28px 30px"),
  ]))

for nom, html in [("01-le-dossard-mensuel.html", n1), ("02-lancement-produit.html", n2), ("03-guide-premier-ultra.html", n3)]:
    (ICI / nom).write_text(html, encoding="utf-8")
    print(nom, len(html))
