// Prépare la demande de statistiques des flows (POST /api/flow-values-reports).
// Klaviyo exige une métrique de conversion : « Placed Order » si la boutique est branchée,
// sinon la première métrique du compte (les taux d'ouverture et de clic restent justes).
const { config } = $('Configuration').first().json;
const metriques = ($('Klaviyo : métriques').first().json.data) || [];
const commande = metriques.find((m) => m.attributes?.name === 'Placed Order');
const conversion = (commande || metriques[0] || {}).id || '';
return {
  conversion,
  rapport: {
    data: {
      type: 'flow-values-report',
      attributes: {
        statistics: ['recipients', 'open_rate', 'click_rate', 'unsubscribe_rate', 'bounce_rate', 'conversion_rate'],
        timeframe: { key: config.periode },
        conversion_metric_id: conversion,
      },
    },
  },
};
