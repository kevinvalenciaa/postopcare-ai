import { useState } from 'react';
import {
  ActionLevel,
  Amount,
  GuideReview,
  Phones,
  Problem,
  SheetLine,
  WrittenLine,
} from '@/types/clinicGuide';
import { audienceOf } from '../audiences';
import { FILL_IN_FORM, numbered, PHONE_FORM } from './anchors';
import { EMPTY_AMOUNT, TypedAmount } from './settle/amounts';
import { FilledIn, finishedLine, isStarted, NOTHING_FILLED_IN } from './settle/finishedLine';

/** What a form held when it opened, and what it holds now. */
interface Typed<Fields> {
  initial: Fields;
  typed: Fields;
}

export interface TypedLine extends Typed<WrittenLine> {
  /** Also the id of its text field. */
  id: string;
  /** The line it edits, as it was. Null for a new line. */
  line: SheetLine | null;
  /** The problem it was opened from. Null if it was opened from the sheet. */
  problemKey: string | null;
}

/**
 * Holds what is being typed in the forms, outside of them. A form can leave the page at any time,
 * such as when another tab deletes its line, and what was typed has to survive that.
 */
export function useTypedText() {
  const [lines, setLines] = useState<TypedLine[]>([]);
  const [phones, setPhones] = useState<Typed<Phones> | null>(null);
  /** By the key of the problem that it settles. */
  const [filledIn, setFilledIn] = useState<Record<string, FilledIn>>({});
  /** The form that kept the guide from being approved. */
  const [stoppedAt, setStoppedAt] = useState<string | null>(null);

  /** Moves the form if it is already open elsewhere. */
  function openLine(form: TypedLine) {
    setLines((before) => {
      const { typed } = before.find(({ id }) => id === form.id) ?? form;
      return [...before.filter(({ id }) => id !== form.id), { ...form, typed }];
    });
  }

  function typeLine(id: string, changes: Partial<WrittenLine>) {
    setLines((before) =>
      before.map((form) =>
        form.id === id ? { ...form, typed: { ...form.typed, ...changes } } : form
      )
    );
  }

  function closeLine(id: string) {
    setLines((before) => before.filter((form) => form.id !== id));
    setStoppedAt(null);
  }

  /** `current` is what the guide says now, for a form that wasn't open yet. */
  function typePhones(current: Phones, changes: Partial<Phones>) {
    setPhones((before) => {
      const { initial, typed } = before ?? { initial: current, typed: current };
      return { initial, typed: { ...typed, ...changes } };
    });
  }

  function closePhones() {
    setPhones(null);
    setStoppedAt(null);
  }

  function fillIn(problemKey: string, changes: Partial<FilledIn>) {
    setFilledIn((before) => ({
      ...before,
      [problemKey]: { ...NOTHING_FILLED_IN, ...before[problemKey], ...changes },
    }));
  }

  function typeAmount(problemKey: string, asksFor: Amount, changes: Partial<TypedAmount>) {
    setFilledIn((before) => {
      const { amounts, wording } = before[problemKey] ?? NOTHING_FILLED_IN;
      const typed = { ...EMPTY_AMOUNT, ...amounts[asksFor], ...changes };
      return { ...before, [problemKey]: { wording, amounts: { ...amounts, [asksFor]: typed } } };
    });
  }

  function clearFilledIn(problemKey: string) {
    fillIn(problemKey, NOTHING_FILLED_IN);
  }

  function closeUnchanged() {
    setLines((before) => before.filter(hasChanged));
    setPhones((before) => (before && hasChanged(before) ? before : null));
  }

  return {
    lines,
    phones,
    filledIn,
    stoppedAt,
    openLine,
    typeLine,
    closeLine,
    typePhones,
    closePhones,
    fillIn,
    typeAmount,
    clearFilledIn,
    closeUnchanged,
    setStoppedAt,
  };
}

export type TypedText = ReturnType<typeof useTypedText>;

/** The line's words then decide its group and whom it is for. */
export const LEFT_ALONE = { actionLevel: null, audience: null };

export function editOf(line: SheetLine, problemKey: string | null): TypedLine {
  const initial = { text: line.text, topic: line.topic, ...LEFT_ALONE };
  return { id: `edit-${line.id}`, line, problemKey, initial, typed: initial };
}

/** The lines that someone filled in for a problem that is gone, such as with its line. */
export function editsOfGoneProblems(
  filledIn: Record<string, FilledIn>,
  before: GuideReview,
  now: GuideReview
): TypedLine[] {
  if (before.status !== 'draft') return [];
  const left = now.status === 'draft' ? now.problems.map(({ key }) => key) : [];
  const gone = before.problems.filter(({ key }) => !left.includes(key));
  return gone.flatMap((problem) => {
    const typed = filledIn[problem.key];
    if (!problem.fillIn || !typed || !isStarted(typed)) return [];
    return problem.fillIn.lines.map((line) => {
      const form = editOf(before.lines.find(({ id }) => id === line.lineId)!, problem.key);
      return { ...form, typed: { ...form.typed, text: finishedLine(line, typed) } };
    });
  });
}

export function newLine(initial: WrittenLine, problemKey: string | null): TypedLine {
  return { id: `new-line-${problemKey ?? 'sheet'}`, line: null, problemKey, initial, typed: initial };
}

/**
 * For a line that is gone. Its group stays, unless it was plain advice, which nobody chose. It is
 * still for the same patients.
 */
export function asNewLine(form: TypedLine): TypedLine {
  const actionLevel = form.typed.actionLevel ?? urgentOnly(form.line?.actionLevel ?? 'none');
  const audience = form.typed.audience ?? (form.line && audienceOf(form.line.option));
  return { ...form, line: null, typed: { ...form.typed, actionLevel, audience } };
}

export function urgentOnly(actionLevel: ActionLevel): ActionLevel | null {
  return actionLevel === 'none' ? null : actionLevel;
}

/** A problem shows its own forms while it is open. After that, the sheet shows what was typed. */
export function isInSheet(form: TypedLine, openProblem: Problem | undefined): boolean {
  if (form.problemKey === null) return true;
  return form.problemKey !== openProblem?.key && hasChanged(form);
}

export interface Unsaved {
  id: string;
  /** As in "Save or cancel line 6 first". */
  name: string;
  /** The problem that has to be open to show it. */
  problemKey?: string;
}

/** The first form with something in it that isn't saved. */
export function findUnsaved(
  { lines, phones, filledIn }: Pick<TypedText, 'lines' | 'phones' | 'filledIn'>,
  review: GuideReview
): Unsaved | undefined {
  const form = lines.find(hasChanged);
  if (form) return { id: form.id, name: nameOf(form, review) };
  if (phones && hasChanged(phones)) return { id: PHONE_FORM, name: 'the phone numbers' };
  const problems = review.status === 'draft' ? review.problems : [];
  const problem = problems.find(({ key }) => filledIn[key] && isStarted(filledIn[key]));
  if (!problem) return undefined;
  return { id: FILL_IN_FORM, name: 'what you filled in', problemKey: problem.key };
}

function nameOf({ line }: TypedLine, review: GuideReview): string {
  if (line === null) return 'the new line';
  if (review.status !== 'draft') return 'the line you changed';
  const edited = numbered(review).find(({ id }) => id === line.id);
  return edited ? `line ${edited.number}` : 'the line that was deleted';
}

function hasChanged<Fields extends object>({ initial, typed }: Typed<Fields>): boolean {
  const names = Object.keys(initial) as (keyof Fields)[];
  return names.some((name) => typed[name] !== initial[name]);
}
