import { useState } from 'react';
import { PatientDetailsFound } from '@/lib/clinicApi';
import { PatientDetail } from '@/types/clinicGuide';

export type Outcome =
  | { status: 'editing' }
  | { status: 'sending' }
  | { status: 'sent' }
  | { status: 'details-found'; details: PatientDetail[] }
  | { status: 'failed'; error: Error };

/** Sends what a clinician typed, and remembers which details they said aren't about a patient. */
export function useConfirmedSend<Typed>(
  send: (typed: Typed, confirmed: PatientDetail[]) => Promise<void>
) {
  const [outcome, setOutcome] = useState<Outcome>({ status: 'editing' });
  const [confirmed, setConfirmed] = useState<PatientDetail[]>([]);

  async function attempt(typed: Typed, confirmedDetails: PatientDetail[]) {
    setOutcome({ status: 'sending' });
    try {
      await send(typed, confirmedDetails);
      setOutcome({ status: 'sent' });
    } catch (error) {
      setOutcome(
        error instanceof PatientDetailsFound
          ? { status: 'details-found', details: error.details }
          : { status: 'failed', error: error as Error }
      );
    }
  }

  function confirm(typed: Typed, details: PatientDetail[]) {
    const all = [...confirmed, ...details];
    setConfirmed(all);
    attempt(typed, all);
  }

  return { outcome, submit: (typed: Typed) => attempt(typed, confirmed), confirm };
}
