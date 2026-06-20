"""
Script de validation asynchrone du graphe LangGraph.
Exécute le workflow complet avec les interruptions patient et médecin.
Lancez avec : python -m app.test_graph
"""
import os
import sys
import asyncio
from dotenv import load_dotenv

# Forcer UTF-8 sur stdout pour éviter les plantages avec les émojis sous Windows
sys.stdout.reconfigure(encoding='utf-8')

from langchain_core.messages import HumanMessage, AIMessage
from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver

# Charger l'environnement
load_dotenv()

# Importer le graphe après avoir chargé l'environnement
from app.graph import build_graph

_memory = MemorySaver()
graph = build_graph(checkpointer=_memory)


async def run_full_test():
    print("=== 🔬 DEMARRAGE DU TEST DE WORKFLOW MEDICAL ===\n")

    thread_id = "test-thread-async-001"
    config = {"configurable": {"thread_id": thread_id}}

    # Cas initial
    initial_state = {
        "messages": [HumanMessage(content="Patient de 30 ans souffrant de fievre et toux seche depuis 3 jours", name="patient")],
        "patient_case": "Patient de 30 ans souffrant de fievre et toux seche depuis 3 jours",
        "question_count": 0,
        "patient_answers": [],
    }

    # Réponses simulées du patient pour les 5 questions successives
    simulated_answers = [
        "Toux seche et fievre moderee.",  # R1
        "Depuis environ 3 jours.",         # R2
        "Fievre autour de 38.5C avec quelques frissons.",  # R3
        "Aucun antecedent medical ni allergie.",  # R4
        "Je n'ai pris aucun medicament pour le moment."  # R5
    ]

    # ── Étape 1 : Lancement initial (doit poser Question 1 et s'interrompre) ──
    print("▶ [Step 1] : Demarrage de la consultation...")
    state_values = await graph.ainvoke(initial_state, config)
    
    # Récupérer le dernier message (normalement la Question 1 de l'agent)
    last_msg = state_values["messages"][-1]
    print(f"[{getattr(last_msg, 'name', 'agent')}] : {last_msg.content}\n")

    # ── Étape 2 : Boucle de questions/réponses (1 à 5) ──
    for i, ans in enumerate(simulated_answers):
        print(f"▶ [Step 2.{i+1}] : Envoi de la reponse patient : '{ans}'")
        state_values = await graph.ainvoke(Command(resume=ans), config)
        
        last_msg = state_values["messages"][-1]
        # Si c'est la 5ème réponse, le graphe va générer la synthèse clinique et s'arrêter au médecin
        if i < 4:
            print(f"[{getattr(last_msg, 'name', 'agent')}] : {last_msg.content}\n")
        else:
            print("--- Questions terminees. Synthese clinique generee. ---")
            print(f"[{getattr(last_msg, 'name', 'agent')}] :\n{last_msg.content}\n")

    # Vérification que la synthèse est bien enregistrée
    diagnostic_summary = state_values.get("diagnostic_summary", "")
    print(f"✓ -> Synthese enregistree en State : {bool(diagnostic_summary)} ({len(diagnostic_summary)} caracteres)")
    print(f"✓ -> Recommandations intermediaires en State : {bool(state_values.get('interim_care', ''))}\n")

    # ── Étape 3 : Revue du Médecin Traitant (Human-in-the-Loop) ──
    physician_treatment = "Prendre du Paracetamol 1g toutes les 8h si fievre > 38.5C. Repos complet, bonne hydratation. Consulter si gene respiratoire."
    print(f"▶ [Step 3] : Envoi des instructions du medecin : '{physician_treatment}'")
    state_values = await graph.ainvoke(Command(resume=physician_treatment), config)
    
    last_msg = state_values["messages"][-1]
    print("--- Rapport final genere par report_agent ---")
    print(f"[{getattr(last_msg, 'name', 'agent')}] :\n{last_msg.content}\n")

    # Vérifications finales
    print("=== 📊 BILAN DE VÉRIFICATION DE L'ÉTAT DU GRAPHE ===")
    print(f"Patient Case         : {state_values.get('patient_case')}")
    print(f"Answers count        : {len(state_values.get('patient_answers', []))}/5")
    print(f"Diagnostic Summary   : {bool(state_values.get('diagnostic_summary'))}")
    print(f"Physician Treatment  : {state_values.get('physician_treatment')}")
    print(f"Final Report size    : {len(state_values.get('final_report', ''))} caracteres")
    print(f"Mentions legales OK  : {'ne remplace pas une consultation' in state_values.get('final_report', '')}")
    print("\n=== 🎉 TEST COMPLÉTÉ AVEC SUCCÈS ! ===")


if __name__ == "__main__":
    # S'assurer que le script s'exécute correctement de manière asynchrone
    asyncio.run(run_full_test())
