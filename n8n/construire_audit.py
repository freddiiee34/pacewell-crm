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


def klaviyo(nom, methode, chemin, x, y, corps=None):
    """Appel Klaviyo : en-tête revision obligatoire, réponse JSON:API lue comme du JSON.
    En cas d'erreur, l'audit continue avec ce qu'il a."""
    p = {"method": methode, "url": "={{ " + CONF + ".urlKlaviyo }}" + chemin,
         "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
         "sendHeaders": True, "headerParameters": {"parameters": [
             {"name": "revision", "value": "={{ " + CONF + ".revision }}"},
             {"name": "accept", "value": "application/vnd.api+json"},
             {"name": "content-type", "value": "application/vnd.api+json"}]},
         "options": {"response": {"response": {"responseFormat": "json"}}}}
    if corps:
        p.update({"sendBody": True, "specifyBody": "json", "jsonBody": corps})
    return noeud(nom, "n8n-nodes-base.httpRequest", 4.5, x, y, p, credentials=CRED_KLAVIYO,
                 onError="continueRegularOutput", alwaysOutputData=True)


def chaine(*noms):
    for a, b in zip(noms, noms[1:]):
        liens.append((a, b))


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
klaviyo("Klaviyo : compte", "GET", "/accounts", 440, 300)
klaviyo("Klaviyo : flows", "GET", "/flows?page%5Bsize%5D=50", 660, 300)
klaviyo("Klaviyo : listes", "GET", "/lists", 880, 300)
klaviyo("Klaviyo : segments", "GET", "/segments", 1100, 300)
klaviyo("Klaviyo : métriques", "GET", "/metrics", 1320, 300)
klaviyo("Klaviyo : modèles", "GET", "/templates", 1540, 300)
code("Préparer les statistiques", "02_preparer_rapport.js", 1760, 300)
klaviyo("Klaviyo : statistiques des flows", "POST", "/flow-values-reports", 1980, 300,
        corps="={{ JSON.stringify($json.rapport) }}")
code("Analyser le compte", "03_analyser.js", 2200, 300)
code("Préparer le prompt", "04_preparer_prompt.js", 2420, 300)
noeud("Claude : plan d'action", "n8n-nodes-base.httpRequest", 4.5, 2640, 300, {
    "method": "POST", "url": "={{ " + CONF + ".urlClaude }}/messages",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "sendHeaders": True, "headerParameters": {"parameters": [{"name": "anthropic-version", "value": "2023-06-01"}]},
    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.requete) }}",
    "options": {"response": {"response": {"fullResponse": True, "neverError": True}}, "timeout": 45000}},
    credentials=CRED_CLAUDE)
code("Composer le rapport", "05_composer.js", 2860, 300)
noeud("Envoyer le rapport", "n8n-nodes-base.respondToWebhook", 1.5, 3080, 300, {
    "respondWith": "json", "responseBody": "={{ JSON.stringify($json) }}",
    "options": {"responseCode": 200, "responseHeaders": {"entries": [{"name": "Cache-Control", "value": "no-store"}]}}})
chaine("Lancer l'audit", "Configuration", "Klaviyo : compte", "Klaviyo : flows", "Klaviyo : listes",
       "Klaviyo : segments", "Klaviyo : métriques", "Klaviyo : modèles", "Préparer les statistiques", "Klaviyo : statistiques des flows",
       "Analyser le compte", "Préparer le prompt", "Claude : plan d'action", "Composer le rapport", "Envoyer le rapport")

connexions = {}
for s, c in liens:
    connexions.setdefault(s, {"main": [[]]})["main"][0].append({"node": c, "type": "main", "index": 0})
wf = {"name": "Klaviyo · Audit de compte", "nodes": noeuds, "connections": connexions,
      "settings": {"executionOrder": "v1", "timezone": "Europe/Paris"}, "pinData": {}, "active": False}
(ICI / "klaviyo-audit.json").write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"klaviyo-audit.json : {len(noeuds)} nœuds, {len(liens)} liens")
