// Configuration de l'auditeur de compte Klaviyo.
// Sans clé : audit du compte de démo (identifiant « Klaviyo API » de n8n).
// Avec une clé : audit du compte du client. La clé ne sert qu'à cet audit : elle n'est ni
// enregistrée, ni envoyée à l'IA, et le workflow ne conserve pas ses exécutions.
const config = {
  modele: 'claude-haiku-5-5',
  // Tarifs Claude Haiku 5.5 (USD par million de tokens) : à revérifier de temps en temps.
  prixEntreeParMillion: 0.10,
  prixSortieParMillion: 0.50,
  urlKlaviyo: 'https://a.klaviyo.com/api',
  revision: '2026-10-15',
  urlClaude: 'https://api.anthropic.com/v1',
  periode: 'last_90_days',
};
let corps = {};
try { corps = $('Lancer l\'audit').first().json.body || {}; } catch (err) { corps = {}; }
const cle = String(corps.cle || '').trim();
const client = String(corps.client || '').trim().replace(/[<>]/g, '').slice(0, 80);
const cleValide = /^pk_[A-Za-z0-9]{20,80}$/.test(cle);
return {
  config,
  debut: Date.now(),
  client,
  cleClient: cleValide ? cle : '',
  erreur: cle && !cleValide ? 'Cette clé n\'a pas le format d\'une clé privée Klaviyo (elle commence par pk_).' : '',
};
