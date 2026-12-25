import { GuideLine, LineGroup } from '@/types/patientGuide';
import { DatedLineList } from './LineList';
import { GROUPS, linesInGroup } from './groups';

/** A section's lines. A warning or a "usually normal" line says so, since its text may not. */
export function SectionLines({ lines }: { lines: GuideLine[] }) {
  const advice = lines.filter(({ group }) => group === 'do' || group === 'avoid');
  return (
    <div className="space-y-3 print:space-y-1">
      <LabelledLines group="call_911" lines={lines} />
      <LabelledLines group="call_clinic" lines={lines} />
      {advice.length > 0 && <DatedLineList lines={advice} />}
      <LabelledLines group="normal" lines={lines} />
    </div>
  );
}

function LabelledLines({ group, lines }: { group: LineGroup; lines: GuideLine[] }) {
  const { title, icon: Icon } = GROUPS[group];
  const labelled = linesInGroup(group, lines);
  if (labelled.length === 0) return null;
  return (
    <div>
      <h3 className="mb-1 flex items-center gap-2 font-semibold text-gray-900 print:mb-0">
        <Icon className="h-4 w-4 shrink-0" aria-hidden />
        {title}
      </h3>
      <DatedLineList lines={labelled} />
    </div>
  );
}
