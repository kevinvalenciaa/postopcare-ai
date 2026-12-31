'use client';

import { Button } from '@/components/ui/button';
import { NewLineForm } from './LineForm';
import { useDraft } from './ReviewContext';
import { lastLineAnchor } from './anchors';
import { asNewLine, isInSheet, LEFT_ALONE, newLine, TypedLine } from './useTypedText';

/** The forms that belong to no line of the guide, and the button that opens a new one. */
export function UnlistedForms() {
  const { typedText, openProblem } = useDraft();
  const forms = typedText.lines.filter((form) => isInSheet(form, openProblem));
  return (
    <>
      <DeletedLines forms={forms} />
      <NewLines forms={forms} />
    </>
  );
}

/** What was typed for a line that has been deleted since, such as in another tab. */
function DeletedLines({ forms }: { forms: TypedLine[] }) {
  const { lines } = useDraft().review;
  const lost = forms.filter(({ line }) => line && !lines.some(({ id }) => id === line.id));

  return lost.map((form) => (
    <div key={form.id} className="mt-4">
      <p className="mb-2">
        This line is no longer in the guide. You can add what you typed as a new line.
      </p>
      <NewLineForm
        form={asNewLine(form)}
        label="Add what you typed"
        saveLabel="Add as a new line"
        focusAfter={lastLineAnchor}
      />
    </div>
  ));
}

function NewLines({ forms }: { forms: TypedLine[] }) {
  const { openLineForm } = useDraft();
  const newLines = forms.filter(({ line }) => line === null);

  return (
    <>
      {newLines.map((form) => (
        <div key={form.id} className="mt-4">
          <NewLineForm form={form} label="Add a line" focusAfter={lastLineAnchor} />
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        className="mt-4 h-11"
        onClick={() => openLineForm(newLine({ text: '', topic: 'other', ...LEFT_ALONE }, null))}
      >
        Add a line
      </Button>
    </>
  );
}
