# 🏥 MedAgent — Système Multi-Agents d'Orientation Clinique

> Projet académique — Pr. Mohamed YOUSSFI  
> ⚠️ Ce système ne remplace pas une consultation médicale.

## 📐 Architecture

```
medical-multiagent/
├── backend/
│   ├── app/
│   │   ├── state.py              # MedicalState (TypedDict LangGraph)
│   │   ├── graph.py              # Compilation du graphe LangGraph
│   │   ├── api.py                # FastAPI (endpoints REST)
│   │   ├── nodes/
│   │   │   ├── supervisor.py     # Orchestrateur
│   │   │   ├── diagnostic_agent.py  # Agent diagnostique (5 questions)
│   │   │   ├── physician_review.py  # Human-in-the-Loop médecin
│   │   │   └── report_agent.py   # Génération rapport final
│   │   └── tools/
│   │       ├── patient_tools.py  # Questions diagnostiques (tool)
│   │       ├── care_tools.py     # Recommandation intermédiaire (tool)
│   │       └── mcp_client.py     # Client MCP
│   ├── langgraph.json            # Config LangGraph Studio
│   ├── Dockerfile
│   └── requirements.txt
├── mcp_server/
│   ├── server.py                 # Serveur MCP (outils médicaux)
│   └── data/
│       └── medical_references.json
├── frontend/
│   └── src/
│       ├── App.js                # Application React (4 écrans)
│       ├── App.css               # Styles thème médical sombre
│       └── services/api.js       # Appels API
├── docker-compose.yml
└── README.md
```

## 🔄 Workflow LangGraph

```
START
  │
  ▼
Supervisor ──► diagnostic_agent (5 questions via tool ask_patient)
  │                │
  │            ◄───┘ (boucle jusqu'à 5 réponses)
  │
  ▼
Supervisor ──► diagnostic_agent (synthèse + recommend_interim_care)
  │
  ▼
Supervisor ──► physician_review [⏸ INTERRUPT — Human-in-the-Loop]
  │                │
  │            médecin saisit le traitement
  │
  ▼
Supervisor ──► report_agent (rapport final structuré)
  │
  ▼
Supervisor ──► END
```

## 🚀 Installation & Lancement

### Prérequis
- Python 3.11+
- Node.js 18+
- Clé API OpenAI

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configurer l'environnement
cp .env.example .env
# Éditez .env et ajoutez OPENAI_API_KEY=sk-...

python main.py
# API disponible sur http://localhost:8000
```

### 2. Serveur MCP

```bash
cd mcp_server
pip install fastapi uvicorn httpx
python server.py
# MCP disponible sur http://localhost:8001
```

### 3. Frontend React

```bash
cd frontend
npm install
npm start
# Interface sur http://localhost:3000
```

### 4. Docker (tout en un)

```bash
cp backend/.env.example backend/.env
# Éditez backend/.env

docker-compose up --build
```

## 🧪 LangGraph Studio

```bash
cd backend
pip install "langgraph-cli[inmem]"
langgraph dev
# Ouvrir https://smith.langchain.com/studio/?baseUrl=http://localhost:2024
```

## 📡 API FastAPI

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/sessions/start` | Créer une session |
| POST | `/consultation/start` | Démarrer avec le cas patient |
| POST | `/consultation/resume` | Continuer (réponse patient ou médecin) |
| GET | `/consultation/{thread_id}` | État courant |
| GET | `/consultation/{thread_id}/report` | Rapport final |

**Docs Swagger** : http://localhost:8000/docs

### Exemple d'utilisation

```bash
# 1. Créer session
curl -X POST http://localhost:8000/sessions/start \
  -H "Content-Type: application/json" \
  -d '{"patient_name": "Jean Dupont"}'

# 2. Démarrer consultation
curl -X POST http://localhost:8000/consultation/start \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "<ID>", "patient_case": "Fièvre depuis 3 jours, toux..."}'

# 3. Répondre aux questions
curl -X POST http://localhost:8000/consultation/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "<ID>", "user_input": "J'\''ai 39°C de fièvre", "input_type": "patient_answer"}'

# 4. Traitement médecin (après 5 questions)
curl -X POST http://localhost:8000/consultation/resume \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "<ID>", "user_input": "Paracétamol 1g toutes les 8h, repos, réévaluation 48h", "input_type": "physician_treatment"}'
```

## 🎭 Jeux de tests

| Cas | Scénario |
|-----|----------|
| Cas 1 | Syndrome respiratoire simple (toux, fièvre modérée) |
| Cas 2 | Red flags (douleur thoracique + dyspnée) |
| Cas 3 | Cas bénin (fatigue légère) |

## 🖥️ Écrans Frontend

1. **Cas patient** — Saisie du nom et du motif de consultation
2. **Questions/Réponses** — Interface de chat avec l'agent diagnostique (5 questions)
3. **Revue médecin** — Écran Human-in-the-Loop pour la validation médicale
4. **Rapport final** — Affichage du rapport structuré avec option impression

## 🛡️ Cadre éthique

- Aucun diagnostic définitif n'est émis
- Tous les rapports incluent : *"Ce système ne remplace pas une consultation médicale"*
- Terminologie utilisée : *orientation clinique préliminaire*, *synthèse clinique*
- Projet à usage académique exclusivement

## ✅ Critères remplis

- [x] LangGraph avec Supervisor
- [x] Deux agents métiers (DiagnosticAgent, ReportAgent)
- [x] Human-in-the-Loop (PhysicianReview)
- [x] 5 questions via tool `ask_patient`
- [x] Tool `recommend_interim_care`
- [x] Intégration MCP (get_medical_reference, check_red_flags)
- [x] API FastAPI (5 endpoints)
- [x] Frontend React (4 écrans)
- [x] LangGraph Studio (langgraph.json)
- [x] Docker / docker-compose (bonus)
- [x] README complet

## 📊 Critères d'évaluation

| Critère | Points |
|---------|--------|
| Architecture et conception | /20 |
| LangGraph | /20 |
| Agents et tools | /20 |
| FastAPI | /15 |
| Frontend | /15 |
| Documentation | /10 |
