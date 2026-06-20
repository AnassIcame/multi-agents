"""
Serveur MCP (Model Context Protocol) pour les outils médicaux.
Expose des outils utilisables par les agents LangGraph.
"""
import json
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Any

app = FastAPI(title="MCP Medical Server", version="1.0.0")

# --- Base de données médicale simplifiée ---
with open("data/medical_references.json", "r", encoding="utf-8") as f:
    MEDICAL_REFERENCES = json.load(f)

RED_FLAGS = [
    "douleur thoracique",
    "difficultés respiratoires",
    "confusion",
    "perte de conscience",
    "paralysie",
    "vision double",
    "fièvre > 40",
    "sang dans les urines",
    "vomissements de sang",
    "douleur abdominale intense"
]


class ToolRequest(BaseModel):
    arguments: dict[str, Any]


@app.post("/tools/get_medical_reference")
async def get_medical_reference(request: ToolRequest):
    """Retourne une référence médicale pour un symptôme donné."""
    symptom = request.arguments.get("symptom", "").lower()
    
    for key, ref in MEDICAL_REFERENCES.items():
        if key in symptom or symptom in key:
            return {"reference": ref, "symptom": symptom}
    
    return {
        "reference": "Aucune référence spécifique trouvée. Consultation médicale recommandée.",
        "symptom": symptom
    }


@app.post("/tools/check_red_flags")
async def check_red_flags(request: ToolRequest):
    """Vérifie la présence de red flags médicaux dans les symptômes."""
    symptoms = request.arguments.get("symptoms", [])
    symptoms_text = " ".join(symptoms).lower()
    
    found_flags = [flag for flag in RED_FLAGS if flag in symptoms_text]
    
    urgency = "haute" if len(found_flags) > 0 else "normale"
    
    return {
        "red_flags_detected": found_flags,
        "urgency_level": urgency,
        "recommendation": (
            "🚨 CONSULTATION URGENTE recommandée en raison des red flags détectés."
            if found_flags else
            "✅ Aucun red flag détecté. Suivi médical standard recommandé."
        )
    }


@app.get("/tools")
async def list_tools():
    """Liste les outils disponibles."""
    return {
        "tools": [
            {
                "name": "get_medical_reference",
                "description": "Retourne une référence médicale pour un symptôme",
                "parameters": {"symptom": "string"}
            },
            {
                "name": "check_red_flags",
                "description": "Vérifie la présence de red flags médicaux",
                "parameters": {"symptoms": "list[string]"}
            }
        ]
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "MCP Medical Server"}


if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8001, reload=True)
