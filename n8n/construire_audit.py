"""Assemble le workflow n8n « Audit de compte Klaviyo » à partir de klaviyo/audit/.

Lancer : python3 n8n/construire_audit.py
Produit : n8n/klaviyo-audit.json

- GET  /webhook/audit-klaviyo : renvoie la page (klaviyo/audit/page.html)
- POST /webhook/audit-klaviyo : lit le compte Klaviyo, l'analyse, demande un plan d'action à Claude
"""

import json
import uuid
from pathlib import Path

ICI = Path(__file__).parent
AUDIT = ICI.parent / "klaviyo" / "audit"
CRED_KLAVIYO = {"httpHeaderAuth": {"id": "", "name": "Klaviyo API"}}
CRED_CLAUDE = {"httpHeaderAuth": {"id": "", "name": "Claude API"}}
CONF = "$('Configuration').first().json.config"
CHEMIN = "audit-klaviyo"

noeuds, liens = [], []


def ident(nom):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"pacewell/audit/{nom}"))


def noeud(nom, type_, version, x, y, parametres, **extra):
    noeuds.append({"id": ident(nom), "name": nom, "type": type_, "typeVersion": version,
                   "position": [x, y], "parameters": parametres, **extra})
    return nom


def code(nom, fichier, x, y):
    return noeud(nom, "n8n-nodes-base.code", 2, x, y, {
        "mode": "runOnceForAllItems", "jsCode": (AUDIT / fichier).read_text(encoding="utf-8")})


def klaviyo(nom, methode, chemin, x, y, corps=None, cle_client=False):
    """Appel Klaviyo : en-tête revision obligatoire, réponse JSON:API lue comme du JSON.
    Compte de démo : identifiant n8n « Klaviyo API ». Compte client : la clé saisie sur la page,
    passée en en-tête le temps de l'audit. En cas d'erreur, l'audit continue avec ce qu'il a."""
    entetes = [{"name": "revision", "value": "={{ " + CONF + ".revision }}"},
               {"name": "accept", "value": "application/vnd.api+json"},
               {"name": "content-type", "value": "application/vnd.api+json"}]
    p = {"method": methode, "url": "={{ " + CONF + ".urlKlaviyo }}" + chemin,
         "sendHeaders": True, "headerParameters": {"parameters": entetes},
         "options": {"response": {"response": {"responseFormat": "json"}}}}
    extra = {}
    if cle_client:
        p["authentication"] = "none"
        entetes.insert(0, {"name": "Authorization",
                           "value": "=Klaviyo-API-Key {{ $('Configuration').first().json.cleClient }}"})
    else:
        p.update({"authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth"})
        extra["credentials"] = CRED_KLAVIYO
    if corps:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": corps})
    return noeud(nom, "n8n-nodes-base.httpRequest", 4.5, x, y, p,
                 onError="continueRegularOutput", alwaysOutputData=True, **extra)


