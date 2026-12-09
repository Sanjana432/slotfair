export default {
  "controls": [
    {
      "name": "response",
      "label": "First response",
      "value": "late",
      "options": [
        [
          "late",
          "Late reply"
        ],
        [
          "early",
          "Early reply"
        ],
        [
          "decline",
          "Declined offer"
        ]
      ]
    },
    {
      "name": "timeout",
      "label": "Offer window (minutes)",
      "value": 10,
      "min": 1,
      "max": 120
    }
  ],
  "view": "side",
  "chart": "bars",
  "download": "offer-audit"
};
