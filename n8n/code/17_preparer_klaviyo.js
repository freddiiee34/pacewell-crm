// Prépare la copie de l'inscrit dans Klaviyo, à partir des données déjà préparées pour Brevo.
// Trois appels suivent : profil (créé ou mis à jour), ajout à la liste du segment,
// consentement email (l'inscrit a coché la case sur la landing).
// Dans Klaviyo, les champs personnalisés sont des « propriétés » du profil : pas besoin
// de les créer à l'avance, contrairement aux attributs Brevo.
const { lead, qualification: q } = $('Préparer Brevo').item.json;
const { config } = $('Configuration').item.json;
const k = config.klaviyo;
const aujourdhui = new Date().toISOString().slice(0, 10);

return {
  listeId: k.listes[q.segment] || '',
  profil: {
    data: {
      type: 'profile',
      attributes: {
        email: lead.email,
        ...(lead.prenom ? { first_name: lead.prenom } : {}),
        properties: {
          pratique: lead.pratique,
          frequence: lead.frequence,
          objectif: lead.objectif,
          budget: lead.budget,
          segment: q.segment,
          niveau: q.niveau,
          score: q.score,
          raison_ia: q.raison,
          source_qualif: q.source,
          cout_ia_usd: q.cout_usd,
          qualifie_le: aujourdhui,
          derniere_activite: aujourdhui,
        },
      },
    },
  },
  consentement: {
    data: {
      type: 'profile-subscription-bulk-create-job',
      attributes: {
        custom_source: 'Landing Pacewell',
        profiles: {
          data: [{
            type: 'profile',
            attributes: {
              email: lead.email,
              subscriptions: { email: { marketing: { consent: 'SUBSCRIBED' } } },
            },
          }],
        },
      },
    },
  },
};
