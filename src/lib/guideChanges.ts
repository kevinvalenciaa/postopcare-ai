import {
  Edit,
  PatientDetail,
  Phones,
  SheetLine,
  Topic,
  WrittenLine,
} from '@/types/clinicGuide';
import { asShown } from './shownLine';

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

/** New words for a line, with the line as it was when the clinician started on them. */
export interface LineChange {
  line: SheetLine;
  written: WrittenLine;
}

// The API gives the model 45 seconds. Waiting for a turn and to save can take 22 more.
const AI_CHECK_TIMEOUT_MS = 70_000;

export const addLine = (line: WrittenLine) => post('/lines', line);
export const changeLines = (changes: LineChange[]) =>
  put('/lines', {
    lines: changes.map(({ line, written }) => ({ id: line.id, was: asShown(line), ...written })),
  });
export const writeOutLine = (line: SheetLine, written: Pick<WrittenLine, 'text' | 'topic'>) =>
  post(`/lines/${line.id}/write-out`, { was: asShown(line), ...written });
export const deleteLine = (line: SheetLine) => remove(`/lines/${line.id}`, { was: asShown(line) });
export const changePhones = (phones: Phones) => put('/phones', phones);
export const keepProblem = (key: string) => post('/problems/keep', { key });
export const addSuggestion = (key: string) => post('/suggestions/add', { key });
export const skipSuggestion = (key: string) => post('/suggestions/skip', { key });
export const addLeftOut = (key: string) => post('/left-out/add', { key });
export const leaveOut = (key: string) => post('/left-out/confirm', { key });
export const confirmTopic = (topic: Topic) => post('/topics/confirm', { topic });
export const undoEdit = ({ id, before, after }: Edit) =>
  asUndo(remove(`/edits/${id}`, { before, after }));
export const undoDecision = (id: number) => asUndo(remove(`/decisions/${id}`));
export const takeOutSuggestion = (line: SheetLine) => asUndo(deleteLine(line));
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

function remove(path: string, body?: object): GuideChange {
  return { method: 'DELETE', path, body };
}

function asUndo(change: GuideChange): GuideChange {
  return { ...change, isUndo: true };
}
