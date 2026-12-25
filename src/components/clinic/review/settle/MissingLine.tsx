'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { addLine, addSuggestion } from '@/lib/guideChanges';
import { Problem, Topic } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { ChangeButton } from '../ChangeButton';
import { LineForm } from '../LineForm';
import { useDraft } from '../ReviewContext';
import { KeepButton } from './KeepButton';

/** Offers the suggested lines that would close the gap, or a form to write one. */
export function MissingLine({ problem, topic }: { problem: Problem; topic: Topic }) {
  const { review, focusOnNextProblem } = useDraft();
  const [isWriting, setIsWriting] = useState(false);
  const suggested = review.suggestions.filter(({ key }) => problem.suggestionKeys.includes(key));

  return (
    <div className="space-y-4">
      {suggested.map((line) => (
        <div key={line.key} className="rounded-lg border border-blue-200 bg-blue-50 p-3">
          <p className="text-sm font-medium">Suggested line. Patients will read:</p>
          <p className="mt-1 whitespace-pre-line wrap-anywhere">{line.text}</p>
          <ChangeButton
            variant="default"
            className={`mt-3 ${primaryButtonClass}`}
            change={addSuggestion(line.key)}
            focusAfter={focusOnNextProblem}
          >
            Add this line
          </ChangeButton>
        </div>
      ))}
      {isWriting ? (
        <LineForm
          label="Write a line"
          initial={{ text: '', topic, actionLevel: problem.missingLevel }}
          changeFor={addLine}
          focusAfter={focusOnNextProblem}
          onClose={() => setIsWriting(false)}
        />
      ) : (
        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            variant="outline"
            className="h-11"
            onClick={() => setIsWriting(true)}
          >
            {suggested.length > 0 ? 'Write your own line' : 'Write a line'}
          </Button>
          <KeepButton problem={problem} />
        </div>
      )}
    </div>
  );
}
