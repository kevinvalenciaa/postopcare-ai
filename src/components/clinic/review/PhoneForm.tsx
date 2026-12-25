'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { changePhones } from '@/lib/guideChanges';
import { Phones } from '@/types/clinicGuide';
import { PhoneFields } from '../PhoneFields';
import { primaryButtonClass } from '../buttonStyles';
import { FocusAfter, useDraft } from './ReviewContext';
import { useSave } from './useSave';

interface PhoneFormProps {
  focusAfter: FocusAfter;
  onSaved?: () => void;
}

export function PhoneForm({ focusAfter, onSaved }: PhoneFormProps) {
  const { daytimePhone, afterHoursPhone } = useDraft().review;
  const [phones, setPhones] = useState<Phones>({ daytimePhone, afterHoursPhone });
  const { submit, isSaving, problem } = useSave({
    change: changePhones(phones),
    focusAfter,
    onSaved,
  });

  return (
    <form
      aria-label="Phone numbers"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <PhoneFields
        {...phones}
        hint="Patients call these numbers. A guide needs both."
        onChange={(changes) => setPhones((before) => ({ ...before, ...changes }))}
      />
      {problem}
      <Button type="submit" className={`mt-4 h-11 ${primaryButtonClass}`} disabled={isSaving}>
        Save the numbers
      </Button>
    </form>
  );
}
