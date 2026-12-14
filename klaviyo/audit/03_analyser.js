// Analyse du compte Klaviyo par des règles fixes, avant l'IA.
// Entrées : les réponses brutes des appels API (compte, flows, listes, segments, métriques,
// modèles, statistiques des flows). Aucune donnée de profil n'est lue : l'audit porte
// uniquement sur la configuration et les performances agrégées.
// Chaque appel existe en deux versions : « Klaviyo : … » (compte de démo) et « Client : … »
// (clé fournie). Un seul des deux chemins s'exécute : on lit celui qui a tourné.
const lire = (noeud) => {
  for (const n of [noeud, noeud.replace('Klaviyo :', 'Client :')]) {
    try { return $(n).first().json || {}; } catch (err) { /* nœud non exécuté dans ce chemin */ }
  }
  return {};
};
const { client } = lire('Configuration');
const erreurCompte = lire('Klaviyo : compte').error;
const donnees = (noeud) => (Array.isArray(lire(noeud).data) ? lire(noeud).data : []);

const compte = (donnees('Klaviyo : compte')[0] || {}).attributes || {};
const flows = donnees('Klaviyo : flows').filter((f) => !f.attributes?.archived);
const listes = donnees('Klaviyo : listes');
const segments = donnees('Klaviyo : segments');
const metriques = donnees('Klaviyo : métriques');
const modeles = donnees('Klaviyo : modèles');
const rapport = lire('Klaviyo : statistiques des flows');
const lignes = rapport?.data?.attributes?.results || [];

// Statistiques agrégées par flow (toutes les étapes et tous les canaux additionnés).
const perf = {};
for (const l of lignes) {
  const id = l.groupings?.flow_id;
  const s = l.statistics || {};
  if (!id) continue;
  const p = (perf[id] = perf[id] || { destinataires: 0, ouvertures: 0, clics: 0, desinscriptions: 0 });
  const n = Number(s.recipients) || 0;
  p.destinataires += n;
  p.ouvertures += n * (Number(s.open_rate) || 0);
  p.clics += n * (Number(s.click_rate) || 0);
  p.desinscriptions += n * (Number(s.unsubscribe_rate) || 0);
}
const taux = (a, b) => (b ? Math.round((a / b) * 1000) / 10 : null);

const nomsMetriques = metriques.map((m) => m.attributes?.name || '');
const integrations = [...new Set(metriques.map((m) => m.attributes?.integration?.name).filter(Boolean))];
const ecommerce = integrations.some((n) => /shopify|woocommerce|prestashop|magento|bigcommerce|salesforce commerce/i.test(n))
  || nomsMetriques.includes('Placed Order');

const detailFlows = flows.map((f) => {
  const a = f.attributes || {};
  const p = perf[f.id];
  return {
    id: f.id,
    nom: a.name || 'Sans nom',
    statut: a.status || 'inconnu',
    declencheur: a.trigger_type || 'inconnu',
    destinataires: p ? Math.round(p.destinataires) : 0,
    taux_ouverture: p ? taux(p.ouvertures, p.destinataires) : null,
    taux_clic: p ? taux(p.clics, p.destinataires) : null,
    taux_desinscription: p ? taux(p.desinscriptions, p.destinataires) : null,
  };
});
const actif = (f) => f.statut === 'live';

// Les flows qu'une marque e-commerce doit avoir, repérés par leur nom ou leur déclencheur.
const ESSENTIELS = [
  { cle: 'bienvenue', nom: 'Bienvenue', poids: 15, motif: /bienvenue|welcome|onboarding|signup|inscri/i, declencheur: 'Added to List',
    pourquoi: 'Le premier email reçu est le plus ouvert de tout le cycle de vie : c\'est là que se joue la première commande.' },
  { cle: 'panier', nom: 'Panier abandonné', poids: 15, motif: /panier|cart|checkout|commande abandonn/i, ecommerce: true,
    pourquoi: 'C\'est en général le flow qui rapporte le plus par destinataire.' },
  { cle: 'apres_achat', nom: 'Après-achat', poids: 12, motif: /apr[eè]s.?achat|post.?purchase|merci|thank|commande pass/i, ecommerce: true,
    pourquoi: 'Le deuxième achat est le plus dur à obtenir : ce flow prépare la fidélité.' },
  { cle: 'navigation', nom: 'Navigation abandonnée', poids: 8, motif: /navigation|browse|viewed|consult/i, ecommerce: true,
    pourquoi: 'Il touche les visiteurs intéressés avant même l\'ajout au panier.' },
  { cle: 'reactivation', nom: 'Réactivation (winback)', poids: 8, motif: /r[ée]activ|win.?back|relance|inactif|reviens/i,
    pourquoi: 'Récupérer un ancien client coûte bien moins cher qu\'en acquérir un nouveau.' },
  { cle: 'sunset', nom: 'Nettoyage des inactifs (sunset)', poids: 5, motif: /sunset|nettoyage|d[ée]sengag|purge/i,
    pourquoi: 'Retirer les inactifs protège la délivrabilité de tous les autres envois.' },
];
const essentiels = ESSENTIELS.map((e) => {
  const trouve = detailFlows.find((f) => e.motif.test(f.nom)
    || (e.declencheur && f.declencheur === e.declencheur && e.cle === 'bienvenue'));
  return { cle: e.cle, nom: e.nom, pourquoi: e.pourquoi, poids: e.poids,
    present: Boolean(trouve), actif: Boolean(trouve && actif(trouve)), flow: trouve?.nom || null,
    bloque_par_ecommerce: Boolean(e.ecommerce && !ecommerce) };
});

