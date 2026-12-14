// Vérifie la réponse de Claude et compose le rapport final.
// Si l'IA est en panne ou répond mal, les priorités viennent des règles : l'audit sort toujours.
const { config, debut } = $('Configuration').first().json;
const { audit } = $('Analyser le compte').first().json;
if (audit.erreur) return { erreur: audit.erreur };
const rep = $json || {};
const corps = rep.body || {};
const usage = corps.usage || {};
const cout = Math.round(((usage.input_tokens || 0) * config.prixEntreeParMillion
  + (usage.output_tokens || 0) * config.prixSortieParMillion)) / 1e6;

let ia = null;
let motif = null;
if (rep.statusCode !== 200) motif = `API ${rep.statusCode || 'injoignable'}`;
else {
  const texte = (corps.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('');
  try { ia = JSON.parse(texte.slice(texte.indexOf('{'), texte.lastIndexOf('}') + 1)); } catch (err) { motif = 'JSON illisible'; }
}
const NIVEAUX = ['fort', 'moyen', 'faible', 'élevé'];
const court = (t, max) => typeof t === 'string' && t.trim() && t.length <= max;
if (ia && !(court(ia.synthese, 600) && Array.isArray(ia.priorites) && ia.priorites.length === 3
  && ia.priorites.every((p) => court(p.titre, 120) && court(p.pourquoi, 300) && court(p.comment, 400)
    && NIVEAUX.includes(p.impact) && NIVEAUX.includes(p.effort))
  && court(ia.victoire_rapide, 300))) {
  ia = null;
  motif = motif || 'format inattendu';
}
if (!ia) {
  const manquants = audit.essentiels.filter((e) => !e.present).sort((a, b) => b.poids - a.poids);
  ia = {
    synthese: `Score de ${audit.score}/100. ${audit.chiffres.flows_actifs} flow(s) actif(s) sur ${audit.chiffres.flows}. `
      + (manquants.length ? `${manquants.length} flow(s) essentiel(s) manquant(s).` : 'Les flows essentiels sont en place.'),
    priorites: manquants.slice(0, 3).map((e) => ({ titre: `Créer le flow ${e.nom.toLowerCase()}`, pourquoi: e.pourquoi,
      comment: 'Partir du modèle de flow Klaviyo correspondant, l\'adapter à la marque, puis le passer en ligne.',
      impact: e.poids >= 12 ? 'fort' : 'moyen', effort: 'moyen' })),
    victoire_rapide: audit.constats[0]?.titre || 'Vérifier les flows en brouillon.',
  };
}
return { ...audit, ia, source: motif ? 'regles' : 'ia', motif, cout_usd: cout, duree_ms: Date.now() - debut, genere_le: new Date().toISOString() };
