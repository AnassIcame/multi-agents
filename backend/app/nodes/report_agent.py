import os
from datetime import datetime
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from ..state import MedicalState

REPORT_SYSTEM = """Tu es un agent de génération de rapports médicaux structurés.
Tu génères des rapports d'orientation clinique clairs, professionnels et structurés.
Le rapport DOIT mentionner explicitement : "Ce système ne remplace pas une consultation médicale."
"""


def get_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        api_key=os.getenv("GROQ_API_KEY", "")
    )


async def report_agent_node(state: MedicalState) -> MedicalState:
    """Agent de génération du rapport final structuré."""

    messages = state.get("messages", []) or []
    patient_case = state.get("patient_case", "")
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_treatment = state.get("physician_treatment", "")
    patient_answers = state.get("patient_answers", []) or []

    llm = get_llm()

    now = datetime.now().strftime("%d/%m/%Y à %H:%M")

    prompt = f"""Génère un RAPPORT FINAL STRUCTURÉ d'orientation clinique avec les sections suivantes :

**Données disponibles :**
- Cas initial : {patient_case}
- Résumé des réponses patient : {patient_answers}
- Synthèse clinique préliminaire : {diagnostic_summary}
- Recommandation intermédiaire : {interim_care}
- Traitement/Conduite à tenir du médecin : {physician_treatment}
- Date : {now}

**Structure du rapport :**
1. En-tête (date, référence)
2. Résumé du cas patient
3. Synthèse clinique préliminaire
4. Recommandation intermédiaire
5. Décision médicale (traitement/conduite à tenir du médecin)
6. Recommandations de suivi
7. Avertissement légal obligatoire

Le rapport doit être professionnel, structuré en Markdown, et OBLIGATOIREMENT inclure :
"⚠️ Ce système ne remplace pas une consultation médicale. Ce rapport est un document d'orientation clinique préliminaire à usage académique uniquement."
"""

    response = await llm.ainvoke([
        SystemMessage(content=REPORT_SYSTEM),
        HumanMessage(content=prompt)
    ])

    final_report = response.content

    report_message = AIMessage(
        content=f"## 📋 Rapport Final d'Orientation Clinique\n\n{final_report}",
        name="report_agent"
    )

    return {
        **state,
        "messages": messages + [report_message],
        "final_report": final_report,
    }
