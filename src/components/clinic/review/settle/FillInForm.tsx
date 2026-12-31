'use client';

import { useId } from 'react';
import { Button } from '@/components/ui/button';
import { changeLines } from '@/lib/guideChanges';
import { Amount, FillIn, SheetLine } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { audienceOf, forWhom } from '../../audiences';
import { inputClass, labelClass } from '../../fieldStyles';
import { useDraft } from '../ReviewContext';
import { FILL_IN_FORM } from '../anchors';
import { GROUP_LABELS } from '../labels';
import { useLineGroup } from '../useLineGroup';
import { useSave } from '../useSave';
import { LEFT_ALONE } from '../useTypedText';
import { AmountField } from './AmountFields';
import { ANOTHER_AMOUNT, EMPTY_AMOUNT, TypedAmount } from './amounts';
import { amountsIn, answerTo, finishedLine, NOTHING_FILLED_IN } from './finishedLine';

/** Asks for numbers, puts them into the lines' own words, and shows the lines before saving. */
export function FillInForm({ fillIn, problemKey }: { fillIn: FillIn; problemKey: string }) {
  const { review, focusOnNextProblem, typedText } = useDraft();
  const filledIn = typedText.filledIn[problemKey] ?? NOTHING_FILLED_IN;
  const { wording } = filledIn;
  const amounts = amountsIn(fillIn);
  const isAnswered = amounts.every((amount) => answerTo(amount, filledIn) !== null);
  const finished = fillIn.lines.map((line) => ({
    id: line.lineId,
    text: finishedLine(line, filledIn),
    line: review.lines.find(({ id }) => id === line.lineId)!,
  }));

  const { submit, isSaving, problem } = useSave({
    change: changeLines(
      finished.map(({ id, text, line }) => ({ id, text, topic: line.topic, ...LEFT_ALONE }))
    ),
    focusAfter: focusOnNextProblem,
    onSaved: () => typedText.clearFilledIn(problemKey),
  });

  function setWording(changed: Record<number, string>) {
    typedText.fillIn(problemKey, { wording: changed });
  }

  return (
    <form
      id={FILL_IN_FORM}
      tabIndex={-1}
      aria-label="Fill in the numbers"
      className="scroll-mt-4 rounded-lg focus:outline-2 focus:outline-offset-4 focus:outline-blue-700"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      {!wording && (
        <div className="flex flex-wrap gap-x-6 gap-y-3">
          {amounts.map((amount) => {
            const field = {
              asksFor: amount,
              typed: filledIn.amounts[amount] ?? EMPTY_AMOUNT,
              onChange: (changes: Partial<TypedAmount>) =>
                typedText.typeAmount(problemKey, amount, changes),
            };
            return fillIn.choices.length > 0 ? (
              <AmountChoice key={amount} choices={fillIn.choices} {...field} />
            ) : (
              <AmountField key={amount} {...field} />
            );
          })}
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
        {isAnswered &&
          finished.map(({ id, text, line }) => <NewPlace key={id} text={text} line={line} />)}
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

/** Says so if the finished line leaves the group it is in, or is for other patients. */
function NewPlace({ text, line }: { text: string; line: SheetLine }) {
  const { group, audience } = useLineGroup(text, line);
  const news = [
    group !== line.actionLevel && `It will go under “${GROUP_LABELS[group]}”.`,
    audience !== audienceOf(line.option) && `It will be ${forWhom(audience)}.`,
  ].filter(Boolean);
  if (news.length === 0) return null;
  return (
    <p aria-live="polite" className="mt-2 text-sm font-medium">
      {news.join(' ')}
    </p>
  );
}

interface AmountChoiceProps {
  asksFor: Amount;
  choices: string[];
  typed: TypedAmount;
  onChange: (changes: Partial<TypedAmount>) => void;
}

/** The amounts the lines give now, or another one. */
function AmountChoice({ asksFor, choices, typed, onChange }: AmountChoiceProps) {
  const name = useId();

  return (
    <fieldset className="w-full">
      <legend className={labelClass}>Which one is right?</legend>
      <div className="mt-1 flex flex-wrap gap-2">
        {choices.map((choice) => (
          <Radio
            key={choice}
            name={name}
            isChosen={typed.choice === choice}
            onChoose={() => onChange({ choice })}
          >
            {choice}
          </Radio>
        ))}
        <Radio
          name={name}
          isChosen={typed.choice === ANOTHER_AMOUNT}
          onChoose={() => onChange({ choice: ANOTHER_AMOUNT })}
        >
          Another amount
        </Radio>
      </div>
      {typed.choice === ANOTHER_AMOUNT && (
        <div className="mt-3">
          <AmountField asksFor={asksFor} typed={typed} onChange={onChange} />
        </div>
      )}
    </fieldset>
  );
}

interface RadioProps {
  name: string;
  isChosen: boolean;
  onChoose: () => void;
  children: React.ReactNode;
}

function Radio({ name, isChosen, onChoose, children }: RadioProps) {
  return (
    <label className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 has-checked:border-blue-700 has-checked:bg-blue-50">
      <input
        type="radio"
        name={name}
        checked={isChosen}
        required
        className="h-5 w-5 accent-blue-700"
        onChange={onChoose}
      />
      {children}
    </label>
  );
}
