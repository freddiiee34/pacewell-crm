// Tests de l'auditeur de compte Klaviyo (code des nœuds, hors de n8n).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const lire = (nom) => readFileSync(new URL(`../klaviyo/audit/${nom}`, import.meta.url), 'utf8');
function executer(nom, json, autres = {}) {
  const $ = (noeud) => {
    if (!(noeud in autres)) throw new Error(`Nœud non simulé : ${noeud}`);
    return { first: () => ({ json: autres[noeud] }), item: { json: autres[noeud] } };
  };
  return new Function('$json', '$', lire(nom))(json, $);
}

const conf = executer('01_configuration.js', {});
const flow = (id, name, status, trigger = 'Metric') => ({ id, attributes: { name, status, trigger_type: trigger, archived: false } });
const BASE = {
  Configuration: conf,
  'Klaviyo : compte': { data: [{ attributes: { contact_information: { organization_name: 'Pacewell' }, industry: 'Sport' } }] },
  'Klaviyo : flows': { data: [flow('F1', 'Pacewell · Bienvenue IA', 'live'), flow('F2', 'Brouillon test', 'draft')] },
  'Klaviyo : listes': { data: [{ id: 'L1' }, { id: 'L2' }] },
  'Klaviyo : segments': { data: [{ attributes: { name: 'Engaged (30 Days)' } }, { attributes: { name: 'New Subscribers' } }] },
  'Klaviyo : métriques': { data: [{ id: 'M1', attributes: { name: 'Pacewell Signup', integration: { name: 'API' } } }] },
  'Klaviyo : modèles': { data: [{ id: 'T1' }] },
  'Klaviyo : statistiques des flows': { data: { attributes: { results: [
    { groupings: { flow_id: 'F1' }, statistics: { recipients: 200, open_rate: 0.2, click_rate: 0.005, unsubscribe_rate: 0.001 } },
  ] } } },
};
const analyser = (autres = {}) => executer('03_analyser.js', {}, { ...BASE, ...autres }).audit;

test('statistiques : Placed Order choisie comme conversion si elle existe, sinon la première métrique', () => {
  const sans = executer('02_preparer_rapport.js', {}, BASE);
  assert.equal(sans.conversion, 'M1');
  const avec = executer('02_preparer_rapport.js', {}, { ...BASE, 'Klaviyo : métriques': { data: [
    { id: 'M1', attributes: { name: 'Pacewell Signup' } }, { id: 'M9', attributes: { name: 'Placed Order' } }] } });
  assert.equal(avec.conversion, 'M9');
  assert.equal(avec.rapport.data.type, 'flow-values-report');
});

test('analyse : bienvenue repérée, flows e-commerce manquants, boutique absente', () => {
  const a = analyser();
  const ess = Object.fromEntries(a.essentiels.map((e) => [e.cle, e]));
  assert.equal(ess.bienvenue.actif, true);
  assert.equal(ess.panier.present, false);
  assert.equal(a.ecommerce, false);
  assert.ok(a.constats.some((c) => c.titre === 'Aucune boutique connectée'));
  assert.equal(a.constats[0].gravite, 'haute');
});

test('analyse : performances calculées et signalées au-delà de 100 envois', () => {
  const a = analyser();
  const f = a.flows.find((x) => x.id === 'F1');
  assert.equal(f.destinataires, 200);
  assert.equal(f.taux_ouverture, 20);
  assert.ok(a.constats.some((c) => c.titre.startsWith('Ouvertures faibles')));
  assert.ok(a.constats.some((c) => c.titre.startsWith('Clics faibles')));
});

test('analyse : score borné entre 0 et 100, brouillon signalé, segments par défaut non comptés', () => {
  const a = analyser();
  assert.ok(a.score >= 0 && a.score <= 100);
  assert.ok(a.constats.some((c) => c.titre.includes('brouillon')));
  assert.equal(a.chiffres.segments_sur_mesure, 0);
});

test('analyse : un appel Klaviyo en erreur ne casse pas l\'audit', () => {
  const a = analyser({ 'Klaviyo : flows': { error: { message: '403' } }, 'Klaviyo : statistiques des flows': {} });
  assert.equal(a.chiffres.flows, 0);
  assert.equal(a.statistiques_disponibles, false);
});

test('analyse : compte complet avec boutique Shopify bien noté', () => {
  const flows = ['Bienvenue', 'Panier abandonné', 'Après-achat', 'Navigation abandonnée', 'Winback', 'Sunset']
    .map((n, i) => flow('X' + i, n, 'live'));
  const a = analyser({
    'Klaviyo : flows': { data: flows },
    'Klaviyo : métriques': { data: [{ id: 'P', attributes: { name: 'Placed Order', integration: { name: 'Shopify' } } }] },
    'Klaviyo : segments': { data: [{ attributes: { name: 'VIP' } }] },
    'Klaviyo : statistiques des flows': {},
  });
  assert.equal(a.score, 100);
  assert.equal(a.ecommerce, true);
});

const reponseIA = (objet, statusCode = 200) => ({ statusCode, body: { content: [{ type: 'text', text: JSON.stringify(objet) }], usage: { input_tokens: 3000, output_tokens: 500 } } });
const BON = { synthese: 'Compte jeune.', victoire_rapide: 'Passer le brouillon en ligne.',
  priorites: [1, 2, 3].map((i) => ({ titre: `Action ${i}`, pourquoi: 'Parce que.', comment: 'Faire ceci.', impact: 'fort', effort: 'faible' })) };
