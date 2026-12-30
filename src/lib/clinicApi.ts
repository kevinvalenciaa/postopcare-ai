import { API_URL } from '@/lib/apiUrl';
import { GuideChange } from '@/lib/guideChanges';
import {
  GuideReview,
  LineGroup,
  PastedSheet,
  PasteOptions,
  PatientDetail,
  SheetLine,
} from '@/types/clinicGuide';
import { SurgeryAnswer } from '@/types/surgery';

const OPTIONS_TIMEOUT_MS = 10_000;
// The API gives the model two minutes, and 45 seconds more to check the guide. This only ends a
// request that will never be answered.
const NEW_GUIDE_TIMEOUT_MS = 200_000;
const CHANGE_TIMEOUT_MS = 20_000;

export class PatientDetailsFound extends Error {
  constructor(readonly details: PatientDetail[]) {
    super('The text has details that could be about a patient');
  }
}

/** The API didn't make a change, because the guide isn't what the page showed. */
export class GuideHasChanged extends Error {
  constructor(
    reason: string,
    readonly review: GuideReview
  ) {
    super(reason);
  }
}

/** Every function here rejects with an Error whose message can be shown to the clinician. */
export async function loadPasteOptions(): Promise<PasteOptions> {
  const response = await request('/guides/options', { signal: AbortSignal.timeout(OPTIONS_TIMEOUT_MS) });
  return response.json();
}

/** Returns the new guide's id. */
export async function createSampleGuide(): Promise<string> {
  return idOf(await post('/guides/sample'));
}

/** Returns the new guide's id. `confirmed` holds the details that aren't about a patient. */
export async function createGuide(
  pasted: PastedSheet,
  confirmed: PatientDetail[]
): Promise<string> {
  return idOf(await post('/guides', { ...pasted, confirmedDetails: confirmed }));
}

/** Makes one change to the guide as it was at `revision`, and returns the guide after it. */
export async function changeGuide(
  id: string,
  revision: string,
  { method, path, body, timeoutMs = CHANGE_TIMEOUT_MS }: GuideChange
): Promise<GuideReview> {
  const response = await request(`/guides/${encodeURIComponent(id)}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', 'If-Match': revision },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(timeoutMs),
  });
  return response.json();
}

/** Where a line with this text would go. `before` is the line it changes, if any. */
export async function loadLineGroup(
  text: string,
  before: SheetLine | null,
  signal: AbortSignal
): Promise<LineGroup> {
  const lineBefore = before && { text: before.text, actionLevel: before.actionLevel };
  const response = await request('/guides/line-group', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, before: lineBefore }),
    signal,
  });
  return response.json();
}

/** What the list of surgeries has for a typed name. */
export async function searchSurgeries(name: string, signal: AbortSignal): Promise<SurgeryAnswer> {
  const response = await request('/surgeries/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
    signal,
  });
  return response.json();
}

async function idOf(response: Response): Promise<string> {
  const { id } = await response.json();
  return id;
}

function post(path: string, body?: object): Promise<Response> {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(NEW_GUIDE_TIMEOUT_MS),
  });
}

async function request(path: string, init: RequestInit): Promise<Response> {
  const response = await fetch(`${API_URL}/api${path}`, init).catch(() => {
    // The browser hides why a request got no answer, so say only what is known.
    throw new Error('The app’s server didn’t answer.');
  });
  if (!response.ok) throw await errorFrom(response);
  return response;
}

async function errorFrom(response: Response): Promise<Error> {
  const body = await response.json().catch(() => null);
  if (body?.patientDetails) return new PatientDetailsFound(body.patientDetails);
  if (body?.review) return new GuideHasChanged(body.detail, body.review);
  const reason = typeof body?.detail === 'string' ? body.detail : null;
  return new Error(reason ?? `The app’s server had a problem (error ${response.status}).`);
}
