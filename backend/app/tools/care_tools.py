from langchain_core.tools import tool


@tool
def recommend_interim_care(symptoms_summary: str) -> str:
    """
    Génère une recommandation intermédiaire prudente basée sur le résumé des symptômes.
    Ne remplace pas l'avis médical.
    """
    recommendations = [
        "🔵 **Recommandations intermédiaires générales (non substituables à un avis médical) :**",
        "",
        "- **Repos** : Privilégiez le repos et évitez les efforts physiques intenses.",
        "- **Hydratation** : Maintenez une hydratation suffisante (1,5 à 2L d'eau par jour).",
        "- **Surveillance** : Surveillez l'évolution de vos symptômes.",
        "- **Consultation urgente** si aggravation : difficultés respiratoires, douleur thoracique intense, confusion, fièvre > 39,5°C persistante.",
        "",
        "⚠️ *Ces recommandations sont préliminaires et doivent être validées par un médecin.*"
    ]
    return "\n".join(recommendations)
