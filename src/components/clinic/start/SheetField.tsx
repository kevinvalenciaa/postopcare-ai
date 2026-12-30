'use client';

import { useEffect, useRef } from 'react';
import { hintClass, inputClass, labelClass } from '../fieldStyles';

interface SheetFieldProps {
  sheet: string;
  maxLength: number;
  onChange: (sheet: string) => void;
}

/** It never cuts a long sheet off: the clinician sees how much is too much, and what to cut. */
export function SheetField({ sheet, maxLength, onChange }: SheetFieldProps) {
  const field = useRef<HTMLTextAreaElement>(null);
  const length = lengthOf(sheet);
  const problem = problemWith(sheet, length - maxLength);

  useEffect(() => field.current?.setCustomValidity(problem ?? ''), [problem]);

  return (
    <div>
      <label htmlFor="sheet" className={labelClass}>
        Recovery sheet
      </label>
      <p id="sheet-hint" className={hintClass}>
        <strong className="font-semibold">
          Paste your standard sheet, not one filled in for a patient.
        </strong>{' '}
        The text goes to OpenAI, whose model sorts it into lines. It doesn’t write or change any.
      </p>
      <textarea
        ref={field}
        id="sheet"
        required
        rows={12}
        className={inputClass}
        value={sheet}
        aria-describedby="sheet-hint sheet-length"
        aria-invalid={problem !== null}
        onChange={(event) => onChange(event.target.value)}
      />
      <p id="sheet-length" className={problem ? 'mt-1 text-sm font-medium text-red-800' : hintClass}>
        {problem ?? `${format(length)} of ${format(maxLength)} characters`}
      </p>
    </div>
  );
}

function problemWith(sheet: string, excess: number): string | null {
  if (excess > 0) return `Too long by ${format(excess)} characters. Shorten it to send it.`;
  if (sheet !== '' && !/[a-z]/i.test(sheet)) return 'There are no words in this text.';
  return null;
}

function format(count: number): string {
  return count.toLocaleString('en-US');
}

/** Counts an emoji as one character, as the API does. */
function lengthOf(text: string): number {
  return Array.from(text).length;
}
