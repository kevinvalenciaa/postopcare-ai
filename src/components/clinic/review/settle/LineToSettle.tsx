'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { deleteLine } from '@/lib/guideChanges';
import { ChangeButton } from '../ChangeButton';
import { EditLineForm } from '../LineForm';
import { useDraft } from '../ReviewContext';
import { lineAnchor, NumberedLine } from '../anchors';

/** A line the problem is about. It can always be edited by hand, or deleted. */
export function LineToSettle({ line }: { line: NumberedLine }) {
  const { focusOnNextProblem } = useDraft();
  const [isEditing, setIsEditing] = useState(false);

  if (isEditing) {
    return (
      <EditLineForm
        line={line}
        focusAfter={focusOnNextProblem}
        onClose={() => setIsEditing(false)}
      />
    );
  }
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
      <p className="min-w-48 flex-1 wrap-anywhere">
        <a href={`#${lineAnchor(line.id)}`} className="text-blue-800 underline">
          Line {line.number}
        </a>
        : <span className="whitespace-pre-line">{line.text}</span>
      </p>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="outline"
          className="h-11"
          aria-label={`Edit line ${line.number}`}
          onClick={() => setIsEditing(true)}
        >
          Edit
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
