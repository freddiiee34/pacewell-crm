"""Prépare le compte Klaviyo pour Pacewell, en une commande.

Crée (seulement s'ils n'existent pas déjà) :
- une liste par segment ;
- le modèle d'email « Pacewell · Bienvenue IA » (klaviyo/bienvenue.html), utilisé par le flow
  déclenché par l'événement « Pacewell Signup ».
Puis affiche les ID des listes, à recopier dans config.klaviyo.listes (nœud « Configuration »).

Contrairement à Brevo, pas d'attributs à créer : Klaviyo accepte toute propriété de profil.

Usage (aucune bibliothèque à installer) :
    Windows :  set KLAVIYO_API_KEY=pk_...   puis   python scripts\\setup_klaviyo.py
    Mac/Linux: KLAVIYO_API_KEY=pk_... python3 scripts/setup_klaviyo.py
Ajoute --simulation pour voir ce qui serait créé sans rien modifier.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = os.getenv("KLAVIYO_API_URL", "https://a.klaviyo.com/api")
REVISION = "2026-10-15"
MODELE = "Pacewell · Bienvenue IA"
FICHIER_MODELE = Path(__file__).resolve().parents[1] / "klaviyo" / "bienvenue.html"
LISTES = {
    "ROUTE_DEBUTANT": "Pacewell · Route · Débuter",
    "ROUTE_PERF": "Pacewell · Route · Performance",
    "TRAIL_DECOUVERTE": "Pacewell · Trail · Découverte",
    "TRAIL_ENDURANCE": "Pacewell · Trail · Endurance et ultra",
    "A_QUALIFIER": "Pacewell · À qualifier",
}


class ErreurKlaviyo(Exception):
    pass


def appel(cle: str, methode: str, chemin: str, corps: dict | None = None) -> dict:
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(API + chemin, data=donnees, method=methode, headers={
        "Authorization": f"Klaviyo-API-Key {cle}", "revision": REVISION,
        "accept": "application/vnd.api+json", "content-type": "application/vnd.api+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as rep:
            brut = rep.read()
            return json.loads(brut) if brut else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        if e.code in (401, 403):
            raise ErreurKlaviyo(f"Clé refusée par Klaviyo ({e.code}) : vérifie KLAVIYO_API_KEY et ses accès.") from e
        raise ErreurKlaviyo(f"{methode} {chemin} → {e.code} : {detail}") from e


def chercher(cle: str, ressource: str, nom: str) -> str | None:
    filtre = urllib.parse.quote(f'equals(name,"{nom}")')
    resultats = appel(cle, "GET", f"/{ressource}?filter={filtre}").get("data") or []
    return resultats[0]["id"] if resultats else None


def preparer(cle: str, simulation: bool = False, afficher=print) -> dict:
    ids = {}
    for segment, nom in LISTES.items():
        existant = chercher(cle, "lists", nom)
        if existant:
            ids[segment] = existant
            afficher(f"  = liste « {nom} » (déjà là)")
        else:
            afficher(f"  + liste « {nom} »")
            ids[segment] = "" if simulation else appel(cle, "POST", "/lists", {
                "data": {"type": "list", "attributes": {"name": nom}}})["data"]["id"]

    id_modele = chercher(cle, "templates", MODELE)
    if id_modele:
        afficher(f"  = modèle « {MODELE} » (déjà là)")
    else:
        afficher(f"  + modèle « {MODELE} »")
        if not simulation:
            id_modele = appel(cle, "POST", "/templates", {"data": {"type": "template", "attributes": {
                "name": MODELE, "editor_type": "CODE", "html": FICHIER_MODELE.read_text(encoding="utf-8")}}})["data"]["id"]
    return {"listes": ids, "modele": id_modele}


def main() -> int:
    cle = os.getenv("KLAVIYO_API_KEY", "").strip()
    if not cle:
        print("Renseigne d'abord KLAVIYO_API_KEY (clé privée, commence par pk_).", file=sys.stderr)
        return 1
    simulation = "--simulation" in sys.argv
    print("Simulation : rien ne sera créé.\n" if simulation else "Préparation de Klaviyo…\n")
    try:
        r = preparer(cle, simulation)
    except ErreurKlaviyo as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    print("\nÀ coller dans le nœud « Configuration » (config.klaviyo.listes) :")
    print(json.dumps(r["listes"], indent=2))
    print(f"\nModèle de bienvenue : {r['modele'] or '(simulation)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
