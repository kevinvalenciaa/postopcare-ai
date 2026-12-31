'use client';

import { Button } from '@/components/ui/button';
import { PatientDetail, PatientDetailKind } from '@/types/clinicGuide';
import { FocusedWarning } from './FocusedWarning';

const KIND_LABELS: Record<PatientDetailKind, string> = {
  label: 'Patient details',
  record_number: 'Record number',
  email: 'Email',
  date: 'Date',
};

interface PatientDetailsWarningProps {
  details: PatientDetail[];
  onConfirm: () => void;
}

/** Shows what was found, inside the form that sent it. Confirming covers these details only. */
export function PatientDetailsWarning({ details, onConfirm }: PatientDetailsWarningProps) {
  return (
    <FocusedWarning title="Is any of this about a patient?" about={details}>
      <p className="mt-1">
        Nothing was sent or saved. If any of it is about a patient, take it out of the form and
        try again.
      </p>
      <ul className="mt-3 space-y-2">
        {details.map((detail, index) => (
          <li key={index} className="rounded-md bg-white px-3 py-2">
            <span className="block text-sm text-gray-700">{KIND_LABELS[detail.kind]}</span>
            <span className="wrap-anywhere text-gray-900">
              {detail.before}
              <mark className="rounded bg-amber-200 px-0.5 font-semibold">{detail.text}</mark>
              {detail.after}
            </span>
          </li>
        ))}
      </ul>
      <Button
        type="button"
        variant="outline"
        className="mt-4 h-auto min-h-11 whitespace-normal text-gray-900"
        onClick={(event) => {
          if (event.currentTarget.form?.reportValidity()) onConfirm();
        }}
      >
        None of this is about a patient. Continue
      </Button>
    </FocusedWarning>
  );
}
