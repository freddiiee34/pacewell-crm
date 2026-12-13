// Configuration de l'auditeur de compte Klaviyo.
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
return { config, debut: Date.now() };
