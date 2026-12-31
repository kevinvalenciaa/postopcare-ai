import { whenLabel } from '@/lib/guideDays';
import { GuideLine } from '@/types/patientGuide';
import { GoesOnBelowHeading } from './GoesOnBelowHeading';

interface LineListProps {
  lines: GuideLine[];
  /** The days to show with a line, or null for none. */
  daysOf?: (line: GuideLine) => string | null;
}

/**
 * Lines in the clinic's order. Neighbors with the same introduction share it. On paper each list
 * stays whole if it fits on a page, unless its heading would be above the rest of it again.
 */
export function LineList({ lines, daysOf = whenLabel }: LineListProps) {
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-gray-900 marker:text-gray-400 print:space-y-0.5">
      {byIntroduction(lines).map((neighbors, index) => (
        <li key={index} className="break-inside-avoid headings-repeat:break-inside-auto">
          {neighbors.length > 1 ? (
            <IntroducedList lines={neighbors} daysOf={daysOf} />
          ) : (
            <SingleLine line={neighbors[0]} days={daysOf(neighbors[0])} />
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

interface SingleLineProps {
  line: GuideLine;
  days: string | null;
}

function SingleLine({ line, days }: SingleLineProps) {
  return line.opening ? (
    <LineWithList line={line} opening={line.opening} days={days} />
  ) : (
    <WholeLine line={line} days={days} />
  );
}

function WholeLine({ line, days }: SingleLineProps) {
  return (
    <div className="break-inside-avoid">
      <Condition of={line} />
      <span className="whitespace-pre-line wrap-anywhere">{line.text}</span> <Days>{days}</Days>
    </div>
  );
}

/**
 * One line that is a list, such as "Avoid these:" with a row for each item. Its days stand beside
 * the heading, because they hold for every row, also on the next page. The line breaks stay in the
 * text, so that it is the approved wording for whatever reads or copies it.
 */
function LineWithList({ line, opening, days }: SingleLineProps & { opening: string }) {
  const [, ...rows] = line.text.split('\n');
  const heading = (
    <>
      <Condition of={line} />
      <span className="wrap-anywhere">{opening}</span>
      {days && ' '}
      <Days>{days}</Days>
      {'\n'}
    </>
  );
  return (
    <GoesOnBelowHeading heading={heading}>
      {rows.map((row, index) => (
        <div key={index} className="break-inside-avoid wrap-anywhere">
          {`${row}\n`}
        </div>
      ))}
    </GoesOnBelowHeading>
  );
}

/**
 * The introduction once, above its items. A screen reader can land on any item, so there each
 * one still starts with it.
 */
function IntroducedList({ lines, daysOf }: Required<LineListProps>) {
  return (
    <GoesOnBelowHeading heading={<Introduction of={lines[0]} />}>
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
    </GoesOnBelowHeading>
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
