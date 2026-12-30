'use client';

import { PhoneForm } from './PhoneForm';
import { isAboutPhones, PhonesToRead } from './PhonesToRead';
import { useDraft } from './ReviewContext';
import { SHEET_HEADING } from './anchors';

/** The clinic's numbers, or their form unless an open problem shows it. */
export function PhoneNumbers() {
  const { typedText, openProblem } = useDraft();

  if (typedText.phones && !isAboutPhones(openProblem)) {
    return (
      <div className="mt-3">
        <PhoneForm focusAfter={() => SHEET_HEADING} onCancel={typedText.closePhones} />
      </div>
    );
  }
  return (
    <div className="mt-2">
      <PhonesToRead />
    </div>
  );
}
