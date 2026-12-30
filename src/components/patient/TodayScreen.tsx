'use client';

import { useId } from 'react';
import { Clock, FileText, LucideIcon } from 'lucide-react';
import { appliesOn, daysLabel, startsAfter, whenLabel } from '@/lib/guideDays';
import { dateAfter, daysBetween, useSurgeryDate, useToday } from '@/lib/surgeryDate';
import { GuideLine } from '@/types/patientGuide';
import { FullGuideLink } from './FullGuideLink';
import { GetHelpLink } from './GetHelpLink';
import { IconHeading } from './IconHeading';
import { LineList } from './LineList';
import { PatientCard } from './PatientCard';
import { PrintButton } from './PrintButton';
import { Screen, screenTitleId } from './Screen';
import { ADVICE_GROUPS, GROUPS, linesInGroup } from './groups';

interface TodayScreenProps {
  slug: string;
  operationName: string;
  lines: GuideLine[];
}

export function TodayScreen({ slug, operationName, lines }: TodayScreenProps) {
  const [surgeryDate, setSurgeryDate] = useSurgeryDate(slug);
  const today = useToday();
  const daysSinceSurgery = surgeryDate ? daysBetween(surgeryDate, today) : null;
  const isBeforeSurgery = daysSinceSurgery !== null && daysSinceSurgery < 0;
  const knownDay = isBeforeSurgery ? null : daysSinceSurgery;

  return (
    <Screen id="today">
      <TodayHeader operationName={operationName} />
      <GetHelpLink />
      <SurgeryDateField
        value={surgeryDate}
        latest={today}
        isAfterToday={isBeforeSurgery}
        onChange={setSurgeryDate}
      />
      <DayAdvice
        title={knownDay === null ? 'First 24 hours' : daysLabel(knownDay)}
        groups={groupsOn(knownDay ?? 0, lines)}
        daysOf={(line) =>
          knownDay === null ? whenLabel(line) : datesAhead(line, knownDay, surgeryDate)
        }
      />
      <div className="flex gap-3">
        <FullGuideLink />
        <PrintButton />
      </div>
    </Screen>
  );
}

function TodayHeader({ operationName }: { operationName: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-blue-600 to-blue-700 p-4 text-white shadow-sm sm:p-6">
      <div className="rounded-lg bg-white/10 p-3">
        <FileText className="h-7 w-7" aria-hidden />
      </div>
      <h1 id={screenTitleId('today')} className="text-xl font-bold sm:text-2xl">
        <span className="block text-base font-medium">After your surgery</span>
        <span className="wrap-anywhere">{operationName}</span>
      </h1>
    </div>
  );
}

interface SurgeryDateFieldProps {
  value: string;
  latest: string;
  isAfterToday: boolean;
  onChange: (date: string) => void;
}

function SurgeryDateField({ value, latest, isAfterToday, onChange }: SurgeryDateFieldProps) {
  const id = useId();
  const noteId = `${id}-note`;
  return (
    <PatientCard>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <label htmlFor={id} className="font-semibold text-gray-900">
          When was your surgery?
        </label>
        <input
          id={id}
          type="date"
          value={value}
          max={latest}
          aria-describedby={noteId}
          aria-invalid={isAfterToday}
          onChange={(event) => onChange(event.target.value)}
          className="min-h-11 rounded-lg border border-gray-500 bg-white px-3 text-gray-900"
        />
      </div>
      <p id={noteId} role="status" className="mt-2 text-sm text-gray-600">
        {isAfterToday
          ? 'This date is after today, so you see the first 24 hours.'
          : 'The date stays on this device. Your clinic can’t see it.'}
      </p>
    </PatientCard>
  );
}

interface TodayGroup {
  title: string;
  icon: LucideIcon;
  iconClass: string;
  lines: GuideLine[];
}

/** The advice for a day, then what the patient still has to wait for. */
function groupsOn(day: number, lines: GuideLine[]): TodayGroup[] {
  const current = lines.filter((line) => appliesOn(day, line));
  const later = lines.filter(
    (line) => startsAfter(day, line) && ADVICE_GROUPS.includes(line.group)
  );
  const groups = [
    {
      ...GROUPS.do,
      iconClass: 'bg-green-50 text-green-600',
      lines: linesInGroup('do', current),
    },
    {
      ...GROUPS.avoid,
      iconClass: 'bg-orange-50 text-orange-600',
      lines: linesInGroup('avoid', current),
    },
    {
      ...GROUPS.medicines,
      iconClass: 'bg-purple-50 text-purple-600',
      lines: linesInGroup('medicines', current),
    },
    { title: 'Not yet', icon: Clock, iconClass: 'bg-gray-100 text-gray-700', lines: later },
    {
      ...GROUPS.normal,
      iconClass: 'bg-blue-50 text-blue-600',
      lines: linesInGroup('normal', current),
    },
  ];
  return groups.filter((group) => group.lines.length > 0);
}

/** The dates still ahead on a day: when a line starts, ends or both. Null if there are none. */
function datesAhead(
  { firstDay, lastDay, isTimedInHours }: GuideLine,
  day: number,
  surgeryDate: string
): string | null {
  if (isTimedInHours) return null;
  const start = firstDay !== null && firstDay > day ? dateAfter(surgeryDate, firstDay) : null;
  const end = lastDay === null ? null : dateAfter(surgeryDate, lastDay);
  if (start && end) return `${start} to ${end}`;
  if (start) return `From ${start}`;
  return end && `Until ${end}`;
}

interface DayAdviceProps {
  title: string;
  groups: TodayGroup[];
  daysOf: (line: GuideLine) => string | null;
}

function DayAdvice({ title, groups, daysOf }: DayAdviceProps) {
  return (
    <div className="space-y-3">
      <h2 className="text-lg font-bold text-gray-900">{title}</h2>
      {groups.length === 0 && (
        <p className="text-gray-700">
          Your guide has nothing for this day alone. Open the full guide to see everything.
        </p>
      )}
      <div className="grid items-start gap-3 sm:grid-cols-2">
        {groups.map((group) => (
          <PatientCard key={group.title} className="sm:last:odd:col-span-2">
            <IconHeading as="h3" icon={group.icon} iconClass={group.iconClass}>
              {group.title}
            </IconHeading>
            <LineList lines={group.lines} daysOf={daysOf} />
          </PatientCard>
        ))}
      </div>
    </div>
  );
}
