'use client';

import { useEffect, useId } from 'react';
import { Button } from '@/components/ui/button';
import { changeLines } from '@/lib/guideChanges';
import { ActionLevel, Amount, FillIn, LineGroup, SheetLine } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { audienceOf, forWhom } from '../../audiences';
import { inputClass, labelClass } from '../../fieldStyles';
import { useDraft } from '../ReviewContext';
import { GroupField } from '../LineForm';
import { FILL_IN_FORM } from '../anchors';
import { GROUP_LABELS } from '../labels';
import { stillChosen, useLineGroup } from '../useLineGroup';
import { useSave } from '../useSave';
import { LEFT_ALONE, urgentOnly } from '../useTypedText';
import { AmountField } from './AmountFields';
import { ANOTHER_AMOUNT, EMPTY_AMOUNT, TypedAmount } from './amounts';
import {
  amountsIn,
  answerTo,
  FilledIn,
  filledInFor,
  finishedLine,
  LineTexts,
  textsOf,
} from './finishedLine';

/** Asks for numbers, puts them into the lines' own words, and shows the lines before saving. */
export function FillInForm({ fillIn, problemKey }: { fillIn: FillIn; problemKey: string }) {
  const { review, focusOnNextProblem, typedText } = useDraft();
  const lineTexts = textsOf(fillIn, review);
  const filledIn = filledInFor(lineTexts, typedText.filledIn[problemKey]);
  const { wording, groups, refused } = filledIn;
  const amounts = amountsIn(fillIn);
  const isAnswered = amounts.every((amount) => answerTo(amount, filledIn) !== null);
  const finished = fillIn.lines.map((line) => ({
    id: line.lineId,
    text: finishedLine(line, filledIn),
    line: review.lines.find(({ id }) => id === line.lineId)!,
  }));

  const { submit, isSaving, problem } = useSave({
    change: changeLines(
      finished.map(({ id, text, line }) => {
        const actionLevel = wording ? (groups[id] ?? null) : urgentOnly(line.actionLevel);
        return { line, written: { ...LEFT_ALONE, text, topic: line.topic, actionLevel } };
      })
    ),
    focusAfter: focusOnNextProblem,
    onSaved: () => typedText.clearFilledIn(problemKey),
    onGroupMissing: () => change(() => ({ refused: wording })),
  });

  function change(changes: (before: FilledIn) => Partial<FilledIn>) {
    typedText.fillIn(problemKey, lineTexts, changes);
  }

  function typeAmount(asksFor: Amount, changes: Partial<TypedAmount>) {
    change(({ amounts }) => ({
      amounts: { ...amounts, [asksFor]: { ...EMPTY_AMOUNT, ...amounts[asksFor], ...changes } },
    }));
  }

  function reword(changes: LineTexts) {
    change((before) => ({ wording: { ...before.wording, ...changes } }));
  }

  function chooseGroup(lineId: number, group: ActionLevel | null) {
    change(({ groups }) => ({ groups: { ...groups, [lineId]: group } }));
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
              onChange: (changes: Partial<TypedAmount>) => typeAmount(amount, changes),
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
          finished.map(({ id, text, line }) => (
            <div key={id} className="not-first:mt-3">
              <label className={labelClass}>
                Patients will read
                <textarea
                  required
                  rows={2}
                  className={inputClass}
                  value={text}
                  onChange={(event) => reword({ [id]: event.target.value })}
                />
              </label>
              <RewordedPlace
                text={text}
                line={line}
                refusedText={refused?.[id] ?? null}
                chosen={groups[id]}
                onChange={(group) => chooseGroup(id, group)}
              />
            </div>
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
          !wording &&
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
            onClick={() => reword(Object.fromEntries(finished.map(({ id, text }) => [id, text])))}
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
  return <PlaceChange line={line} place={useLineGroup(text, line)} />;
}

function PlaceChange({ line, place }: { line: SheetLine; place: LineGroup }) {
  const { group, audience } = place;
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

interface RewordedPlaceProps {
  text: string;
  line: SheetLine;
  refusedText: string | null;
  /** Undefined as long as the clinician hasn't chosen a group. */
  chosen: ActionLevel | null | undefined;
  onChange: (group: ActionLevel | null) => void;
}

/** Asks for the group if the reworded line no longer fits the one it is in. */
function RewordedPlace({ text, line, refusedText, chosen, onChange }: RewordedPlaceProps) {
  const place = useLineGroup(text, line, refusedText);
  const shown = stillChosen(chosen ?? null, place);
  const isRuledOut = Boolean(chosen) && shown === null;
  // The form has to save the group that is selected here.
  useEffect(() => {
    if (isRuledOut) onChange(null);
  }, [isRuledOut, onChange]);
  const isAsked = place.mustChoose || chosen !== undefined;
  return (
    <>
      {isAsked && <GroupField lineGroup={place} chosen={shown} onChange={onChange} />}
      <PlaceChange line={line} place={place} />
    </>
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
