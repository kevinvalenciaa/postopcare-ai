import { API_URL, HAS_ENDED } from '@/lib/apiUrl';
import { GuideReview } from '@/types/clinicGuide';

const API_TIMEOUT_MS = 10_000;

/** Null when no guide has this address. Rejects when the API fails. */
export async function loadGuideReview(id: string): Promise<GuideReview | 'ended' | null> {
  const response = await fetch(`${API_URL}/api/guides/${encodeURIComponent(id)}/review`, {
    cache: 'no-store',
    signal: AbortSignal.timeout(API_TIMEOUT_MS),
  });
  if (response.status === 404) return null;
  if (response.status === HAS_ENDED) return 'ended';
  if (!response.ok) throw new Error(`Guide not loaded: the API returned ${response.status}`);
  return response.json();
}
