import { Handout } from '@/types';

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

/** Rejects with an Error whose message can be shown to the user. */
export async function generateHandout(procedureId: string): Promise<Handout> {
  const response = await requestHandout(procedureId);
  if (!response.ok) throw new Error(await describeErrorResponse(response));
  return response.json();
}

async function requestHandout(procedureId: string): Promise<Response> {
  try {
    return await fetch(`${API_URL}/api/generate-handout`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        procedure_id: procedureId,
        section: 'overview',
        top_k: 5,
      }),
    });
  } catch {
    // The browser hides why a request got no answer, so say only what is known.
    throw new Error(`No answer from the PostopCare API at ${API_URL}.`);
  }
}

async function describeErrorResponse(response: Response): Promise<string> {
  const body = await response.json().catch(() => null);
  return typeof body?.detail === 'string'
    ? body.detail
    : `The PostopCare API returned error ${response.status}.`;
}
