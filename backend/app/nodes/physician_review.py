from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import interrupt
from ..state import MedicalState


def physician_review_node(state: MedicalState) -> dict:
    """
    Nœud Human-in-the-Loop — pattern deux phases :

    Phase 1 (physician_prompt_shown=False) :
        → Ajouter le message de présentation au médecin dans l'état et retourner.
          Cela garantit que la synthèse est visible dans l'UI avant l'interrupt.

    Phase 2 (physician_prompt_shown=True) :
        → Appeler interrupt() pour attendre la saisie du traitement.
          Stocker le traitement et retourner.
    """
    diagnostic_summary = state.get("diagnostic_summary", "")
    interim_care = state.get("interim_care", "")
    physician_prompt_shown = state.get("physician_prompt_shown", False)

    # ── Phase 1 : Afficher le prompt médecin (aucun interrupt) ──
    if not physician_prompt_shown:
        physician_prompt = AIMessage(
            content=f"""## 👨‍⚕️ Revue Médecin Traitant - Action Requise

**Synthèse Clinique Préliminaire :**
{diagnostic_summary}

**Recommandation Intermédiaire Générée :**
{interim_care}

---
*En tant que médecin traitant, veuillez proposer votre traitement ou conduite à tenir avant la génération du rapport final.*
""",
            name="physician_review"
        )
        return {
            "messages": [physician_prompt],
            "physician_prompt_shown": True,
        }

    # ── Phase 2 : Recueillir le traitement via interrupt ──
    treatment = interrupt("Veuillez saisir votre traitement ou conduite à tenir.")
    return {
        "messages": [HumanMessage(content=treatment, name="physician")],
        "physician_treatment": treatment,
        "physician_prompt_shown": False,
    }