const composer = (rep) => executer('05_composer.js', rep, { Configuration: conf, 'Analyser le compte': { audit: analyser() } });

test('rapport : plan de l\'IA accepté et coût calculé', () => {
  const r = composer(reponseIA(BON));
  assert.equal(r.source, 'ia');
  assert.equal(r.ia.priorites.length, 3);
  assert.equal(r.cout_usd, 0.00055);
});

test('rapport : IA en panne ou hors format → plan issu des règles', () => {
  const panne = composer({ statusCode: 529, body: {} });
  assert.equal(panne.source, 'regles');
  assert.ok(panne.ia.priorites.length >= 1);
  const mauvais = composer(reponseIA({ ...BON, priorites: [BON.priorites[0]] }));
  assert.equal(mauvais.source, 'regles');
  assert.match(mauvais.motif, /format/);
});

test('prompt : uniquement l\'audit agrégé, aucun email', () => {
  const { requete } = executer('04_preparer_prompt.js', { audit: analyser() }, { Configuration: conf });
  assert.ok(!JSON.stringify(requete).includes('@'));
  assert.equal(requete.thinking.type, 'disabled');
});

test('workflow : page en GET et audit en POST sur le même chemin', () => {
  const wf = JSON.parse(readFileSync(new URL('../n8n/klaviyo-audit.json', import.meta.url), 'utf8'));
  const hooks = wf.nodes.filter((n) => n.type === 'n8n-nodes-base.webhook');
  assert.deepEqual(hooks.map((h) => h.parameters.httpMethod).sort(), ['GET', 'POST']);
  assert.ok(hooks.every((h) => h.parameters.path === 'audit-klaviyo'));
  const k = wf.nodes.filter((n) => n.name.startsWith('Klaviyo :'));
  assert.ok(k.every((n) => n.onError === 'continueRegularOutput' && n.parameters.options.response.response.responseFormat === 'json'));
});

test('workflow : tous les nœuds de l\'audit sont reliés', () => {
  const wf = JSON.parse(readFileSync(new URL('../n8n/klaviyo-audit.json', import.meta.url), 'utf8'));
  const cibles = new Set(Object.values(wf.connections).flatMap((c) => c.main.flat().map((l) => l.node)));
  const orphelins = wf.nodes.filter((n) => n.type !== 'n8n-nodes-base.webhook' && !cibles.has(n.name)).map((n) => n.name);
  assert.deepEqual(orphelins, []);
});

const configAvec = (body) => executer('01_configuration.js', {}, { "Lancer l'audit": { body } });

test('configuration : clé client valide retenue, clé mal formée refusée, sans clé = démo', () => {
  const bonne = configAvec({ cle: 'pk_' + 'a'.repeat(34), client: 'Maison <b>Dupont</b>' });
  assert.equal(bonne.cleClient.length, 37);
  assert.equal(bonne.client, 'Maison bDupont/b');
  assert.equal(bonne.erreur, '');
  const mauvaise = configAvec({ cle: 'UKsj8V' });
  assert.equal(mauvaise.cleClient, '');
  assert.match(mauvaise.erreur, /pk_/);
  assert.equal(configAvec({}).cleClient, '');
});

test('analyse : lit le chemin « Client » quand la clé du client a été utilisée', () => {
  const client = Object.fromEntries(Object.entries(BASE).map(([k, v]) => [k.replace('Klaviyo :', 'Client :'), v]));
  const a = executer('03_analyser.js', {}, { ...client, Configuration: { ...conf, client: 'Maison Dupont' } }).audit;
  assert.equal(a.compte.client, 'Maison Dupont');
  assert.equal(a.compte.nom, 'Pacewell');
  assert.equal(a.chiffres.flows, 2);
});

test('analyse : clé refusée par Klaviyo → message clair, pas de rapport', () => {
  const a = analyser({ 'Klaviyo : compte': { error: { httpCode: '401', message: '401 - not authenticated' } } });
  assert.match(a.erreur, /refusé la clé/);
  const r = executer('05_composer.js', { statusCode: 200, body: {} }, { Configuration: conf, 'Analyser le compte': { audit: a } });
  assert.deepEqual(Object.keys(r), ['erreur']);
});

test('workflow : chemin client sans identifiant n8n, clé jamais envoyée à Claude, exécutions non conservées', () => {
  const wf = JSON.parse(readFileSync(new URL('../n8n/klaviyo-audit.json', import.meta.url), 'utf8'));
  const clients = wf.nodes.filter((n) => n.name.startsWith('Client :'));
  assert.equal(clients.length, 7);
  assert.ok(clients.every((n) => !n.credentials && n.parameters.authentication === 'none'
    && n.parameters.headerParameters.parameters[0].name === 'Authorization'));
  assert.ok(clients.every((n) => n.parameters.method === 'GET' || n.parameters.url.endsWith('/flow-values-reports')));
  const prompt = wf.nodes.find((n) => n.name === 'Préparer le prompt').parameters.jsCode;
  assert.ok(!prompt.includes('cleClient'));
  assert.equal(wf.settings.saveDataSuccessExecution, 'none');
  assert.equal(wf.settings.saveDataErrorExecution, 'none');
});
