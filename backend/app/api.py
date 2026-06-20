import uuid
import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver
from dotenv import load_dotenv

from app.graph import build_graph

load_dotenv()

# Graphe FastAPI avec MemorySaver (persistance par thread_id pour les sessions patient)
_memory = MemorySaver()
graph = build_graph(checkpointer=_memory)

app = FastAPI(title="MedAgent API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Base de données en mémoire pour le statut des sessions
sessions = {}


class StartSessionRequest(BaseModel):
    patient_name: Optional[str] = "Patient Anonyme"


class StartConsultationRequest(BaseModel):
    thread_id: str
    patient_case: str


class ResumeConsultationRequest(BaseModel):
    thread_id: str
    user_input: str
    input_type: str


async def sync_session_from_graph(tid: str):
    """Récupère l'état courant du graphe LangGraph et met à jour la session en mémoire."""
    s = sessions[tid]
    if s["status"] == "init":
        return

    config = {"configurable": {"thread_id": tid}}
    state_info = await graph.aget_state(config)
    val = state_info.values

    # Traduire l'historique des messages LangGraph en format compatible avec le frontend
    messages = []
    for msg in val.get("messages", []):
        name = getattr(msg, "name", "")
        if name == "patient":
            role = "patient"
        elif name == "diagnostic_agent":
            role = "diagnostic_agent"
        elif name in ["physician", "physician_review"]:
            role = "physician"
        elif name == "report_agent":
            role = "report_agent"
        else:
            role = "patient" if isinstance(msg, HumanMessage) else "diagnostic_agent"

        messages.append({"role": role, "content": msg.content})

    s["messages"] = messages
    s["patient_case"] = val.get("patient_case", "")
    s["answers"] = list(val.get("patient_answers") or [])
    s["diagnostic_summary"] = val.get("diagnostic_summary", "")
    s["interim_care"] = val.get("interim_care", "")
    s["physician_treatment"] = val.get("physician_treatment", "")
    s["final_report"] = val.get("final_report", "")

    # Déterminer le statut en combinant les valeurs de l'état ET les tâches suivantes
    next_tasks = state_info.next  # nœud(s) en attente d'exécution (vide si graphe terminé)
    has_summary = bool(s["diagnostic_summary"])
    has_treatment = bool(s["physician_treatment"])
    has_report = bool(s["final_report"])
    question_count = len(s["answers"])

    if has_report:
        s["status"] = "completed"
    elif has_summary and has_treatment and not has_report:
        # Traitement médecin reçu mais rapport pas encore généré (cas transitoire)
        s["status"] = "generating_report"
    elif has_summary and not has_treatment:
        # En attente de la saisie du médecin (physician_review interrompu)
        s["status"] = "awaiting_physician"
    else:
        # Toujours en phase de questionnement (< 5 réponses ou synthèse en cours)
        s["status"] = "questioning"


@app.get("/")
async def root():
    return {"message": "MedAgent API running", "docs": "/docs"}


@app.post("/sessions/start")
async def start_session(req: StartSessionRequest):
    tid = str(uuid.uuid4())
    sessions[tid] = {
        "patient_name": req.patient_name,
        "patient_case": "",
        "answers": [],
        "messages": [],
        "diagnostic_summary": "",
        "interim_care": "",
        "physician_treatment": "",
        "final_report": "",
        "status": "init",
    }
    return {"thread_id": tid, "patient_name": req.patient_name}


@app.post("/consultation/start")
async def start_consultation(req: StartConsultationRequest):
    tid = req.thread_id
    if tid not in sessions:
        raise HTTPException(404, "Session non trouvée")
    
    s = sessions[tid]
    s["patient_case"] = req.patient_case
    s["status"] = "questioning"

    config = {"configurable": {"thread_id": tid}}
    initial_state = {
        "messages": [HumanMessage(content=req.patient_case, name="patient")],
        "patient_case": req.patient_case,
        "question_count": 0,
        "patient_answers": [],
        "diagnostic_summary": "",
        "interim_care": "",
        "physician_treatment": "",
        "final_report": "",
    }

    try:
        # Lancement du graphe
        await graph.ainvoke(initial_state, config)
    except Exception as e:
        raise HTTPException(500, f"Erreur lors du démarrage du graphe : {str(e)}")

    await sync_session_from_graph(tid)
    return _fmt(tid)


@app.post("/consultation/resume")
async def resume_consultation(req: ResumeConsultationRequest):
    tid = req.thread_id
    if tid not in sessions:
        raise HTTPException(404, "Session non trouvée")
    
    config = {"configurable": {"thread_id": tid}}

    try:
        # Reprendre le graphe en lui passant la valeur saisie par l'utilisateur
        await graph.ainvoke(Command(resume=req.user_input), config)
    except Exception as e:
        raise HTTPException(500, f"Erreur lors de la reprise du graphe : {str(e)}")

    await sync_session_from_graph(tid)
    return _fmt(tid)


@app.get("/consultation/{thread_id}")
async def get_consultation(thread_id: str):
    if thread_id not in sessions:
        raise HTTPException(404, "Consultation non trouvée")
    await sync_session_from_graph(thread_id)
    return _fmt(thread_id)


@app.get("/consultation/{thread_id}/report")
async def get_report(thread_id: str):
    if thread_id not in sessions:
        raise HTTPException(404, "Session non trouvée")
    
    await sync_session_from_graph(thread_id)
    s = sessions[thread_id]
    
    if not s["final_report"]:
        raise HTTPException(404, "Rapport non encore généré")
        
    return {
        "thread_id": thread_id,
        "final_report": s["final_report"],
        "diagnostic_summary": s["diagnostic_summary"],
        "physician_treatment": s["physician_treatment"],
        "interim_care": s["interim_care"],
    }


def _fmt(tid: str) -> dict:
    s = sessions[tid]
    return {
        "thread_id": tid,
        "status": s["status"],
        "question_count": len(s["answers"]),
        "messages": s["messages"],
        "state": {
            "has_diagnostic_summary": bool(s["diagnostic_summary"]),
            "has_physician_treatment": bool(s["physician_treatment"]),
            "has_final_report": bool(s["final_report"]),
            "interim_care": s["interim_care"],
        }
    }
