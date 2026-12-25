'use client';

import { useState } from 'react';
import { Pencil, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { addLine, deleteLine } from '@/lib/guideChanges';
import { whenLabel } from '@/lib/guideDays';
import { cn } from '@/lib/utils';
import { Problem } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { ChangeButton } from './ChangeButton';
import { EditLineForm, LineForm } from './LineForm';
import { PhoneForm } from './PhoneForm';
import { useDraft } from './ReviewContext';
import { lastLineAnchor, lineAnchor, numbered, NumberedLine, SHEET_HEADING } from './anchors';
import { filedUnder, OPTION_LABELS, PROBLEM_KINDS } from './labels';

/** Every line of the guide. Each can be edited or deleted, with or without a problem. */
export function SheetPanel() {
  const { review } = useDraft();

  return (
    <Panel aria-labelledby={SHEET_HEADING}>
      <h2 id={SHEET_HEADING} tabIndex={-1} className="text-lg font-semibold">
        Your sheet, line by line
      </h2>
      <PhoneNumbers />
      <ol className="mt-4 space-y-1">
        {numbered(review.lines).map((line) => (
          <SheetLineItem
            key={line.id}
            line={line}
            problems={review.problems.filter((problem) => problem.lineIds.includes(line.id))}
          />
        ))}
      </ol>
      <NewLine />
    </Panel>
  );
}

function PhoneNumbers() {
  const { daytimePhone, afterHoursPhone } = useDraft().review;
  const [isEditing, setIsEditing] = useState(false);

  if (isEditing) {
    return (
      <div className="mt-3">
        <PhoneForm focusAfter={() => SHEET_HEADING} onSaved={() => setIsEditing(false)} />
      </div>
    );
  }
  return (
    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm text-gray-700">
      <dl>
        <Phone label="Daytime phone" number={daytimePhone} />
        <Phone label="After-hours phone" number={afterHoursPhone} />
      </dl>
      <Button
        type="button"
        variant="outline"
        className="h-11"
        onClick={() => setIsEditing(true)}
      >
        Change the numbers
      </Button>
    </div>
  );
}

function Phone({ label, number }: { label: string; number: string }) {
  return (
    <div className="flex flex-wrap gap-x-1">
      <dt>{label}:</dt>
      <dd>{number || 'not given'}</dd>
    </div>
  );
}

function SheetLineItem({ line, problems }: { line: NumberedLine; problems: Problem[] }) {
  const [isEditing, setIsEditing] = useState(false);

  return (
    <li
      id={lineAnchor(line.id)}
      tabIndex={-1}
      className={cn(
        'scroll-mt-4 rounded-lg border border-transparent px-2 py-2 focus:border-blue-700',
        problems.length > 0 && 'border-amber-300 bg-amber-50'
      )}
    >
      {isEditing ? (
        <EditLineForm
          line={line}
          focusAfter={() => lineAnchor(line.id)}
          onClose={() => setIsEditing(false)}
        />
      ) : (
        <LineToRead line={line} problems={problems} onEdit={() => setIsEditing(true)} />
      )}
    </li>
  );
}

interface LineToReadProps {
  line: NumberedLine;
  problems: Problem[];
  onEdit: () => void;
}

function LineToRead({ line, problems, onEdit }: LineToReadProps) {
  const { chooseProblem } = useDraft();
  const details = [filedUnder(line), whenLabel(line), line.option && OPTION_LABELS[line.option]];

  return (
    <div className="flex flex-wrap gap-x-3">
      <span className="w-5 shrink-0 text-right text-gray-700" aria-hidden>
        {line.number}
      </span>
      <div className="min-w-0 flex-1">
        <p className="whitespace-pre-line wrap-anywhere">{line.text}</p>
        <p className="text-sm text-gray-700">{details.filter(Boolean).join(' · ')}</p>
        {problems.map((problem) => (
          <button
            key={problem.key}
            type="button"
            className="mr-4 min-h-8 text-left text-sm text-blue-800 underline"
            onClick={() => chooseProblem(problem.key)}
          >
            Problem: {PROBLEM_KINDS[problem.kind].label}
          </button>
        ))}
      </div>
      <div className="flex max-w-full flex-wrap self-start">
        <Button
          type="button"
          variant="ghost"
          size="icon-lg"
          aria-label={`Edit line ${line.number}`}
          onClick={onEdit}
        >
          <Pencil aria-hidden />
        </Button>
        <ChangeButton
          variant="ghost"
          size="icon-lg"
          className="min-h-10"
          aria-label={`Delete line ${line.number}`}
          change={deleteLine(line.id)}
          focusAfter={() => SHEET_HEADING}
        >
          <Trash2 aria-hidden />
        </ChangeButton>
      </div>
    </div>
  );
}

function NewLine() {
  const [isWriting, setIsWriting] = useState(false);
  if (isWriting) {
    return (
      <div className="mt-4">
        <LineForm
          label="Add a line"
          initial={{ text: '', topic: 'other', actionLevel: 'none' }}
          changeFor={addLine}
          focusAfter={lastLineAnchor}
          onClose={() => setIsWriting(false)}
        />
      </div>
    );
  }
  return (
    <Button
      type="button"
      variant="outline"
      className="mt-4 h-11"
      onClick={() => setIsWriting(true)}
    >
      Add a line
    </Button>
  );
}
