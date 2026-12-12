// Envoie le contenu de la bienvenue (déjà vérifié par « Composer la bienvenue ») à Klaviyo,
// sous forme d'événement « Pacewell Signup ». Le flow Klaviyo déclenché par cet événement
// affiche ces propriétés dans son modèle ({{ event.objet }}, {{ event.intro }}…).
// unique_id : si n8n rejoue l'exécution, Klaviyo n'enregistre l'événement qu'une fois.
const { lead, qualification: q } = $('Préparer Brevo').item.json;
const { config } = $('Configuration').item.json;
const { contenu, bienvenue } = $json;

return {
  evenement: {
    data: {
      type: 'event',
      attributes: {
        properties: {
          objet: contenu.objet,
          intro: contenu.intro,
          conseil_1: contenu.conseils[0],
          conseil_2: contenu.conseils[1],
          conseil_3: contenu.conseils[2],
          selection: contenu.selection,
          segment: q.segment,
          segment_libelle: SEGMENTS_LIBELLES[q.segment] ?? 'Coureur',
          niveau: q.niveau,
          score: q.score,
          source_texte: bienvenue.source,
          url_site: config.urlSite,
        },
        unique_id: `bienvenue-${lead.email}`,
        metric: { data: { type: 'metric', attributes: { name: config.klaviyo.metrique } } },
        profile: {
          data: {
            type: 'profile',
            attributes: { email: lead.email, ...(lead.prenom ? { first_name: lead.prenom } : {}) },
          },
        },
      },
    },
  },
};
