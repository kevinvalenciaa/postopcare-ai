'use client';

import { useEffect, useRef } from 'react';
import { ShieldAlert } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { PatientDetail, PatientDetailKind } from '@/types/clinicGuide';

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
  const warning = useRef<HTMLDivElement>(null);
  useEffect(() => warning.current?.focus(), [details]);

  return (
    <div
      ref={warning}
      role="alert"
      tabIndex={-1}
      className="mt-6 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <h3 className="flex items-center gap-2 font-semibold">
        <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden />
        Is any of this about a patient?
      </h3>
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
    </div>
  );
}
