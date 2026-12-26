import { whenLabel } from '@/lib/guideDays';
import { GuideLine } from '@/types/patientGuide';

interface LineListProps {
  lines: GuideLine[];
  /** The days to show with a line, or null for none. */
  daysOf?: (line: GuideLine) => string | null;
}

/** Lines in the clinic's order. Neighbors with the same introduction share it. */
export function LineList({ lines, daysOf = whenLabel }: LineListProps) {
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-gray-900 marker:text-gray-400 print:space-y-0.5">
      {byIntroduction(lines).map((neighbors, index) => (
        <li key={index} className="break-inside-avoid">
          {neighbors.length > 1 ? (
            <IntroducedList lines={neighbors} daysOf={daysOf} />
          ) : (
            <WholeLine line={neighbors[0]} days={daysOf(neighbors[0])} />
          )}
        </li>
      ))}
    </ul>
  );
}

function byIntroduction(lines: GuideLine[]): GuideLine[][] {
  const lists: GuideLine[][] = [];
  for (const line of lines) {
    const current = lists.at(-1);
    if (current && haveSameIntroduction(current[0], line)) current.push(line);
    else lists.push([line]);
  }
  return lists;
}

function haveSameIntroduction(line: GuideLine, next: GuideLine): boolean {
  return (
    line.introduction !== null &&
    line.introduction === next.introduction &&
    line.condition === next.condition &&
    line.group === next.group
  );
}

function WholeLine({ line, days }: { line: GuideLine; days: string | null }) {
  return (
    <>
      <Condition of={line} />
      <span className="whitespace-pre-line wrap-anywhere">{line.text}</span> <Days>{days}</Days>
    </>
  );
}

/**
 * The introduction once, above its items. A screen reader can land on any item, so there each
 * one still starts with it. On paper it is a table header, which repeats if the list goes on
 * on the next page: "drive" must never stand there without its "Do not:".
 */
function IntroducedList({ lines, daysOf }: Required<LineListProps>) {
  return (
    <div className="print:table print:w-full">
      <div className="print:table-header-group print:break-inside-avoid">
        <Introduction of={lines[0]} />
      </div>
      <ul className="mt-1 list-[circle] space-y-1 pl-5 print:mt-0 print:space-y-0">
        {lines.map((line, index) => (
          <li key={index} className="break-inside-avoid">
            <span className="sr-only">
              <Introduction of={line} />
            </span>
            <span className="wrap-anywhere">{withoutIntroduction(line)}</span>{' '}
            <Days>{daysOf(line)}</Days>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Introduction({ of: line }: { of: GuideLine }) {
  return (
    <>
      <Condition of={line} />
      <span className="wrap-anywhere">{line.introduction}</span>{' '}
    </>
  );
}

function withoutIntroduction({ text, introduction }: GuideLine): string {
  return text.slice(introduction?.length).trimStart();
}

function Condition({ of: { condition } }: { of: GuideLine }) {
  return condition && <strong className="font-semibold">{condition} </strong>;
}

function Days({ children }: { children: string | null }) {
  return (
    children && (
      <span className="block text-sm text-gray-600 print:inline print:text-[1em] print:before:content-['('] print:after:content-[')']">
        {children}
      </span>
    )
  );
}
