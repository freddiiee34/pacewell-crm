// Tests des nœuds Klaviyo (copie des inscrits et bienvenue par flow Klaviyo).
// Lancer : node --test tests/*.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const lire = (nom) => readFileSync(new URL(`../n8n/code/${nom}`, import.meta.url), 'utf8');
const COMMUN = lire('_commun.js');
function executer(nom, json, autres = {}, commun = false) {
  const $ = (noeud) => {
    if (!(noeud in autres)) throw new Error(`Nœud non simulé : ${noeud}`);
    return { item: { json: autres[noeud] }, first: () => ({ json: autres[noeud] }) };
  };
  return new Function('$json', '$', (commun ? COMMUN + '\n' : '') + lire(nom))(json, $);
}

const config = executer('01_configuration.js', {}).config;
config.klaviyo.listes = { ROUTE_DEBUTANT: 'L1', ROUTE_PERF: 'L2', TRAIL_DECOUVERTE: 'L3', TRAIL_ENDURANCE: 'L4', A_QUALIFIER: 'L5' };
const LEAD = { email: 'julie@exemple.fr', prenom: 'Julie', pratique: 'trail', frequence: '3-4', objectif: 'ultra', budget: '400-plus' };
const Q = { segment: 'TRAIL_ENDURANCE', niveau: 'confirme', score: 88, raison: 'Ultra.', source: 'ia', cout_usd: 0.00009 };
const AVANT = { Configuration: { config }, 'Préparer Brevo': { lead: LEAD, qualification: Q } };

test('configuration : Klaviyo bien paramétré (une liste par segment, bienvenue brevo|klaviyo)', () => {
  const c = executer('01_configuration.js', {}).config.klaviyo;
  assert.equal(typeof c.actif, 'boolean');
  assert.ok(['brevo', 'klaviyo'].includes(c.bienvenueVia));
  assert.deepEqual(Object.keys(c.listes).sort(), Object.keys(config.listes).sort());
  assert.match(c.revision, /^\d{4}-\d{2}-\d{2}$/);
});

test('Klaviyo : profil au format JSON:API, propriétés de qualification', () => {
  const r = executer('17_preparer_klaviyo.js', {}, AVANT);
  assert.equal(r.listeId, 'L4');
  assert.equal(r.profil.data.type, 'profile');
  const a = r.profil.data.attributes;
  assert.equal(a.email, 'julie@exemple.fr');
  assert.equal(a.first_name, 'Julie');
  assert.equal(a.properties.segment, 'TRAIL_ENDURANCE');
  assert.equal(a.properties.score, 88);
});

test('Klaviyo : consentement email marketing enregistré', () => {
  const r = executer('17_preparer_klaviyo.js', {}, AVANT);
  const p = r.consentement.data.attributes.profiles.data[0].attributes;
  assert.equal(p.email, 'julie@exemple.fr');
  assert.equal(p.subscriptions.email.marketing.consent, 'SUBSCRIBED');
});

test('Klaviyo : sans prénom, pas de first_name vide', () => {
  const r = executer('17_preparer_klaviyo.js', {}, { ...AVANT, 'Préparer Brevo': { lead: { ...LEAD, prenom: '' }, qualification: Q } });
  assert.ok(!('first_name' in r.profil.data.attributes));
});

test('Klaviyo : événement Pacewell Signup avec le contenu vérifié', () => {
  const entree = {
    bienvenue: { source: 'ia' },
    contenu: { objet: 'Bienvenue', intro: 'Intro.', conseils: ['A.', 'B.', 'C.'], selection: 'Sac.' },
  };
  const { evenement } = executer('18_klaviyo_evenement.js', entree, AVANT, true);
  const a = evenement.data.attributes;
  assert.equal(a.metric.data.attributes.name, 'Pacewell Signup');
  assert.equal(a.profile.data.attributes.email, 'julie@exemple.fr');
  assert.equal(a.properties.conseil_3, 'C.');
  assert.equal(a.properties.segment_libelle, 'Trail · Endurance et ultra');
  assert.equal(a.unique_id, 'bienvenue-julie@exemple.fr');
});

test('bienvenue : le contenu vérifié est exposé pour Klaviyo (repli modèle compris)', () => {
  const r = executer('09_bienvenue_email.js', { statusCode: 529, body: {} }, AVANT, true);
  assert.equal(r.bienvenue.source, 'modele');
  assert.equal(r.contenu.conseils.length, 3);
  assert.equal(r.contenu.objet, r.email.subject);
});

test('workflow : la branche Klaviyo est bien reliée', () => {
  const wf = JSON.parse(readFileSync(new URL('../n8n/pacewell-qualification.json', import.meta.url), 'utf8'));
  const suivants = (n) => (wf.connections[n]?.main || []).flat().map((c) => c.node);
  assert.deepEqual(suivants('Brevo : créer ou mettre à jour'), ['Klaviyo actif ?']);
  assert.ok(suivants('Klaviyo actif ?').includes('Préparer Klaviyo'));
  assert.ok(suivants('Bienvenue par Klaviyo ?').includes('Préparer l\'événement Klaviyo'));
  assert.deepEqual(suivants('Klaviyo : événement Pacewell Signup'), ['Lead chaud ?']);
  const k = wf.nodes.find((n) => n.name === 'Klaviyo : événement Pacewell Signup');
  assert.equal(k.onError, 'continueRegularOutput');
  assert.ok(k.parameters.headerParameters.parameters.some((h) => h.name === 'revision'));
  // Réponse JSON:API lue comme du JSON (sinon l'id du profil reste dans une chaîne).
  const profil = wf.nodes.find((n) => n.name === 'Klaviyo : créer ou mettre à jour le profil');
  assert.equal(profil.parameters.options.response.response.responseFormat, 'json');
});
