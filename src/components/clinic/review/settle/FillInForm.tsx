'use client';

import { useId, useState } from 'react';
import { Button } from '@/components/ui/button';
import { changeLines } from '@/lib/guideChanges';
import { Amount, FillIn } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { inputClass, labelClass } from '../../fieldStyles';
import { useDraft } from '../ReviewContext';
import { useSave } from '../useSave';
import { AmountField } from './AmountFields';
import { amountsIn, Answers, finishedLine } from './finishedLine';

/** Asks for numbers, puts them into the lines' own words, and shows the lines before saving. */
export function FillInForm({ fillIn }: { fillIn: FillIn }) {
  const { review, focusOnNextProblem } = useDraft();
  const [answers, setAnswers] = useState<Answers>({});
  /** The lines as the clinician reworded them, by line id. Null while the boxes decide. */
  const [wording, setWording] = useState<Record<number, string> | null>(null);
  const amounts = amountsIn(fillIn);
  const isAnswered = amounts.every((amount) => answers[amount]);
  const finished = fillIn.lines.map((line) => ({
    id: line.lineId,
    text: wording?.[line.lineId] ?? finishedLine(line, answers),
  }));

  const { submit, isSaving, problem } = useSave({
    change: changeLines(
      finished.map(({ id, text }) => {
        const { topic, actionLevel } = review.lines.find((line) => line.id === id)!;
        return { id, text, topic, actionLevel };
      })
    ),
    focusAfter: focusOnNextProblem,
  });

  function answer(amount: Amount, words: string) {
    setAnswers((before) => ({ ...before, [amount]: words }));
  }

  return (
    <form
      aria-label="Fill in the numbers"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      {!wording && (
        <div className="flex flex-wrap gap-x-6 gap-y-3">
          {amounts.map((amount) =>
            fillIn.choices.length > 0 ? (
              <AmountChoice
                key={amount}
                asksFor={amount}
                choices={fillIn.choices}
                onChange={(words) => answer(amount, words)}
              />
            ) : (
              <AmountField
                key={amount}
                asksFor={amount}
                onChange={(words) => answer(amount, words)}
              />
            )
          )}
        </div>
      )}
      <div className="mt-4 rounded-lg border border-blue-200 bg-blue-50 p-3">
        {wording ? (
          finished.map(({ id, text }) => (
            <label key={id} className={`${labelClass} not-first:mt-3`}>
              Patients will read
              <textarea
                required
                rows={2}
                className={inputClass}
                value={text}
                onChange={(event) => setWording({ ...wording, [id]: event.target.value })}
              />
            </label>
          ))
        ) : (
          <>
            <p className="text-sm font-medium">Patients will read:</p>
            {finished.map(({ id, text }) => (
              <p key={id} className="mt-1 whitespace-pre-line wrap-anywhere">
                {text}
              </p>
            ))}
          </>
        )}
      </div>
      {problem}
      <div className="mt-4 flex flex-wrap gap-3">
        <Button type="submit" className={`h-11 ${primaryButtonClass}`} disabled={isSaving}>
          {fillIn.lines.length === 1 ? 'Save this line' : `Save ${fillIn.lines.length} lines`}
        </Button>
        {isAnswered && !wording && (
          <Button
            type="button"
            variant="outline"
            className="h-11"
            onClick={() => setWording(Object.fromEntries(finished.map(({ id, text }) => [id, text])))}
          >
            Change the wording
          </Button>
        )}
      </div>
    </form>
  );
}

interface AmountChoiceProps {
  asksFor: Amount;
  choices: string[];
  onChange: (words: string) => void;
}

/** The amounts the lines give now, or another one. */
function AmountChoice({ asksFor, choices, onChange }: AmountChoiceProps) {
  const [isAnother, setIsAnother] = useState(false);
  const name = useId();

  return (
    <fieldset className="w-full">
      <legend className={labelClass}>Which one is right?</legend>
      <div className="mt-1 flex flex-wrap gap-2">
        {choices.map((choice) => (
          <Radio
            key={choice}
            name={name}
            onChoose={() => {
              setIsAnother(false);
              onChange(choice);
            }}
          >
            {choice}
          </Radio>
        ))}
        <Radio
          name={name}
          onChoose={() => {
            setIsAnother(true);
            onChange('');
          }}
        >
          Another amount
        </Radio>
      </div>
      {isAnother && (
        <div className="mt-3">
          <AmountField asksFor={asksFor} onChange={onChange} />
        </div>
      )}
    </fieldset>
  );
}

interface RadioProps {
  name: string;
  onChoose: () => void;
  children: React.ReactNode;
}

function Radio({ name, onChoose, children }: RadioProps) {
  return (
    <label className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 has-checked:border-blue-700 has-checked:bg-blue-50">
      <input
        type="radio"
        name={name}
        required
        className="h-5 w-5 accent-blue-700"
        onChange={onChoose}
      />
      {children}
    </label>
  );
}
