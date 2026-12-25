import { PatientDetail, Phones, WrittenLine } from '@/types/clinicGuide';

/** A request that changes one guide. See src/backend/api/reviews.py. */
export interface GuideChange {
  method: 'POST' | 'PUT' | 'DELETE';
  path: string;
  body?: object;
}

export const addLine = (line: WrittenLine) => post('/lines', line);
export const changeLines = (lines: (WrittenLine & { id: number })[]) => put('/lines', { lines });
export const deleteLine = (id: number) => remove(`/lines/${id}`);
export const changePhones = (phones: Phones) => put('/phones', phones);
export const keepProblem = (key: string) => post('/problems/keep', { key });
export const addSuggestion = (key: string) => post('/suggestions/add', { key });
export const skipSuggestion = (key: string) => post('/suggestions/skip', { key });
export const undoEdit = (id: number) => remove(`/edits/${id}`);
export const undoDecision = (id: number) => remove(`/decisions/${id}`);
export const approveGuide = (closeOlderLinks: boolean) => post('/approval', { closeOlderLinks });
export const startNewDraft = () => post('/draft');

/** The same change, with the details that the clinician said aren't about a patient. */
export function withConfirmed(change: GuideChange, confirmed: PatientDetail[]): GuideChange {
  if (confirmed.length === 0) return change;
  return { ...change, body: { ...change.body, confirmedDetails: confirmed } };
}

function post(path: string, body?: object): GuideChange {
  return { method: 'POST', path, body };
}

function put(path: string, body: object): GuideChange {
  return { method: 'PUT', path, body };
}

function remove(path: string): GuideChange {
  return { method: 'DELETE', path };
}
