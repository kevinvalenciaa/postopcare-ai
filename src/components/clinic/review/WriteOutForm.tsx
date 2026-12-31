'use client';

import { useId } from 'react';
import { Button } from '@/components/ui/button';
import { writeOutLine } from '@/lib/guideChanges';
import { primaryButtonClass } from '../buttonStyles';
import { hintClass, inputClass, labelClass } from '../fieldStyles';
import { ApprovalStopped } from './ApprovalStopped';
import { LineText } from './LineText';
import { FocusAfter, useDraft } from './ReviewContext';
import { TopicField } from './TopicField';
import { NumberedLine } from './anchors';
import { useSave } from './useSave';
import { MAX_LINE_LENGTH, TypedLine } from './useTypedText';

interface WriteOutFormProps {
  form: TypedLine;
  line: NumberedLine;
  focusAfter: FocusAfter;
}

/** Puts several lines in the place of a table, which stays in view until they are saved. */
export function WriteOutForm({ form, line, focusAfter }: WriteOutFormProps) {
  const { typedText } = useDraft();
  const { text, topic } = form.typed;
  const { submit, isSaving, problem } = useSave({
    change: writeOutLine(line.id, { text, topic }),
    focusAfter,
    onSaved: () => typedText.closeLine(form.id),
  });
  const tableId = useId();
  const hintId = useId();

  return (
    <form
      aria-label={`Write out line ${line.number}`}
      className="scroll-mt-4 w-full rounded-lg border border-gray-300 bg-white p-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <ApprovalStopped formId={form.id} />
      <p id={tableId} className={labelClass}>
        What it says now
      </p>
      <div
        role="region"
        aria-labelledby={tableId}
        tabIndex={0}
        className="mt-1 mb-4 max-h-60 overflow-auto rounded-lg bg-gray-100 p-3"
      >
        <LineText text={line.text} />
      </div>
      <label className={labelClass}>
        What patients will read
        <textarea
          id={form.id}
          required
          rows={5}
          maxLength={MAX_LINE_LENGTH}
          className={inputClass}
          value={text}
          aria-describedby={hintId}
          onChange={(event) => typedText.typeLine(form.id, { text: event.target.value })}
        />
      </label>
      <p id={hintId} className={hintClass}>
        Each row you type becomes a line of its own. A heading, such as “Do not:”, keeps the rows
        below it, up to an empty row.
      </p>
      <TopicField
        value={topic}
        onChange={(chosen) => typedText.typeLine(form.id, { topic: chosen })}
      />
      {problem}
      <div className="mt-4 flex gap-3">
        <Button type="submit" className={`h-11 ${primaryButtonClass}`} disabled={isSaving}>
          Save lines
        </Button>
        <Button
          type="button"
          variant="outline"
          className="h-11"
          onClick={() => typedText.closeLine(form.id)}
        >
          Cancel
        </Button>
      </div>
    </form>
  );
}
