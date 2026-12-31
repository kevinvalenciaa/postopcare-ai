import { PatientDetail, Phones, Topic, WrittenLine } from '@/types/clinicGuide';

/** A request that changes one guide. See src/backend/api/reviews.py. */
export interface GuideChange {
  method: 'POST' | 'PUT' | 'DELETE';
  path: string;
  body?: object;
  /** Set when it takes back an answer, so a problem it brings up isn't new. */
  isUndo?: boolean;
  /** Set when it takes longer than other changes. */
  timeoutMs?: number;
}

// The API gives the model 45 seconds.
const AI_CHECK_TIMEOUT_MS = 60_000;

export const addLine = (line: WrittenLine) => post('/lines', line);
export const changeLines = (lines: (WrittenLine & { id: number })[]) => put('/lines', { lines });
export const writeOutLine = (id: number, written: Pick<WrittenLine, 'text' | 'topic'>) =>
  post(`/lines/${id}/write-out`, written);
export const deleteLine = (id: number) => remove(`/lines/${id}`);
export const changePhones = (phones: Phones) => put('/phones', phones);
export const keepProblem = (key: string) => post('/problems/keep', { key });
export const addSuggestion = (key: string) => post('/suggestions/add', { key });
export const skipSuggestion = (key: string) => post('/suggestions/skip', { key });
export const addLeftOut = (key: string) => post('/left-out/add', { key });
export const leaveOut = (key: string) => post('/left-out/confirm', { key });
export const confirmTopic = (topic: Topic) => post('/topics/confirm', { topic });
export const undoEdit = (id: number) => undo(`/edits/${id}`);
export const undoDecision = (id: number) => undo(`/decisions/${id}`);
export const takeOutSuggestion = (lineId: number) => undo(`/lines/${lineId}`);
export const checkWithAi = () => ({ ...post('/ai-check'), timeoutMs: AI_CHECK_TIMEOUT_MS });
export const startNewDraft = () => post('/draft');

/** The time zone here decides the date that the guide is signed with. */
export function approveGuide(closeOlderLinks: boolean): GuideChange {
  const utcOffsetMinutes = -new Date().getTimezoneOffset();
  return post('/approval', { closeOlderLinks, utcOffsetMinutes });
}

/** The same change, with the details that the clinician said aren't about a patient. */
export function withConfirmed(change: GuideChange, confirmed: PatientDetail[]): GuideChange {
  if (confirmed.length === 0) return change;
  return { ...change, body: { ...change.body, confirmedDetails: confirmed } };
}

/** The same change, with the items of a table that the clinician said to leave out. */
export function withLeftOut(change: GuideChange, items: string[]): GuideChange {
  if (items.length === 0) return change;
  return { ...change, body: { ...change.body, leftOut: items } };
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

function undo(path: string): GuideChange {
  return { ...remove(path), isUndo: true };
}
