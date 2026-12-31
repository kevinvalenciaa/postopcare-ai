'use client';

import { useId } from 'react';
import { changeLines } from '@/lib/guideChanges';
import { Reading } from '@/types/clinicGuide';
import { LineGroup } from '@/types/patientGuide';
import { GROUPS } from '../../../patient/groups';
import { ChangeButton } from '../ChangeButton';
import { useDraft } from '../ReviewContext';
import { NumberedLine } from '../anchors';
import { LEFT_ALONE } from '../useTypedText';

const READINGS: Record<Reading['side'], { label: string; group: LineGroup }> = {
  do: { label: 'These are OK', group: 'do' },
  dont: { label: 'These are don’ts', group: 'avoid' },
};

interface ReadingButtonsProps {
  line: NumberedLine;
  readings: Reading[];
}

/** Settles an unclear list in one click. Its items stay as they are. */
export function ReadingButtons({ line, readings }: ReadingButtonsProps) {
  return (
    <ul className="space-y-3">
      {readings.map((reading) => (
        <ReadingButton key={reading.side} line={line} reading={reading} />
      ))}
    </ul>
  );
}

function ReadingButton({ line, reading }: { line: NumberedLine; reading: Reading }) {
  const { focusOnNextProblem } = useDraft();
  const { label, group } = READINGS[reading.side];
  const patientGroup = line.topic === 'medicines' ? 'medicines' : group; // core/patient_groups.py
  const [newHeading] = reading.text.split('\n');
  const previewId = useId();

  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-1">
      <ChangeButton
        className="sm:w-40"
        aria-describedby={previewId}
        change={changeLines([
          { line, written: { text: reading.text, topic: line.topic, ...LEFT_ALONE } },
        ])}
        focusAfter={focusOnNextProblem}
      >
        {label}
      </ChangeButton>
      <p id={previewId} className="min-w-48 flex-1 text-sm wrap-anywhere text-gray-700">
        Patients read “{newHeading}” above the list, under “{GROUPS[patientGroup].title}”.
      </p>
    </li>
  );
}
