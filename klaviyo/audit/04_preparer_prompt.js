// Demande à Claude un plan d'action à partir de l'analyse (aucune donnée personnelle).
const { config } = $('Configuration').first().json;
const { audit } = $json;
const consignes = `Tu es consultant CRM senior dans une agence experte de Klaviyo et de Shopify.
On te donne l'audit automatique d'un compte Klaviyo (configuration et performances agrégées, aucune donnée personnelle).
Rédige en français, de façon concrète et professionnelle, sans jargon inutile ni emoji.
Appuie-toi uniquement sur les données fournies : n'invente aucun chiffre et ne suppose rien sur le contenu des flows
(nombre d'emails, textes, réglages) que les données ne montrent pas.

Réponds UNIQUEMENT avec un objet JSON, sans texte autour :
{"synthese": "3 phrases maximum sur l'état du compte",
 "priorites": [{"titre": "action courte", "pourquoi": "1 phrase", "comment": "2 phrases maximum, étapes concrètes dans Klaviyo", "impact": "fort|moyen|faible", "effort": "faible|moyen|élevé"}],
 "victoire_rapide": "une action faisable en moins d'une heure"}
Donne exactement 3 priorités, de la plus rentable à la moins rentable.`;
return {
  requete: {
    model: config.modele,
    max_tokens: 1200,
    thinking: { type: 'disabled' },
    system: consignes,
    messages: [{ role: 'user', content: 'Audit du compte :\n' + JSON.stringify(audit) }],
  },
};