// Constats, du plus grave au moins grave.
const constats = [];
const ajouter = (gravite, titre, detail) => constats.push({ gravite, titre, detail });
for (const e of essentiels) {
  if (!e.present) ajouter(e.poids >= 12 ? 'haute' : 'moyenne', `Flow manquant : ${e.nom}`,
    e.bloque_par_ecommerce ? `${e.pourquoi} Il faut d'abord brancher la boutique pour recevoir les événements de commande.` : e.pourquoi);
  else if (!e.actif) ajouter('moyenne', `Flow « ${e.flow} » pas en ligne`, `Le flow ${e.nom.toLowerCase()} existe mais n'est pas actif : il n'envoie rien.`);
}
if (!ecommerce) ajouter('haute', 'Aucune boutique connectée', 'Sans les événements Shopify (commandes, paniers, produits vus), les flows les plus rentables sont impossibles.');
const brouillons = detailFlows.filter((f) => f.statut === 'draft');
if (brouillons.length) ajouter('basse', `${brouillons.length} flow(s) en brouillon`, `À finir ou à archiver : ${brouillons.map((f) => f.nom).join(', ')}.`);
for (const f of detailFlows) {
  if (f.destinataires < 100) continue;
  if (f.taux_ouverture !== null && f.taux_ouverture < 25) ajouter('moyenne', `Ouvertures faibles sur « ${f.nom} »`, `${f.taux_ouverture} % d'ouverture : revoir l'objet, l'expéditeur et le moment d'envoi.`);
  if (f.taux_clic !== null && f.taux_clic < 1) ajouter('moyenne', `Clics faibles sur « ${f.nom} »`, `${f.taux_clic} % de clics : revoir l'offre et l'appel à l'action.`);
  if (f.taux_desinscription !== null && f.taux_desinscription > 0.5) ajouter('haute', `Désinscriptions élevées sur « ${f.nom} »`, `${f.taux_desinscription} % : pression trop forte ou contenu mal ciblé.`);
}
const segmentsPerso = segments.filter((s) => !/^engaged \(|^new subscribers$/i.test(s.attributes?.name || ''));
if (!segmentsPerso.length) ajouter('basse', 'Aucun segment sur mesure', 'Seuls les segments créés par défaut existent : pas encore de ciblage propre à la marque.');

// Score sur 100 : chaque manque retire des points, plafonné à zéro.
let score = 100;
for (const e of essentiels) if (!e.present) score -= e.poids; else if (!e.actif) score -= Math.ceil(e.poids / 2);
if (!ecommerce) score -= 10;
score -= Math.min(10, brouillons.length * 5);
score -= constats.filter((c) => /faibles|élevées/.test(c.titre)).length * 5;
score = Math.max(0, Math.min(100, score));
const ordre = { haute: 0, moyenne: 1, basse: 2 };
constats.sort((a, b) => ordre[a.gravite] - ordre[b.gravite]);

let erreur = '';
if (erreurCompte) {
  const code = String(erreurCompte.httpCode || erreurCompte.status || erreurCompte.message || '');
  erreur = /401|403/.test(code)
    ? 'Klaviyo a refusé la clé : vérifier qu\'il s\'agit d\'une clé privée active, avec au moins l\'accès en lecture.'
    : 'Impossible de lire le compte Klaviyo pour le moment.';
}

return {
  audit: {
    erreur,
    compte: {
      client: client || null,
      nom: compte.contact_information?.organization_name || 'Compte Klaviyo',
      secteur: compte.industry || null,
      devise: compte.preferred_currency || null,
      fuseau: compte.timezone || null,
    },
    score,
    ecommerce,
    integrations,
    chiffres: {
      flows: detailFlows.length,
      flows_actifs: detailFlows.filter(actif).length,
      listes: listes.length,
      segments: segments.length,
      segments_sur_mesure: segmentsPerso.length,
      modeles: modeles.length,
      metriques: metriques.length,
    },
    statistiques_disponibles: lignes.length > 0,
    essentiels,
    flows: detailFlows,
    constats,
  },
};
