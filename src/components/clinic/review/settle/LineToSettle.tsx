'use client';

import { Button } from '@/components/ui/button';
import { deleteLine } from '@/lib/guideChanges';
import { ChangeButton } from '../ChangeButton';
import { EditLineForm } from '../LineForm';
import { LineText } from '../LineText';
import { useDraft } from '../ReviewContext';
import { lineAnchor, NumberedLine } from '../anchors';
import { formFor } from '../useTypedText';

interface LineToSettleProps {
  line: NumberedLine;
  problemKey: string;
  /** The words that the problem is about, if it has any. */
  words?: string;
}

/** A line the problem is about. It can always be edited by hand, or deleted. */
export function LineToSettle({ line, problemKey, words }: LineToSettleProps) {
  const { review, focusOnNextProblem, typedText, openLineForm } = useDraft();
  const form = typedText.lines.find(
    (each) => each.line?.id === line.id && each.problemKey === problemKey
  );

  if (form) return <EditLineForm form={form} line={line} focusAfter={focusOnNextProblem} />;
  const newForm = formFor(line, problemKey, review);
  const editLabel = newForm.isWrittenOut ? 'Write out' : 'Edit';
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
      <div className="min-w-48 flex-1 wrap-anywhere">
        <a href={`#${lineAnchor(line.id)}`} className="text-blue-800 underline">
          Line {line.number}
        </a>
        : <LineText text={line.text} words={words} />
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          className="h-11"
          aria-label={`${editLabel} line ${line.number}`}
          onClick={() => openLineForm(newForm)}
        >
          {editLabel}
        </Button>
        <ChangeButton
          aria-label={`Delete line ${line.number}`}
          change={deleteLine(line.id)}
          focusAfter={focusOnNextProblem}
        >
          Delete
        </ChangeButton>
      </div>
    </div>
  );
}
