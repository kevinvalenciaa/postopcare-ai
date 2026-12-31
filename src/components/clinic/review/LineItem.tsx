'use client';

import { Pencil, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { deleteLine } from '@/lib/guideChanges';
import { whenLabel } from '@/lib/guideDays';
import { cn } from '@/lib/utils';
import { Problem } from '@/types/clinicGuide';
import { Tag } from '../Tag';
import { audienceLabel } from '../audiences';
import { ChangeButton } from './ChangeButton';
import { EditLineForm } from './LineForm';
import { LineText } from './LineText';
import { FocusAfter, useDraft } from './ReviewContext';
import { lineAnchor, NumberedLine } from './anchors';
import { filedUnder, PROBLEM_KINDS } from './labels';
import { formFor, isInSheet } from './useTypedText';

interface LineItemProps {
  line: NumberedLine;
  focusAfterDelete: FocusAfter;
  /** What to read the line against. */
  children?: React.ReactNode;
}

/** One line of the guide, or its form while it is edited. */
export function LineItem({ line, focusAfterDelete, children }: LineItemProps) {
  const { review, openProblem, typedText, openLineForm } = useDraft();
  const problems = review.problems.filter((problem) => problem.lineIds.includes(line.id));
  const form = typedText.lines.find(
    (each) => each.line?.id === line.id && isInSheet(each, openProblem)
  );

  return (
    <li
      id={lineAnchor(line.id)}
      tabIndex={-1}
      className={cn(
        'scroll-mt-4 rounded-lg border border-transparent px-2 py-2 focus:border-blue-700',
        problems.length > 0 && 'border-amber-300 bg-amber-50'
      )}
    >
      {form ? (
        <EditLineForm form={form} line={line} focusAfter={() => lineAnchor(line.id)} />
      ) : (
        <LineToRead
          line={line}
          problems={problems}
          onEdit={() => openLineForm(formFor(line, null, review))}
          focusAfterDelete={focusAfterDelete}
        />
      )}
      {children}
    </li>
  );
}

interface LineToReadProps {
  line: NumberedLine;
  problems: Problem[];
  onEdit: () => void;
  focusAfterDelete: FocusAfter;
}

function LineToRead({ line, problems, onEdit, focusAfterDelete }: LineToReadProps) {
  const { chooseProblem } = useDraft();
  const details = [filedUnder(line), whenLabel(line)];

  return (
    <div className="flex flex-wrap gap-x-3">
      <span className="w-5 shrink-0 text-right text-gray-700" aria-hidden>
        {line.number}
      </span>
      <div className="min-w-0 flex-1">
        <div className="wrap-anywhere">
          <LineText text={line.text} />
        </div>
        <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-gray-700">
          {line.option && <Tag tone="blue">{audienceLabel(line.option)}</Tag>}
          {details.filter(Boolean).join(' · ')}
        </p>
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
          focusAfter={focusAfterDelete}
        >
          <Trash2 aria-hidden />
        </ChangeButton>
      </div>
    </div>
  );
}
