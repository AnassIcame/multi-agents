from typing import Annotated, Optional
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages


class MedicalState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    next: Literal[
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH"
    ]
    # Patient info
    patient_case: str
    question_count: int
    patient_answers: list[str]

    # Clinical outputs
    interim_care: str
    diagnostic_summary: str

    # Physician
    physician_treatment: str

    # Final
    final_report: str
    thread_id: Optional[str]

    # Phase tracking (two-phase interrupt pattern)
    # Ensures the question/prompt is in state BEFORE the interrupt fires
    current_question_shown: bool
    physician_prompt_shown: bool
