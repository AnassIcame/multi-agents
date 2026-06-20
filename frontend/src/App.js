import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { startSession, startConsultation, resumeConsultation, getReport } from './services/api';
import './App.css';

const STEPS = ['Cas patient', 'Questions', 'Médecin', 'Rapport'];

export default function App() {
  const [screen, setScreen] = useState(0);
  const [threadId, setThreadId] = useState(null);
  const [patientName, setPatientName] = useState('');
  const [patientCase, setPatientCase] = useState('');
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState('');
  const [questionCount, setQuestionCount] = useState(0);
  const [answer, setAnswer] = useState('');
  const [physicianInput, setPhysicianInput] = useState('');
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingMsg, setLoadingMsg] = useState('');
  const [error, setError] = useState('');
  const bottomRef = useRef(null);
  const reportRef = useRef(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, loading]);

  const err = (e) => { setError(e.response?.data?.detail || e.message || 'Erreur'); setLoading(false); setLoadingMsg(''); };

  const process = (data, tid) => {
    setMessages(data.messages || []);
    setStatus(data.status || '');
    setQuestionCount(data.question_count || 0);
    setLoading(false); setLoadingMsg('');
    if (data.status === 'awaiting_physician') setScreen(2);
    else if (data.status === 'completed' || data.status === 'generating_report') doReport(tid || threadId);
  };

  const doReport = async (tid) => {
    try { const r = await getReport(tid); setReport(r.data); setScreen(3); }
    catch (e) { err(e); }
    setLoading(false); setLoadingMsg('');
  };

  const handleStart = async () => {
    if (!patientCase.trim()) return;
    setLoading(true); setLoadingMsg('Initialisation...'); setError('');
    try {
      const s = await startSession(patientName || 'Patient');
      const tid = s.data.thread_id;
      setThreadId(tid);
      const r = await startConsultation(tid, patientCase);
      process(r.data, tid); setScreen(1);
    } catch (e) { err(e); }
  };

  const handleAnswer = async () => {
    if (!answer.trim() || loading) return;
    const val = answer; setAnswer(''); setLoading(true);
    setLoadingMsg(questionCount + 1 < 5 ? 'Question suivante...' : 'Analyse des symptômes en cours (15-20s)...');
    setError('');
    try { const r = await resumeConsultation(threadId, val, 'patient_answer'); process(r.data, threadId); }
    catch (e) { err(e); }
  };

  const handlePhysician = async () => {
    if (!physicianInput.trim() || loading) return;
    setLoading(true); setLoadingMsg('Génération du rapport final...'); setError('');
    try { const r = await resumeConsultation(threadId, physicianInput, 'physician_treatment'); process(r.data, threadId); }
    catch (e) { err(e); }
  };

  const reset = () => {
    setScreen(0); setThreadId(null); setMessages([]); setReport(null);
    setPatientCase(''); setPatientName(''); setQuestionCount(0);
    setStatus(''); setError(''); setAnswer(''); setPhysicianInput('');
  };

  // ── Impression ──────────────────────────────────────────────
  const handlePrint = () => {
    window.print();
  };

  // ── Téléchargement PDF via html2pdf ─────────────────────────
  const handleDownloadPDF = async () => {
    if (!reportRef.current) return;
    const { default: html2pdf } = await import('html2pdf.js');

    // Cloner le nœud et forcer les couleurs pour le PDF
    const clone = reportRef.current.cloneNode(true);
    clone.style.cssText = `
      background: #ffffff !important;
      color: #111111 !important;
      font-family: Inter, Arial, sans-serif;
      padding: 20px;
      width: 750px;
    `;
    // Forcer toutes les couleurs en noir
    clone.querySelectorAll('*').forEach(el => {
      el.style.color = '#111111';
      el.style.background = 'transparent';
    });
    // Titres en bleu médical
    clone.querySelectorAll('h1, h2').forEach(el => {
      el.style.color = '#1B5FA8';
    });
    // Logo en bleu
    clone.querySelectorAll('.pdf-header-logo').forEach(el => {
      el.style.color = '#1B5FA8';
      el.style.fontWeight = '700';
    });
    // Ligne de séparation header
    clone.querySelectorAll('.pdf-header').forEach(el => {
      el.style.borderBottom = '2px solid #1B5FA8';
      el.style.paddingBottom = '16px';
      el.style.marginBottom = '24px';
      el.style.display = 'flex';
      el.style.justifyContent = 'space-between';
    });
    // Boîte légale
    clone.querySelectorAll('.legal-box-print').forEach(el => {
      el.style.background = '#FEF6E4';
      el.style.color = '#8A5C0A';
      el.style.border = '1px solid rgba(138,92,10,0.3)';
      el.style.padding = '12px';
      el.style.borderRadius = '6px';
      el.style.marginTop = '20px';
    });

    document.body.appendChild(clone);

    const opt = {
      margin: [10, 10, 10, 10],
      filename: `rapport-medical-${patientName || 'patient'}-${new Date().toISOString().slice(0,10)}.pdf`,
      image: { type: 'jpeg', quality: 0.98 },
      html2canvas: { scale: 2, useCORS: true, backgroundColor: '#ffffff' },
      jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
    };

    await html2pdf().set(opt).from(clone).save();
    document.body.removeChild(clone);
  };

  return (
    <div className="app">
      {/* ── Print styles injectés ── */}
      <style>{`
        @media print {
          .header, .stepper, .report-actions, .legal-box, .no-print { display: none !important; }
          .report-page { border: none !important; box-shadow: none !important; max-width: 100% !important; }
          .report-body-wrap { padding: 0 !important; }
          body { background: white !important; color: black !important; }
          .report-body h1, .report-body h2 { color: #1B5FA8 !important; }
        }
      `}</style>

      {/* ── Header ── */}
      <header className="header no-print">
        <div className="header-left">
          <div className="logo-mark">✚</div>
          <span className="logo-text">Med<span>Agent</span></span>
          <div className="header-divider" />
          <span className="header-subtitle">Orientation Clinique Préliminaire</span>
        </div>
        <nav className="stepper">
          {STEPS.map((label, i) => {
            if (i > screen) return null;
            return (
              <React.Fragment key={i}>
                {i > 0 && <div className="step-connector done" />}
                <div className={`step-item ${screen === i ? 'active' : 'done'}`}>
                  <div className="step-num">{screen > i ? '✓' : i + 1}</div>
                  <span>{label}</span>
                </div>
              </React.Fragment>
            );
          })}
          {screen < STEPS.length - 1 && (
            <>
              <div className="step-connector" />
              <div className="step-item upcoming">
                <div className="step-num">{screen + 2}</div>
                <span>{STEPS[screen + 1]}</span>
              </div>
            </>
          )}
        </nav>
      </header>

      <main className="main">
        {error && <div className="error-bar">⚠ {error}</div>}

        {/* ── Écran 0 ── */}
        {screen === 0 && (
          <div className="intake-card fade">
            <div className="intake-header">
              <h2>Nouveau Cas Patient</h2>
              <p>Renseignez les informations initiales pour démarrer l'orientation clinique.</p>
            </div>
            <div className="intake-body">
              <div className="field">
                <label>Nom du patient</label>
                <input className="input" placeholder="ex : Jean Martin (optionnel)"
                  value={patientName} onChange={e => setPatientName(e.target.value)} />
              </div>
              <div className="field">
                <label>Motif de consultation *</label>
                <textarea className="textarea" rows={5}
                  placeholder="Décrivez le cas clinique initial : symptômes, durée, contexte..."
                  value={patientCase} onChange={e => setPatientCase(e.target.value)} />
              </div>
              <button className="btn btn-primary btn-full"
                onClick={handleStart} disabled={loading || !patientCase.trim()}>
                {loading ? <><span className="spin" /> {loadingMsg}</> : '→ Démarrer la consultation'}
              </button>
            </div>
          </div>
        )}

        {/* ── Écran 1 ── */}
        {screen === 1 && (
          <div className="consult-layout fade">
            <div className="chat-card">
              <div className="chat-topbar">
                <div className="agent-badge">
                  <div className="agent-dot" />
                  Agent Diagnostic
                </div>
                <span className="q-badge">{Math.min(questionCount + 1, 5)} / 5 questions</span>
              </div>
              <div className="messages">
                {messages.map((m, i) => {
                  const isAgent = m.role === 'diagnostic_agent';
                  const isPatient = m.role === 'patient';
                  return (
                    <div key={i} className={`msg ${isPatient ? 'patient' : ''}`}>
                      <div className={`msg-icon ${isAgent ? 'agent' : isPatient ? 'patient-ic' : 'doc'}`}>
                        {isAgent ? '✚' : isPatient ? '👤' : '👨‍⚕️'}
                      </div>
                      <div className={`bubble ${isAgent ? 'agent' : isPatient ? 'patient-b' : ''}`}>
                        <ReactMarkdown>{m.content}</ReactMarkdown>
                      </div>
                    </div>
                  );
                })}
                {loading && (
                  <div className="msg">
                    <div className="msg-icon agent">✚</div>
                    <div className="bubble agent loading"><span className="spin-sm" /> {loadingMsg}</div>
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
              {!loading && questionCount < 5 && (
                <div className="chat-input-row">
                  <input className="input" placeholder="Votre réponse…"
                    value={answer} onChange={e => setAnswer(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && handleAnswer()} autoFocus />
                  <button className="btn btn-primary" onClick={handleAnswer} disabled={!answer.trim()}>Envoyer</button>
                </div>
              )}
            </div>
            <div className="sidebar">
              <div className="side-card">
                <h4>📋 Cas initial</h4>
                <p>{patientCase}</p>
              </div>
              <div className="side-card">
                <h4>📊 Progression</h4>
                <div className="progress-row">
                  {Array.from({length: 5}).map((_, i) => (
                    <div key={i} className={`prog-dot ${i < questionCount ? 'done' : ''}`} />
                  ))}
                </div>
                <span className="prog-label">{questionCount}/5 réponses</span>
              </div>
              <div className="side-card">
                <h4>ℹ️ Instructions</h4>
                <p>Répondez aux 5 questions. Une synthèse clinique sera générée automatiquement.</p>
              </div>
            </div>
          </div>
        )}

        {/* ── Écran 2 ── */}
        {screen === 2 && (
          <div className="consult-layout fade">
            <div className="chat-card">
              <div className="chat-topbar">
                <div className="agent-badge">
                  <div className="agent-dot physician-dot" />
                  Revue Médecin Traitant
                </div>
                <span className="hitl-badge">Human-in-the-Loop</span>
              </div>
              <div className="messages">
                {messages.filter(m => ['diagnostic_agent','physician_review','physician'].includes(m.role)).map((m, i) => {
                  const isDoc = m.role === 'physician' || m.role === 'physician_review';
                  return (
                    <div key={i} className="msg">
                      <div className={`msg-icon ${isDoc ? 'doc' : 'agent'}`}>{isDoc ? '👨‍⚕️' : '✚'}</div>
                      <div className={`bubble ${isDoc ? '' : 'agent'}`}>
                        <ReactMarkdown>{m.content}</ReactMarkdown>
                      </div>
                    </div>
                  );
                })}
                {loading && (
                  <div className="msg">
                    <div className="msg-icon agent">✚</div>
                    <div className="bubble agent loading"><span className="spin-sm" /> {loadingMsg}</div>
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
              {!loading && (
                <div className="physician-form">
                  <label>Traitement ou conduite à tenir</label>
                  <textarea className="textarea" rows={4}
                    placeholder="ex : Paracétamol 1g × 3/j, repos, réévaluation à 48h si aggravation..."
                    value={physicianInput} onChange={e => setPhysicianInput(e.target.value)} />
                  <br /><br />
                  <button className="btn btn-physician" onClick={handlePhysician} disabled={!physicianInput.trim()}>
                    ✓ Valider et générer le rapport
                  </button>
                </div>
              )}
            </div>
            <div className="sidebar">
              <div className="side-card physician-card">
                <h4>👨‍⚕️ Votre rôle</h4>
                <p>Validez la synthèse et proposez un traitement avant la génération du rapport.</p>
              </div>
              <div className="side-card">
                <h4>📋 Patient</h4>
                <p><strong>{patientName || 'Anonyme'}</strong><br />{patientCase.slice(0, 100)}{patientCase.length > 100 ? '…' : ''}</p>
              </div>
            </div>
          </div>
        )}

        {/* ── Écran 3 : Rapport ── */}
        {screen === 3 && report && (
          <div className="report-page fade">
            <div className="report-banner">
              <div className="report-banner-icon">📋</div>
              <div>
                <h2>Rapport d'Orientation Clinique</h2>
                <p>Patient : {patientName || 'Anonyme'} · Généré par MedAgent</p>
              </div>
            </div>

            <div className="report-actions no-print">
              <button className="btn btn-print" onClick={handlePrint}>
                🖨 Imprimer
              </button>
              <button className="btn btn-pdf" onClick={handleDownloadPDF}>
                ⬇ Télécharger PDF
              </button>
              <button className="btn btn-secondary" onClick={reset}>
                + Nouvelle consultation
              </button>
            </div>

            {/* Zone imprimable / PDF */}
            <div className="report-body-wrap" ref={reportRef}>
              {/* En-tête visible dans le PDF */}
              <div className="pdf-header">
                <div className="pdf-header-logo">✚ MedAgent</div>
                <div className="pdf-header-info">
                  <strong>Rapport d'Orientation Clinique Préliminaire</strong><br/>
                  Patient : {patientName || 'Anonyme'} · {new Date().toLocaleDateString('fr-FR')}
                </div>
              </div>

              <div className="report-body">
                <ReactMarkdown>{report.final_report}</ReactMarkdown>
              </div>

              <div className="legal-box-print">
                ⚠️ Ce système ne remplace pas une consultation médicale. Ce rapport est un document d'orientation clinique préliminaire à usage académique uniquement.
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
