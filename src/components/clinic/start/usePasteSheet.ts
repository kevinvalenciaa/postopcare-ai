import { useState } from 'react';
import { createGuide, PatientDetailsFound } from '@/lib/clinicApi';
import { PastedSheet, PatientDetail } from '@/types/clinicGuide';

type Outcome =
  | { status: 'editing' }
  | { status: 'sending' }
  | { status: 'details-found'; details: PatientDetail[] }
  | { status: 'failed'; reason: string };

/** Sends a sheet, and remembers which details the clinician said aren't about a patient. */
export function usePasteSheet(pasted: PastedSheet, onCreated: (id: string) => void) {
  const [outcome, setOutcome] = useState<Outcome>({ status: 'editing' });
  const [confirmed, setConfirmed] = useState<PatientDetail[]>([]);

  async function send(confirmedDetails: PatientDetail[]) {
    setOutcome({ status: 'sending' });
    try {
      onCreated(await createGuide(pasted, confirmedDetails));
    } catch (error) {
      setOutcome(
        error instanceof PatientDetailsFound
          ? { status: 'details-found', details: error.details }
          : { status: 'failed', reason: (error as Error).message }
      );
    }
  }

  function confirm(details: PatientDetail[]) {
    const all = [...confirmed, ...details];
    setConfirmed(all);
    send(all);
  }

  return { outcome, submit: () => send(confirmed), confirm };
}
