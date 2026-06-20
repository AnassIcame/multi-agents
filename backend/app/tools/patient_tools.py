from langchain_core.tools import tool

DIAGNOSTIC_QUESTIONS = [
    "Quels sont vos symptômes principaux actuellement ?",
    "Depuis combien de temps ressentez-vous ces symptômes ?",
    "Avez-vous de la fièvre, des frissons ou des sueurs nocturnes ?",
    "Avez-vous des antécédents médicaux importants ou des allergies connues ?",
    "Prenez-vous actuellement des médicaments ? Si oui, lesquels ?"
]


@tool
def ask_patient(question_index: int) -> str:
    """Retourne la question à poser au patient selon l'index (0-4)."""
    if 0 <= question_index < len(DIAGNOSTIC_QUESTIONS):
        return DIAGNOSTIC_QUESTIONS[question_index]
    return "Toutes les questions ont été posées."


@tool
def get_all_questions() -> list[str]:
    """Retourne la liste complète des 5 questions diagnostiques."""
    return DIAGNOSTIC_QUESTIONS
