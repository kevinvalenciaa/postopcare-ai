import { API_URL } from '@/lib/apiUrl';
import { GuideChange } from '@/lib/guideChanges';
import {
  DraftOrder,
  GuideReview,
  GuideStatus,
  LineGroup,
  NewGuide,
  PastedSheet,
  PatientDetail,
  SheetLine,
  StartOptions,
} from '@/types/clinicGuide';
import { Choices } from '@/types/guideCopy';
import { SurgeryAnswer, SurgeryWithPages } from '@/types/surgery';

const READ_TIMEOUT_MS = 10_000;
// The API gives the model two minutes, 45 seconds more to check the guide, and ten before that to
// recognize a sheet. When many people use the app, a request also waits up to 7 seconds for its turn
// and 15 to save. This only ends a request that will never be answered.
const NEW_GUIDE_TIMEOUT_MS = 200_000;
// Longer than those 22 seconds, or a page says that a change wasn't saved, and then it is.
const CHANGE_TIMEOUT_MS = 25_000;

export class PatientDetailsFound extends Error {
  constructor(readonly details: PatientDetail[]) {
    super('The text has details that could be about a patient');
  }
}

/** The model is sure that the pasted text is something else. */
export class NoRecoverySheet extends Error {}

/** Patients see another version of the guide than the one that the choices were made for. */
export class OtherVersionOpen extends Error {}

/** A change would leave these items of an unclear table or list in no line. Nothing was saved. */
export class ItemsInNoLine extends Error {
  constructor(
    reason: string,
    readonly items: string[]
  ) {
    super(reason);
  }
}

/** A text would keep the app busy, so nothing read it. It will be refused again as it is. */
class TextNotRead extends Error {}

/** The API has nothing with this id. */
class NotFound extends Error {}

class GuideHasEnded extends Error {}

/** What the API says at an address it doesn't have, as when this page is newer than the API. */
const NO_SUCH_ADDRESS = 'Not Found';

/** The new words of a line under "Call 911" or "Call us" don't say whether it still belongs there. */
export class GroupMissing extends Error {}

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
export async function loadStartOptions(): Promise<StartOptions> {
  const response = await request('/guides/options', readOnly());
  return response.json();
}

/** Null when the list has no surgery with this id. */
export async function loadSurgery(id: string): Promise<SurgeryWithPages | null> {
  try {
    const response = await request(`/surgeries/${encodeURIComponent(id)}`, readOnly());
    return await response.json();
  } catch (error) {
    if (error instanceof NotFound) return null;
    throw error;
  }
}

export async function createSampleGuide(): Promise<NewGuide> {
  const response = await post('/guides/sample');
  return response.json();
}

/** A draft with the content of an example, at an address of its own. */
export async function copyExample(exampleId: string): Promise<NewGuide> {
  const response = await post('/guides/example-copies', { exampleId });
  return response.json();
}

/** `confirmed` holds the details that aren't about a patient. */
export async function createGuide(
  pasted: PastedSheet,
  confirmed: PatientDetail[]
): Promise<NewGuide> {
  const response = await post('/guides', { ...pasted, confirmedDetails: confirmed });
  return response.json();
}

/** Drafts a guide from the published pages on a surgery. */
export async function draftGuide(order: DraftOrder, confirmed: PatientDetail[]): Promise<NewGuide> {
  const response = await post('/guides/drafts', { ...order, confirmedDetails: confirmed });
  return response.json();
}

/** What has become of a guide that this browser knows. */
export async function loadGuideStatus(id: string): Promise<GuideStatus> {
  try {
    const response = await request(`/guides/${encodeURIComponent(id)}/status`, readOnly());
    return (await response.json()).status;
  } catch (error) {
    if (error instanceof NotFound) return 'gone';
    if (error instanceof GuideHasEnded) return 'ended';
    throw error;
  }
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

/** Where a line with this text would go, and whom it is for. `before` is the line it changes. */
export async function loadLineGroup(
  text: string,
  before: SheetLine | null,
  signal: AbortSignal
): Promise<LineGroup> {
  const lineBefore = before && {
    text: before.text,
    actionLevel: before.actionLevel,
    option: before.option,
  };
  const response = await request('/guides/line-group', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, before: lineBefore }),
    signal,
  });
  return response.json();
}

/** The code for choices made on this version of a guide. Null if nothing was chosen. */
export async function loadCopyCode(
  id: string,
  versionNumber: number,
  choices: Choices
): Promise<string | null> {
  const response = await request(`/guides/${encodeURIComponent(id)}/copy/code`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...choices, versionNumber }),
    signal: AbortSignal.timeout(READ_TIMEOUT_MS),
  });
  return (await response.json()).code;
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

/** Whether the same request may go through later. */
export function mayWorkLater(error: Error): boolean {
  return !(error instanceof TextNotRead);
}

function readOnly(): RequestInit {
  return { signal: AbortSignal.timeout(READ_TIMEOUT_MS) };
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
  if (body?.itemsInNoLine) return new ItemsInNoLine(body.detail, body.itemsInNoLine);
  if (body?.hasEnded) return new GuideHasEnded(body.detail);
  if (body?.isNoRecoverySheet) return new NoRecoverySheet(body.detail);
  if (body?.isOtherVersion) return new OtherVersionOpen(body.detail);
  if (body?.isGroupMissing) return new GroupMissing(body.detail);
  if (body?.isTextNotRead) return new TextNotRead(body.detail);
  if (body?.review) return new GuideHasChanged(body.detail, body.review);
  const said = typeof body?.detail === 'string' ? body.detail : null;
  const reason = said ?? `The app’s server had a problem (error ${response.status}).`;
  const saysWhatIsMissing = said !== null && said !== NO_SUCH_ADDRESS;
  return response.status === 404 && saysWhatIsMissing ? new NotFound(reason) : new Error(reason);
}
