import { cache } from 'react';
import { PatientGuide } from '@/types/patientGuide';

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
const API_TIMEOUT_MS = 10_000;

/** Null when the link is unknown or the API fails: the patient is told the same either way. */
export const loadPatientGuide = cache(
  async (slug: string): Promise<PatientGuide | null> => {
    try {
      const response = await fetch(
        `${API_URL}/api/patient-guides/${encodeURIComponent(slug)}`,
        { cache: 'no-store', signal: AbortSignal.timeout(API_TIMEOUT_MS) }
      );
      if (response.ok) return await response.json();
      console.error(`Patient guide not loaded: the API returned ${response.status}`);
    } catch (error) {
      console.error('Patient guide not loaded', error);
    }
    return null;
  }
);
