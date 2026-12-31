import { useRef, useState } from 'react';
import { isStillAsShown } from '@/lib/shownLine';
import {
  ActionLevel,
  DraftReview,
  GuideReview,
  Phones,
  Problem,
  SheetLine,
  WrittenLine,
} from '@/types/clinicGuide';
import { audienceOf } from '../audiences';
import { FILL_IN_FORM, numbered, PHONE_FORM } from './anchors';
import {
  FilledIn,
  filledInFor,
  finishedLine,
  isStarted,
  LineTexts,
  textsOf,
} from './settle/finishedLine';

type FilledInByProblem = Partial<Record<string, FilledIn>>;

export const MAX_LINE_LENGTH = 12_000; // MAX_TEXT_LENGTH in src/backend/api/typed_text.py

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
  /** Whether each row that is typed becomes a line, in the place of a table. */
  isWrittenOut: boolean;
}

/**
 * Holds what is being typed in the forms, outside of them. A form can leave the page at any time,
 * such as when another tab deletes its line, and what was typed has to survive that.
 */
export function useTypedText() {
  const [lines, setLines] = useState<TypedLine[]>([]);
  const [phones, setPhones] = useState<Typed<Phones> | null>(null);
  /** By the key of the problem that it settles. */
  const [filledIn, setFilledIn] = useState<FilledInByProblem>({});
  /** The form that kept the guide from being approved. */
  const [stoppedAt, setStoppedAt] = useState<string | null>(null);
  const movedToNewLines = useRef(0);

  /** Moves the form if it is already open elsewhere. It stays a form for the line as it was then. */
  function openLine(form: TypedLine) {
    setLines((before) => {
      const open = before.find(({ id }) => id === form.id);
      const moved = open && hasChanged(open) ? { ...open, problemKey: form.problemKey } : form;
      return [...before.filter(({ id }) => id !== form.id), moved];
    });
  }

  function replaceLine(id: string, form: TypedLine) {
    setLines((before) => before.map((each) => (each.id === id ? form : each)));
  }

  /** Makes what was typed a change to the line as it is now. */
  function carryOver(form: TypedLine, now: SheetLine) {
    replaceLine(form.id, carriedOver(form, now));
  }

  /** Leaves the line alone, and returns the id of the form for the new one. */
  function moveToNewLine(form: TypedLine): string {
    movedToNewLines.current += 1;
    const id = `new-line-${movedToNewLines.current}`;
    replaceLine(form.id, { ...asNewLine(form), id, problemKey: null });
    return id;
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

  /** `lines` is what the lines of the problem say now. */
  function fillIn(
    problemKey: string,
    lines: LineTexts,
    change: (before: FilledIn) => Partial<FilledIn>
  ) {
    setFilledIn((all) => {
      const before = filledInFor(lines, all[problemKey]);
      return { ...all, [problemKey]: { ...before, ...change(before) } };
    });
  }

  function clearFilledIn(problemKey: string) {
    setFilledIn((all) => ({ ...all, [problemKey]: undefined }));
  }

  function closeUnchanged() {
    setLines((before) => before.filter(hasChanged));
    setPhones((before) => (before && hasChanged(before) ? before : null));
  }

  /** A line can change under a form. The form stays only if it has something to add to that. */
  function closeOutdated(review: GuideReview) {
    setLines((before) => before.filter((form) => !isDoneWith(form, review)));
  }

  return {
    lines,
    phones,
    filledIn,
    stoppedAt,
    openLine,
    carryOver,
    moveToNewLine,
    typeLine,
    closeLine,
    typePhones,
    closePhones,
    fillIn,
    clearFilledIn,
    closeUnchanged,
    closeOutdated,
    setStoppedAt,
  };
}

export type TypedText = ReturnType<typeof useTypedText>;

/** The line's words then decide its group and whom it is for. */
export const LEFT_ALONE = { actionLevel: null, audience: null };

/** Nobody can reword a table, so its form starts empty. */
export function formFor(
  line: SheetLine,
  problemKey: string | null,
  { problems }: DraftReview
): TypedLine {
  const form = editOf(line, problemKey);
  const isTable = problems.some((each) => each.isTable && each.lineIds.includes(line.id));
  return isTable ? asWrittenOut(form) : form;
}

function asWrittenOut(form: TypedLine): TypedLine {
  const initial = { ...form.initial, text: '' };
  return { ...form, initial, typed: initial, isWrittenOut: true };
}

export function editOf(line: SheetLine, problemKey: string | null): TypedLine {
  const initial = { text: line.text, topic: line.topic, ...LEFT_ALONE };
  const id = `edit-${line.id}`;
  return { id, line, problemKey, initial, typed: initial, isWrittenOut: false };
}

/** Whether the guide has something else by now under the id of the line that a form is for. */
export function isOutdated({ line }: TypedLine, now: SheetLine): boolean {
  return line !== null && !isStillAsShown(now, line);
}

/** What was typed, on top of the line as it is now. What was left alone follows the line. */
export function carriedOver(form: TypedLine, now: SheetLine): TypedLine {
  const edit = editOf(now, form.problemKey);
  const opened = form.isWrittenOut ? asWrittenOut(edit) : edit;
  return { ...opened, typed: { ...opened.initial, ...changesIn(form) } };
}

function isDoneWith(form: TypedLine, review: GuideReview): boolean {
  if (form.line === null) return false;
  const now = lineIn(review, form.line.id);
  if (!now) return !hasChanged(form);
  return isOutdated(form, now) && !hasChanged(carriedOver(form, now));
}

function lineIn(review: GuideReview, lineId: number): SheetLine | undefined {
  if (review.status !== 'draft') return undefined;
  return review.lines.find(({ id }) => id === lineId);
}

/** What someone filled in, as text, once there are no boxes any more for those lines. */
export function finishedLinesToOffer(
  filledIn: FilledInByProblem,
  before: GuideReview,
  now: GuideReview
): TypedLine[] {
  if (before.status !== 'draft') return [];
  return before.problems.flatMap(({ key, fillIn }) => {
    if (!fillIn) return [];
    const typed = filledInFor(textsOf(fillIn, before), filledIn[key]);
    if (!isStarted(typed) || isInBoxes(typed, key, now)) return [];
    return fillIn.lines.map((line) => {
      const form = editOf(lineIn(before, line.lineId)!, null);
      const text = finishedLine(line, typed);
      const actionLevel = typed.groups[line.lineId] ?? null;
      return { ...form, typed: { ...form.typed, text, actionLevel } };
    });
  });
}

/** Whether the problem is still there, about lines that say the same. */
function isInBoxes(typed: FilledIn, problemKey: string, now: GuideReview): boolean {
  if (now.status !== 'draft') return false;
  const fillIn = now.problems.find(({ key }) => key === problemKey)?.fillIn;
  return Boolean(fillIn) && filledInFor(textsOf(fillIn!, now), typed) === typed;
}

export function newLine(initial: WrittenLine, problemKey: string | null): TypedLine {
  const id = `new-line-${problemKey ?? 'sheet'}`;
  return { id, line: null, problemKey, initial, typed: initial, isWrittenOut: false };
}

/**
 * For a line that is gone, or that somebody else changed. Its group stays, unless it was plain advice, which nobody chose. It is
 * still for the same patients.
 */
export function asNewLine(form: TypedLine): TypedLine {
  const actionLevel = form.typed.actionLevel ?? urgentOnly(form.line?.actionLevel ?? 'none');
  const audience = form.typed.audience ?? (form.line && audienceOf(form.line.option));
  const typed = { ...form.typed, actionLevel, audience };
  return { ...form, line: null, typed, isWrittenOut: false };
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
  const problem = review.status === 'draft' && startedProblem(filledIn, review);
  if (!problem) return undefined;
  return { id: FILL_IN_FORM, name: 'what you filled in', problemKey: problem.key };
}

/** The first problem with something in its boxes. It may have had boxes before, and none now. */
function startedProblem(filledIn: FilledInByProblem, review: DraftReview): Problem | undefined {
  return review.problems.find(
    ({ key, fillIn }) => fillIn && isStarted(filledInFor(textsOf(fillIn, review), filledIn[key]))
  );
}

function nameOf({ line }: TypedLine, review: GuideReview): string {
  if (line === null) return 'the new line';
  if (review.status !== 'draft') return 'the line you changed';
  const edited = numbered(review).find(({ id }) => id === line.id);
  return edited ? `line ${edited.number}` : 'the line that was deleted';
}

function hasChanged<Fields extends object>(form: Typed<Fields>): boolean {
  return Object.keys(changesIn(form)).length > 0;
}

/** The fields that hold something else than when the form opened. */
export function changesIn<Fields extends object>({
  initial,
  typed,
}: Typed<Fields>): Partial<Fields> {
  const names = Object.keys(initial) as (keyof Fields)[];
  const changed = names.filter((name) => typed[name] !== initial[name]);
  return Object.fromEntries(changed.map((name) => [name, typed[name]])) as Partial<Fields>;
}
