'use client';

import { Panel } from '../Panel';
import { LineItem } from './LineItem';
import { PhoneNumbers } from './PhoneNumbers';
import { useDraft } from './ReviewContext';
import { UnlistedForms } from './UnlistedForms';
import { numbered, SHEET_HEADING } from './anchors';

/** Every line of the guide. Each can be edited or deleted, with or without a problem. */
export function SheetPanel() {
  const { review } = useDraft();
  const forSome = review.lines.filter(({ option }) => option !== null).length;

  return (
    <Panel aria-labelledby={SHEET_HEADING}>
      <h2 id={SHEET_HEADING} tabIndex={-1} className="text-lg font-semibold">
        Your sheet, line by line
      </h2>
      {forSome > 0 && (
        <p className="mt-1 text-sm text-gray-700">
          {forSome === 1 ? '1 line is' : `${forSome} lines are`} for some patients only. Edit a line
          to change whom it is for.
        </p>
      )}
      <PhoneNumbers />
      <ol className="mt-4 space-y-1">
        {numbered(review).map((line) => (
          <LineItem key={line.id} line={line} focusAfterDelete={() => SHEET_HEADING} />
        ))}
      </ol>
      <UnlistedForms />
    </Panel>
  );
}
