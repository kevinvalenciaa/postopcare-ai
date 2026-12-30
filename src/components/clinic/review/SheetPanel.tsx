import { whenLabel } from '@/lib/guideDays';
import { cn } from '@/lib/utils';
import { GuideReview } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { NumberedLine, NumberedProblem } from './anchors';
import { ACTION_LABELS, TOPIC_LABELS } from './labels';

interface SheetPanelProps {
  lines: NumberedLine[];
  problems: NumberedProblem[];
  phones: Pick<GuideReview, 'daytimePhone' | 'afterHoursPhone'>;
}

export function SheetPanel({ lines, problems, phones }: SheetPanelProps) {
  return (
    <Panel aria-labelledby="sheet-heading">
      <h2 id="sheet-heading" className="text-lg font-semibold">
        Your sheet, line by line
      </h2>
      <dl className="mt-2 text-sm text-gray-700">
        <Phone label="Daytime phone" number={phones.daytimePhone} />
        <Phone label="After-hours phone" number={phones.afterHoursPhone} />
      </dl>
      <ol className="mt-4 space-y-2">
        {lines.map((line) => (
          <SheetLineItem
            key={line.id}
            line={line}
            problems={problems.filter((problem) => problem.lines.includes(line))}
          />
        ))}
      </ol>
    </Panel>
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

function SheetLineItem({ line, problems }: { line: NumberedLine; problems: NumberedProblem[] }) {
  const filedUnder = [TOPIC_LABELS[line.topic], ACTION_LABELS[line.actionLevel], whenLabel(line)];

  return (
    <li
      id={line.anchor}
      tabIndex={-1}
      className={cn(
        'flex scroll-mt-4 gap-3 rounded-lg border border-transparent px-3 py-2 target:border-blue-700',
        problems.length > 0 && 'border-amber-300 bg-amber-50'
      )}
    >
      <span className="w-6 shrink-0 text-right text-gray-700" aria-hidden>
        {line.number}
      </span>
      <div className="min-w-0">
        <p className="whitespace-pre-line wrap-anywhere">{line.text}</p>
        <p className="text-sm text-gray-700">
          {filedUnder.filter(Boolean).join(' · ')}
          {problems.map((problem) => (
            <span key={problem.key}>
              {' · '}
              <a href={`#${problem.anchor}`} className="text-blue-800 underline">
                Problem {problem.number}
              </a>
            </span>
          ))}
        </p>
      </div>
    </li>
  );
}
