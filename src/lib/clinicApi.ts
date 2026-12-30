import { API_URL } from '@/lib/apiUrl';
import { PastedSheet, PasteOptions, PatientDetail } from '@/types/clinicGuide';

const OPTIONS_TIMEOUT_MS = 10_000;
// The API gives the model a minute. This only ends a request that will never be answered.
const NEW_GUIDE_TIMEOUT_MS = 90_000;

export class PatientDetailsFound extends Error {
  constructor(readonly details: PatientDetail[]) {
    super('The sheet has details that could be about a patient');
  }
}

/** Every function here rejects with an Error whose message can be shown to the clinician. */
export async function loadPasteOptions(): Promise<PasteOptions> {
  const response = await request('/options', { signal: AbortSignal.timeout(OPTIONS_TIMEOUT_MS) });
  return response.json();
}

/** Returns the new guide's id. */
export async function createSampleGuide(): Promise<string> {
  return idOf(await post('/sample'));
}

/** Returns the new guide's id. `confirmed` holds the details that aren't about a patient. */
export async function createGuide(
  pasted: PastedSheet,
  confirmed: PatientDetail[]
): Promise<string> {
  return idOf(await post('', { ...pasted, confirmedDetails: confirmed }));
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
  const response = await fetch(`${API_URL}/api/guides${path}`, init).catch(() => {
    // The browser hides why a request got no answer, so say only what is known.
    throw new Error('The app’s server didn’t answer.');
  });
  if (!response.ok) throw await errorFrom(response);
  return response;
}

async function errorFrom(response: Response): Promise<Error> {
  const body = await response.json().catch(() => null);
  if (body?.patientDetails) return new PatientDetailsFound(body.patientDetails);
  const reason = typeof body?.detail === 'string' ? body.detail : null;
  return new Error(reason ?? `The app’s server had a problem (error ${response.status}).`);
}
