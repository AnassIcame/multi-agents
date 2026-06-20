from ..state import MedicalState


def supervisor_node(state: MedicalState) -> dict:
    """
    Orchestrateur du workflow médical.

    Logique de routage :
    1. Si le rapport final est disponible → FINISH
    2. Si la synthèse ET le traitement médecin existent → report_agent
    3. Si la synthèse existe sans traitement → physician_review
    4. Sinon (< 5 questions ou synthèse manquante) → diagnostic_agent
    """
    final_report = state.get("final_report", "")
    physician_treatment = state.get("physician_treatment", "")
    diagnostic_summary = state.get("diagnostic_summary", "")

    if final_report:
        next_step = "FINISH"
    elif diagnostic_summary and physician_treatment:
        next_step = "report_agent"
    elif diagnostic_summary and not physician_treatment:
        next_step = "physician_review"
    else:
        # Pas encore de synthèse → diagnostic_agent (questions ou génération synthèse)
        next_step = "diagnostic_agent"

    return {"next": next_step}
