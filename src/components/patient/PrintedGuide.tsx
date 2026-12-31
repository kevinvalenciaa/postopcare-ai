import Image from 'next/image';
import { startsInFirstWeek } from '@/lib/guideDays';
import { titleLead } from '@/lib/guideTitle';
import { howToOpen } from '@/lib/howToOpen';
import { GuideLine, LineGroup, OpenGuide } from '@/types/patientGuide';
import { DemoBanner } from './DemoBanner';
import { GoesOnBelowHeading } from './GoesOnBelowHeading';
import { LineList } from './LineList';
import { WhoMadeThis } from './WhoMadeThis';
import { ADVICE_GROUPS, GROUPS, linesInGroup } from './groups';

const QR_CODE_PX = 104;

interface PrintedGuideProps {
  guide: OpenGuide;
  headingsRepeat: boolean;
}

/**
 * The whole guide on paper, each line once, whatever is open on screen. It is a
 * table because most browsers repeat a table's header on every printed page, which
 * keeps the demo banner on each one however long the guide is.
 */
export function PrintedGuide({ guide, headingsRepeat }: PrintedGuideProps) {
  return (
    <table
      role="presentation"
      className="hidden w-full text-[12pt] leading-snug print:table"
      data-headings-repeat={headingsRepeat || undefined}
    >
      {guide.isDemo && (
        <thead>
          <tr>
            <td className="pb-3">
              <DemoBanner />
            </td>
          </tr>
        </thead>
      )}
      <tbody>
        <tr>
          <td className="space-y-3">
            <PrintedTitle guide={guide} />
            <PrintedHelp guide={guide} />
            <PrintedAdvice title="First week" lines={guide.lines.filter(startsInFirstWeek)} />
            <PrintedAdvice
              title="After the first week"
              lines={guide.lines.filter((line) => !startsInFirstWeek(line))}
            />
            <PrintedWhoMadeThis guide={guide} />
          </td>
        </tr>
      </tbody>
    </table>
  );
}

function PrintedTitle({ guide }: { guide: OpenGuide }) {
  return (
    <div>
      <p>{titleLead(guide)}</p>
      <h1 className="text-[18pt] leading-tight font-bold wrap-anywhere">{guide.operationName}</h1>
      <p className="mt-3 flex gap-8">
        <Blank label="Surgery date" />
        <Blank label="Next visit" />
      </p>
    </div>
  );
}

function Blank({ label }: { label: string }) {
  return (
    <span className="flex items-end gap-2">
      {label}
      <span className="w-36 border-b border-gray-500" />
    </span>
  );
}

function PrintedHelp({ guide }: { guide: OpenGuide }) {
  return (
    <div className="rounded-lg border-2 border-gray-900 px-4 py-3">
      <h2 className="text-[14pt] font-bold">Get help</h2>
      <PrintedGroup group="call_911" lines={guide.lines} />
      <PrintedGroup group="call_clinic" lines={guide.lines} />
      <p className="mt-2 flex break-inside-avoid flex-wrap gap-x-8 text-[13pt] font-bold">
        <span>Daytime: {guide.daytimePhone}</span>
        <span>After hours: {guide.afterHoursPhone}</span>
        <span>Emergency: 911</span>
      </p>
      <PrintedGroup group="normal" lines={guide.lines} />
    </div>
  );
}

/** Advice for one period. Get help already has the warnings and what is usually normal. */
function PrintedAdvice({ title, lines }: { title: string; lines: GuideLine[] }) {
  const hasAdvice = lines.some(({ group }) => ADVICE_GROUPS.includes(group));
  if (!hasAdvice) return null;
  return (
    <GoesOnBelowHeading heading={<h2 className="text-[14pt] font-bold">{title}</h2>}>
      {ADVICE_GROUPS.map((group) => (
        <PrintedGroup key={group} group={group} lines={lines} />
      ))}
    </GoesOnBelowHeading>
  );
}

function PrintedGroup({ group, lines }: { group: LineGroup; lines: GuideLine[] }) {
  const { title, icon: Icon } = GROUPS[group];
  const printedLines = linesInGroup(group, lines);
  if (printedLines.length === 0) return null;
  const heading = (
    <h3 className="flex items-center gap-1.5 pt-2 font-bold">
      <Icon className="h-4 w-4" aria-hidden />
      {title}
    </h3>
  );
  return (
    <GoesOnBelowHeading heading={heading}>
      <LineList lines={printedLines} />
    </GoesOnBelowHeading>
  );
}

function PrintedWhoMadeThis({ guide }: { guide: OpenGuide }) {
  return (
    <div className="break-inside-avoid border-t border-gray-400 pt-3">
      {/* Loaded with the page: a lazy image in a hidden layout would be missing on paper. */}
      <Image
        src={guide.qrCode}
        alt="QR code for this guide"
        width={QR_CODE_PX}
        height={QR_CODE_PX}
        loading="eager"
        className="float-right ml-4"
      />
      <h2 className="text-[14pt] font-bold">Who made this</h2>
      <WhoMadeThis guide={guide} />
      <p className="mt-2 wrap-anywhere">{howToOpen(guide.patientUrl)}</p>
    </div>
  );
}
