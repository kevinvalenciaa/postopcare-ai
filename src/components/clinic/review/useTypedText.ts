import { useState } from 'react';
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
  /** Whether the open problem has numbers filled in. Its form holds them, and goes with it. */
  const [isFillInStarted, setFillInStarted] = useState(false);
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

  function closeUnchanged() {
    setLines((before) => before.filter(hasChanged));
    setPhones((before) => (before && hasChanged(before) ? before : null));
  }

  return {
    lines,
    phones,
    isFillInStarted,
    stoppedAt,
    openLine,
    typeLine,
    closeLine,
    typePhones,
    closePhones,
    closeUnchanged,
    setFillInStarted,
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
  if (!isTable) return form;
  const initial = { ...form.initial, text: '' };
  return { ...form, initial, typed: initial, isWrittenOut: true };
}

export function editOf(line: SheetLine, problemKey: string | null): TypedLine {
  const initial = { text: line.text, topic: line.topic, ...LEFT_ALONE };
  const id = `edit-${line.id}`;
  return { id, line, problemKey, initial, typed: initial, isWrittenOut: false };
}

export function newLine(initial: WrittenLine, problemKey: string | null): TypedLine {
  const id = `new-line-${problemKey ?? 'sheet'}`;
  return { id, line: null, problemKey, initial, typed: initial, isWrittenOut: false };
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
}

/** The first form with something in it that isn't saved. */
export function findUnsaved(
  { lines, phones, isFillInStarted }: Pick<TypedText, 'lines' | 'phones' | 'isFillInStarted'>,
  review: GuideReview
): Unsaved | undefined {
  const form = lines.find(hasChanged);
  if (form) return { id: form.id, name: nameOf(form, review) };
  if (phones && hasChanged(phones)) return { id: PHONE_FORM, name: 'the phone numbers' };
  if (isFillInStarted) return { id: FILL_IN_FORM, name: 'what you filled in' };
  return undefined;
}

function nameOf({ line }: TypedLine, review: GuideReview): string {
  if (line === null) return 'the new line';
  const lines = review.status === 'draft' ? numbered(review) : [];
  const edited = lines.find(({ id }) => id === line.id);
  return edited ? `line ${edited.number}` : 'the line that was deleted';
}

function hasChanged<Fields extends object>({ initial, typed }: Typed<Fields>): boolean {
  const names = Object.keys(initial) as (keyof Fields)[];
  return names.some((name) => typed[name] !== initial[name]);
}
