'use client';

import { useState } from 'react';
import { hintClass, inputClass, labelClass } from '../fieldStyles';

const MAX_NAME_LENGTH = 200;

interface SurgeryFieldProps {
  surgeries: string[];
  onChange: (surgery: string) => void;
}

/** One of the surgeries with published sources, or the name of another one. */
export function SurgeryField({ surgeries, onChange }: SurgeryFieldProps) {
  const [isAnother, setIsAnother] = useState(false);

  return (
    <fieldset>
      <legend className={labelClass}>Surgery</legend>
      <div className="mt-2 space-y-2">
        {surgeries.map((surgery) => (
          <Choice
            key={surgery}
            onChoose={() => {
              setIsAnother(false);
              onChange(surgery);
            }}
          >
            {surgery}
          </Choice>
        ))}
        <Choice
          describedBy="another-surgery-hint"
          onChoose={() => {
            setIsAnother(true);
            onChange('');
          }}
        >
          Another surgery
        </Choice>
      </div>
      <p id="another-surgery-hint" className={hintClass}>
        For another surgery, we have no published source to compare your sheet with. We still look
        for what is missing, vague or contradictory.
      </p>
      {isAnother && (
        <label className={`${labelClass} mt-3`}>
          Name of the surgery
          <input
            required
            className={inputClass}
            pattern=".*\S.*"
            title="The name of the surgery"
            maxLength={MAX_NAME_LENGTH}
            onChange={(event) => onChange(event.target.value)}
          />
        </label>
      )}
    </fieldset>
  );
}

interface ChoiceProps {
  describedBy?: string;
  onChoose: () => void;
  children: React.ReactNode;
}

function Choice({ describedBy, onChoose, children }: ChoiceProps) {
  return (
    <label className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 py-2 has-checked:border-blue-700 has-checked:bg-blue-50">
      <input
        type="radio"
        name="surgery"
        required
        className="h-5 w-5 accent-blue-700"
        aria-describedby={describedBy}
        onChange={onChoose}
      />
      {children}
    </label>
  );
}
