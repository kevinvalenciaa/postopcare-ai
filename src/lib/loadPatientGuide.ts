import { cache } from 'react';
import { API_URL, HAS_ENDED } from '@/lib/apiUrl';
import { PatientGuide } from '@/types/patientGuide';

const API_TIMEOUT_MS = 10_000;

interface NotLoaded {
  status: 'not_loaded';
}

/**
 * The copy with this code, or the guide with every line if there is no such copy. Null when the
 * link is unknown. `not_loaded` when the API fails or has too much to do, so it is worth another try.
 */
export const loadPatientGuide = cache(
  async (slug: string, code: string): Promise<PatientGuide | NotLoaded | null> => {
    try {
      const response = await fetch(
        `${API_URL}/api/patient-guides/${encodeURIComponent(slug)}?code=${encodeURIComponent(code)}`,
        { cache: 'no-store', signal: AbortSignal.timeout(API_TIMEOUT_MS) }
      );
      if (response.ok) return await response.json();
      if (response.status === 404) return null;
      if (response.status === HAS_ENDED) return { status: 'ended' };
      console.error(`Patient guide not loaded: the API returned ${response.status}`);
    } catch (error) {
      console.error('Patient guide not loaded', error);
    }
    return { status: 'not_loaded' };
  }
);
