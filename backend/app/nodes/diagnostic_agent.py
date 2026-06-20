import os
import asyncio
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.types import interrupt
from ..state import MedicalState
from ..tools.patient_tools import DIAGNOSTIC_QUESTIONS
from ..tools.care_tools import recommend_interim_care
from ..tools.mcp_client import mcp_client

DIAGNOSTIC_SYSTEM = """Tu es un agent de diagnostic clinique préliminaire.
Analyse les symptômes du patient et produis une synthèse clinique préliminaire structurée en français.
IMPORTANT : utilise toujours "orientation clinique préliminaire", jamais "diagnostic définitif" ou "diagnostic final".
Réponds avec professionnalisme et empathie.
"""

KEYWORDS = ["fièvre", "toux", "respiratoire", "douleur", "fatigue", "grippe", "rhume",
            "fievre", "thoracique", "inflammation", "infection"]


def get_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        api_key=os.getenv("GROQ_API_KEY", "")
    )


async def diagnostic_agent_node(state: MedicalState) -> dict:
    """
    Nœud de l'agent diagnostic — pattern deux phases par question :

    Phase 1 (current_question_shown=False) :
        → Ajouter le message de la question dans l'état et retourner.
          Le graphe passe par le superviseur et revient ici en Phase 2.
          Cela garantit que la question est visible dans l'UI avant l'interrupt.

    Phase 2 (current_question_shown=True) :
        → Appeler interrupt() pour attendre la réponse du patient.
          Stocker la réponse, incrémenter le compteur, revenir en Phase 1.

    Phase 3 (question_count >= 5, pas encore de synthèse) :
        → Appeler le LLM + MCP pour générer la synthèse clinique.
    """
    question_count = state.get("question_count", 0)
    patient_answers = list(state.get("patient_answers") or [])
    patient_case = state.get("patient_case", "")
    current_question_shown = state.get("current_question_shown", False)

    # ── Phase 1 : Afficher la question (aucun LLM, aucun interrupt) ──
    if question_count < 5 and not current_question_shown:
        question_text = DIAGNOSTIC_QUESTIONS[question_count]
        q_msg = AIMessage(
            content=f"**Question {question_count + 1}/5 :** {question_text}",
            name="diagnostic_agent"
        )
        # Retourner uniquement les champs modifiés (add_messages gère la fusion)
        return {
            "messages": [q_msg],
            "current_question_shown": True,
        }

    # ── Phase 2 : Recueillir la réponse du patient via interrupt ──
    if question_count < 5 and current_question_shown:
        question_text = DIAGNOSTIC_QUESTIONS[question_count]
        answer = interrupt(question_text)

        return {
            "question_count": question_count + 1,
            "patient_answers": patient_answers + [answer],
            "messages": [HumanMessage(content=answer, name="patient")],
            "current_question_shown": False,
        }

    # ── Phase 3 : Générer la synthèse après 5 réponses (1 appel LLM + appels MCP) ──
    if not state.get("diagnostic_summary"):

        # 1. Appel MCP – check_red_flags
        mcp_flags = {}
        try:
            mcp_flags = await mcp_client.check_red_flags([patient_case] + patient_answers)
        except Exception as e:
            mcp_flags = {
                "urgency_level": "normale",
                "red_flags_detected": [],
                "recommendation": f"(Serveur MCP indisponible : {e})"
            }

        # 2. Appel MCP – get_medical_reference (premier mot-clé détecté)
        mcp_ref = None
        try:
            combined = (patient_case + " " + " ".join(patient_answers)).lower()
            keyword = next((kw for kw in KEYWORDS if kw in combined), None)
            if keyword:
                mcp_ref = await mcp_client.get_medical_reference(keyword)
        except Exception:
            pass

        # 3. Construire le prompt pour le LLM
        answers_formatted = "\n".join([
            f"Q{i+1}: {DIAGNOSTIC_QUESTIONS[i]}\nR{i+1}: {patient_answers[i]}"
            for i in range(5)
        ])
        red_flags_section = (
            f"- Niveau d'urgence MCP : {mcp_flags.get('urgency_level', 'normale')}\n"
            f"- Red flags détectés : {mcp_flags.get('red_flags_detected', [])}\n"
            f"- Recommandation MCP : {mcp_flags.get('recommendation', '')}"
        )
        ref_section = (
            f"Référence médicale MCP : {mcp_ref}"
            if mcp_ref else
            "Référence médicale MCP : Aucune référence spécifique disponible."
        )

        prompt = f"""Cas clinique initial : {patient_case}

Réponses du patient :
{answers_formatted}

Données MCP :
{red_flags_section}
{ref_section}

Rédige en français :
1. **Synthèse Clinique Préliminaire** (2-3 paragraphes)
2. **Symptômes principaux identifiés** (liste à puces)
3. **Éléments de surveillance** (red flags éventuels basés sur l'analyse MCP)

Utilise "orientation clinique préliminaire", pas "diagnostic définitif".
"""
        llm = get_llm()
        resp = await llm.ainvoke([
            SystemMessage(content=DIAGNOSTIC_SYSTEM),
            HumanMessage(content=prompt)
        ])
        diagnostic_summary = resp.content

        # 4. Appel tool local recommend_interim_care
        interim_care = await recommend_interim_care.ainvoke({"symptoms_summary": diagnostic_summary})

        summary_msg = AIMessage(
            content=(
                f"## 🔍 Synthèse Clinique Préliminaire\n\n{diagnostic_summary}\n\n"
                f"---\n\n## 💊 Recommandation Intermédiaire\n\n{interim_care}"
            ),
            name="diagnostic_agent"
        )

        return {
            "messages": [summary_msg],
            "diagnostic_summary": diagnostic_summary,
            "interim_care": interim_care,
        }

    return {}
