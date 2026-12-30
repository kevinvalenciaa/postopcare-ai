'use client';

import { useState } from 'react';
import { CoveredSurgery } from '@/types/clinicGuide';
import { hintClass, inputClass, labelClass } from '../fieldStyles';
import { useSurgeryAnswer } from './useSurgeryAnswer';

const MAX_NAME_LENGTH = 200;

interface SurgeryFieldProps {
  surgeries: CoveredSurgery[];
  chosen: string;
  onChange: (surgery: string) => void;
}

/** One of the surgeries with published sources, or the name of another one. */
export function SurgeryField({ surgeries, chosen, onChange }: SurgeryFieldProps) {
  const [isAnother, setIsAnother] = useState(false);

  return (
    <fieldset>
      <legend className={labelClass}>Surgery</legend>
      <div className="mt-2 space-y-2">
        {surgeries.map(({ name }) => (
          <Choice
            key={name}
            onChoose={() => {
              setIsAnother(false);
              onChange(name);
            }}
          >
            {name}
          </Choice>
        ))}
        <Choice
          onChoose={() => {
            setIsAnother(true);
            onChange('');
          }}
        >
          Another surgery
        </Choice>
      </div>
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
      <p role="status" className={hintClass}>
        {chosen.trim() && <ComparedWith name={chosen} />}
      </p>
    </fieldset>
  );
}

function ComparedWith({ name }: { name: string }) {
  const answer = useSurgeryAnswer(name);
  if (!answer) return null;
  if ('surgery' in answer && answer.publishers.length > 0) {
    return `We compare your sheet with sources on ${answer.surgery.name.toLowerCase()} from: ${answer.publishers.join('; ')}.`;
  }
  return (
    <>
      We have no published source under this name to compare your sheet with. We still look for what
      is missing, vague or contradictory.
    </>
  );
}

interface ChoiceProps {
  onChoose: () => void;
  children: React.ReactNode;
}

function Choice({ onChoose, children }: ChoiceProps) {
  return (
    <label className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 py-2 has-checked:border-blue-700 has-checked:bg-blue-50">
      <input
        type="radio"
        name="surgery"
        required
        className="h-5 w-5 accent-blue-700"
        onChange={onChoose}
      />
      {children}
    </label>
  );
}
