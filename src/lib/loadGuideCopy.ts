import { API_URL, HAS_ENDED } from '@/lib/apiUrl';
import { GuideCopy } from '@/types/guideCopy';

const API_TIMEOUT_MS = 10_000;

/** Null when no approved guide has this address. Rejects when the API fails. */
export async function loadGuideCopy(
  id: string,
  code: string
): Promise<GuideCopy | 'ended' | null> {
  const address = `${API_URL}/api/guides/${encodeURIComponent(id)}/copy`;
  const response = await fetch(`${address}?code=${encodeURIComponent(code)}`, {
    cache: 'no-store',
    signal: AbortSignal.timeout(API_TIMEOUT_MS),
  });
  if (response.status === 404) return null;
  if (response.status === HAS_ENDED) return 'ended';
  if (!response.ok) throw new Error(`Copy not loaded: the API returned ${response.status}`);
  return response.json();
}
