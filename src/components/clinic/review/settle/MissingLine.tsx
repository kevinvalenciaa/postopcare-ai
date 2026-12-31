'use client';

import { Button } from '@/components/ui/button';
import { addSuggestion } from '@/lib/guideChanges';
import { Problem, Topic } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { ChangeButton } from '../ChangeButton';
import { NewLineForm } from '../LineForm';
import { useDraft } from '../ReviewContext';
import { LEFT_ALONE, newLine, urgentOnly } from '../useTypedText';
import { KeepButton } from './KeepButton';

/** Offers the suggested lines that would close the gap, or a form to write one. */
export function MissingLine({ problem, topic }: { problem: Problem; topic: Topic }) {
  const { review, focusOnNextProblem, typedText, openLineForm } = useDraft();
  const form = typedText.lines.find(
    ({ line, problemKey }) => line === null && problemKey === problem.key
  );
  const actionLevel = urgentOnly(problem.missingLevel);
  const start = { ...LEFT_ALONE, text: '', topic, actionLevel };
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
      {form ? (
        <NewLineForm form={form} label="Write a line" focusAfter={focusOnNextProblem} />
      ) : (
        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            variant="outline"
            className="h-11"
            onClick={() => openLineForm(newLine(start, problem.key))}
          >
            {suggested.length > 0 ? 'Write your own line' : 'Write a line'}
          </Button>
          <KeepButton problem={problem} />
        </div>
      )}
    </div>
  );
}
