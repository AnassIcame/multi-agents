import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

export const startSession = (patientName) =>
  api.post('/sessions/start', { patient_name: patientName });

export const startConsultation = (threadId, patientCase) =>
  api.post('/consultation/start', { thread_id: threadId, patient_case: patientCase });

export const resumeConsultation = (threadId, userInput, inputType) =>
  api.post('/consultation/resume', {
    thread_id: threadId,
    user_input: userInput,
    input_type: inputType,
  });

export const getConsultation = (threadId) =>
  api.get(`/consultation/${threadId}`);

export const getReport = (threadId) =>
  api.get(`/consultation/${threadId}/report`);