def si(nom, condition, x, y):
    return noeud(nom, "n8n-nodes-base.if", 2.2, x, y, {
        "conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
                       "conditions": [{"id": ident(nom + "/c"), "leftValue": "={{ " + condition + " }}",
                                       "rightValue": True, "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                       "combinator": "and"},
        "looseTypeValidation": True, "options": {}})


def chaine(*noms):
    for a, b in zip(noms, noms[1:]):
        liens.append((a, b, 0))


noeud("Ouvrir la page", "n8n-nodes-base.webhook", 2.1, 0, 0, {
    "httpMethod": "GET", "path": CHEMIN, "responseMode": "responseNode", "options": {}},
    webhookId=ident("webhook/get"))
noeud("Page de l'audit", "n8n-nodes-base.respondToWebhook", 1.5, 220, 0, {
    "respondWith": "text", "responseBody": (AUDIT / "page.html").read_text(encoding="utf-8"),
    "options": {"responseCode": 200, "responseHeaders": {"entries": [
        {"name": "Content-Type", "value": "text/html; charset=utf-8"},
        {"name": "X-Robots-Tag", "value": "noindex"}]}}})
chaine("Ouvrir la page", "Page de l'audit")

noeud("Lancer l'audit", "n8n-nodes-base.webhook", 2.1, 0, 300, {
    "httpMethod": "POST", "path": CHEMIN, "responseMode": "responseNode", "options": {}},
    webhookId=ident("webhook/post"))
code("Configuration", "01_configuration.js", 220, 300)
si("Clé refusée ?", "$json.erreur !== ''", 440, 300)
noeud("Signaler la clé refusée", "n8n-nodes-base.respondToWebhook", 1.5, 660, 120, {
    "respondWith": "json", "responseBody": "={{ JSON.stringify({ erreur: $json.erreur }) }}",
    "options": {"responseCode": 400}})
si("Compte d'un client ?", "$json.cleClient !== ''", 660, 300)

APPELS = [("compte", "GET", "/accounts", None), ("flows", "GET", "/flows?page%5Bsize%5D=50", None),
          ("listes", "GET", "/lists", None), ("segments", "GET", "/segments", None),
          ("métriques", "GET", "/metrics", None), ("modèles", "GET", "/templates", None)]
for prefixe, y, client in (("Klaviyo", 420, False), ("Client", 180, True)):
    noms = []
    for i, (n, m, chemin, _) in enumerate(APPELS):
        noms.append(klaviyo(f"{prefixe} : {n}", m, chemin, 880 + i * 220, y, cle_client=client))
    noms.append(code(f"Préparer les statistiques ({prefixe.lower()})", "02_preparer_rapport.js", 880 + 6 * 220, y))
    noms.append(klaviyo(f"{prefixe} : statistiques des flows", "POST", "/flow-values-reports", 880 + 7 * 220, y,
                        corps="={{ JSON.stringify($json.rapport) }}", cle_client=client))
    chaine(*noms, "Analyser le compte")
    liens_si = ("Compte d'un client ?", noms[0], 0 if client else 1)
    liens.append(liens_si)

code("Analyser le compte", "03_analyser.js", 2860, 300)
code("Préparer le prompt", "04_preparer_prompt.js", 3080, 300)
noeud("Claude : plan d'action", "n8n-nodes-base.httpRequest", 4.5, 3300, 300, {
    "method": "POST", "url": "={{ " + CONF + ".urlClaude }}/messages",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendHeaders": True, "headerParameters": {"parameters": [{"name": "anthropic-version", "value": "2023-06-01"}]},
    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.requete) }}",
    "options": {"response": {"response": {"fullResponse": True, "neverError": True}}, "timeout": 45000}},
    credentials=CRED_CLAUDE)
code("Composer le rapport", "05_composer.js", 3520, 300)
noeud("Envoyer le rapport", "n8n-nodes-base.respondToWebhook", 1.5, 3740, 300, {
    "respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
    "options": {"responseCode": 200, "responseHeaders": {"entries": [{"name": "Cache-Control", "value": "no-store"}]}}})
chaine("Lancer l'audit", "Configuration", "Clé refusée ?")
liens.append(("Clé refusée ?", "Signaler la clé refusée", 0))
liens.append(("Clé refusée ?", "Compte d'un client ?", 1))
chaine("Analyser le compte", "Préparer le prompt", "Claude : plan d'action", "Composer le rapport", "Envoyer le rapport")

connexions = {}
for s, c, sortie in liens:
    sorties = connexions.setdefault(s, {"main": []})["main"]
    while len(sorties) <= sortie:
        sorties.append([])
    sorties[sortie].append({"node": c, "type": "main", "index": 0})
# Exécutions non conservées : la clé d'un client ne reste nulle part dans n8n.
wf = {"name": "Klaviyo · Audit de compte", "nodes": noeuds, "connections": connexions,
      "settings": {"executionOrder": "v1", "timezone": "Europe/Paris", "saveDataSuccessExecution": "none",
                   "saveDataErrorExecution": "none", "saveManualExecutions": False, "saveExecutionProgress": False},
      "pinData": {}, "active": False}
(ICI / "klaviyo-audit.json").write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"klaviyo-audit.json : {len(noeuds)} nœuds, {len(liens)} liens")
