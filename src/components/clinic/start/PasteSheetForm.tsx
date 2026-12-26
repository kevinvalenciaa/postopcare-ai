'use client';

import { useRef, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { PasteOptions, PastedSheet } from '@/types/clinicGuide';
import { FailureNotice } from './FailureNotice';
import { PatientDetailsWarning } from './PatientDetailsWarning';
import { PhoneFields } from './PhoneFields';
import { SheetField } from './SheetField';
import { SurgeryField } from './SurgeryField';
import { usePasteSheet } from './usePasteSheet';

const EMPTY: PastedSheet = { surgery: '', daytimePhone: '', afterHoursPhone: '', sheet: '' };

interface PasteSheetFormProps {
  options: PasteOptions;
  onCreated: (id: string) => void;
}

export function PasteSheetForm({ options, onCreated }: PasteSheetFormProps) {
  const [pasted, setPasted] = useState(EMPTY);
  const { outcome, submit, confirm } = usePasteSheet(pasted, onCreated);
  const form = useRef<HTMLFormElement>(null);
  const isSending = outcome.status === 'sending';

  function change(changes: Partial<PastedSheet>) {
    setPasted((before) => ({ ...before, ...changes }));
  }

  return (
    <form
      ref={form}
      className="mt-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <fieldset disabled={isSending} className="space-y-6">
        <SurgeryField
          surgeries={options.surgeries}
          chosen={pasted.surgery}
          onChange={(surgery) => change({ surgery })}
        />
        <PhoneFields
          daytimePhone={pasted.daytimePhone}
          afterHoursPhone={pasted.afterHoursPhone}
          onChange={change}
        />
        <SheetField
          sheet={pasted.sheet}
          maxLength={options.maxSheetLength}
          onChange={(sheet) => change({ sheet })}
        />
      </fieldset>
      {outcome.status === 'details-found' && (
        <PatientDetailsWarning
          details={outcome.details}
          onConfirm={() => {
            if (form.current?.reportValidity()) confirm(outcome.details);
          }}
        />
      )}
      {outcome.status === 'failed' && (
        <FailureNotice
          title="We couldn’t check your sheet"
          onRetry={() => form.current?.requestSubmit()}
        >
          {outcome.reason} Nothing was saved. Your text is still in the form.
        </FailureNotice>
      )}
      <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center">
        <Button type="submit" size="lg" className="h-12 text-base" disabled={isSending}>
          {isSending && <Loader2 className="animate-spin" aria-hidden />}
          Check this sheet
        </Button>
        <p role="status" className="text-sm text-gray-700">
          {isSending && 'Sorting your sheet into lines. This can take up to a minute.'}
        </p>
      </div>
    </form>
  );
}
