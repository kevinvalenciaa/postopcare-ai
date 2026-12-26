'use client';

import { Button } from '@/components/ui/button';
import { changePhones } from '@/lib/guideChanges';
import { PhoneFields } from '../PhoneFields';
import { primaryButtonClass } from '../buttonStyles';
import { ApprovalStopped } from './ApprovalStopped';
import { FocusAfter, useDraft } from './ReviewContext';
import { PHONE_FORM } from './anchors';
import { useSave } from './useSave';

interface PhoneFormProps {
  focusAfter: FocusAfter;
  /** Without it there is no Cancel, as when the numbers are missing. */
  onCancel?: () => void;
}

export function PhoneForm({ focusAfter, onCancel }: PhoneFormProps) {
  const { review, typedText } = useDraft();
  const saved = { daytimePhone: review.daytimePhone, afterHoursPhone: review.afterHoursPhone };
  const phones = typedText.phones?.typed ?? saved;
  const { submit, isSaving, problem } = useSave({
    change: changePhones(phones),
    focusAfter,
    onSaved: typedText.closePhones,
  });

  return (
    <form
      id={PHONE_FORM}
      tabIndex={-1}
      aria-label="Phone numbers"
      className="scroll-mt-4 rounded-lg focus:outline-2 focus:outline-offset-4 focus:outline-blue-700"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <ApprovalStopped formId={PHONE_FORM} />
      <PhoneFields
        {...phones}
        hint="Patients call these numbers. A guide needs both."
        onChange={(changes) => typedText.typePhones(saved, changes)}
      />
      {problem}
      <div className="mt-4 flex gap-3">
        <Button type="submit" className={`h-11 ${primaryButtonClass}`} disabled={isSaving}>
          Save the numbers
        </Button>
        {onCancel && (
          <Button type="button" variant="outline" className="h-11" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
