'use client';

import { useRef, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { createGuide } from '@/lib/clinicApi';
import { PasteOptions, PastedSheet } from '@/types/clinicGuide';
import { FailureNotice } from '../FailureNotice';
import { PatientDetailsWarning } from '../PatientDetailsWarning';
import { PhoneFields } from '../PhoneFields';
import { primaryButtonClass } from '../buttonStyles';
import { useConfirmedSend } from '../useConfirmedSend';
import { SheetField } from './SheetField';
import { SurgeryField } from './SurgeryField';

const EMPTY: PastedSheet = { surgery: '', daytimePhone: '', afterHoursPhone: '', sheet: '' };

interface PasteSheetFormProps {
  options: PasteOptions;
  onCreated: (id: string) => void;
}

export function PasteSheetForm({ options, onCreated }: PasteSheetFormProps) {
  const [pasted, setPasted] = useState(EMPTY);
  const { outcome, submit, confirm } = useConfirmedSend<PastedSheet>(async (sheet, confirmed) =>
    onCreated(await createGuide(sheet, confirmed))
  );
  const form = useRef<HTMLFormElement>(null);
  const isSending = outcome.status === 'sending' || outcome.status === 'sent';

  function change(changes: Partial<PastedSheet>) {
    setPasted((before) => ({ ...before, ...changes }));
  }

  return (
    <form
      ref={form}
      className="mt-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit(pasted);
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
          hint="Your clinic’s numbers, for patients to call. You can leave them empty for now."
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
          onConfirm={() => confirm(pasted, outcome.details)}
        />
      )}
      {outcome.status === 'failed' && (
        <FailureNotice
          title="We couldn’t check your sheet"
          onRetry={() => form.current?.requestSubmit()}
        >
          {outcome.error.message} Nothing was saved. Your text is still in the form.
        </FailureNotice>
      )}
      <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center">
        <Button type="submit" size="lg" className={`h-12 text-base ${primaryButtonClass}`} disabled={isSending}>
          {isSending && <Loader2 className="animate-spin" aria-hidden />}
          Check this sheet
        </Button>
        <p role="status" className="text-sm text-gray-700">
          {isSending && 'Sorting your sheet into lines and checking them. This usually takes less than a minute.'}
        </p>
      </div>
    </form>
  );
}
