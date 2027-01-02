import { cache } from 'react';
import { API_URL, HAS_ENDED } from '@/lib/apiUrl';
import { PatientGuide } from '@/types/patientGuide';

const API_TIMEOUT_MS = 10_000;

/**
 * The copy with this code, or the guide with every line if there is no such copy. Null when the
 * link is unknown or the API fails: the patient is told the same either way.
 */
export const loadPatientGuide = cache(
  async (slug: string, code: string): Promise<PatientGuide | null> => {
    try {
      const response = await fetch(
        `${API_URL}/api/patient-guides/${encodeURIComponent(slug)}?code=${encodeURIComponent(code)}`,
        { cache: 'no-store', signal: AbortSignal.timeout(API_TIMEOUT_MS) }
      );
      if (response.ok) return await response.json();
      if (response.status === HAS_ENDED) return { status: 'ended' };
      console.error(`Patient guide not loaded: the API returned ${response.status}`);
    } catch (error) {
      console.error('Patient guide not loaded', error);
    }
    return null;
  }
);
