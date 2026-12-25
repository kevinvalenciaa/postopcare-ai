import Image from 'next/image';
import { appliesInFirstWeek } from '@/lib/guideDays';
import { GuideLine, LineGroup, OpenGuide } from '@/types/patientGuide';
import { DemoBanner } from './DemoBanner';
import { LineList } from './LineList';
import { SectionLines } from './SectionLines';
import { WhoMadeThis } from './WhoMadeThis';
import { GROUPS, linesInGroup } from './groups';
import { filledSections } from './sections';

const QR_CODE_PX = 104;

/**
 * The whole guide on paper, whatever is open on screen. It is a table because
 * browsers repeat a table's header on every printed page, which keeps the demo
 * banner on each one however long the guide is.
 */
export function PrintedGuide({ guide }: { guide: OpenGuide }) {
  return (
    <table role="presentation" className="hidden w-full text-[10.5pt] leading-[1.3] print:table">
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
          <td>
            <FirstPage guide={guide} />
          </td>
        </tr>
      </tbody>
      <tbody className="break-before-page">
        <tr>
          <td>
            <SecondPage guide={guide} />
          </td>
        </tr>
      </tbody>
    </table>
  );
}

function FirstPage({ guide }: { guide: OpenGuide }) {
  const linesThisWeek = guide.lines.filter(appliesInFirstWeek);
  return (
    <div className="space-y-3">
      <div>
        <p>After your surgery</p>
        <h1 className="text-[18pt] leading-tight font-bold wrap-anywhere">{guide.operationName}</h1>
        <p className="mt-3 flex gap-8">
          <Blank label="Surgery date" />
          <Blank label="Next visit" />
        </p>
      </div>
      <PrintedHelp guide={guide} />
      <div className="space-y-2">
        <h2 className="text-[14pt] font-bold">First week</h2>
        <PrintedGroup group="do" lines={linesThisWeek} />
        <PrintedGroup group="avoid" lines={linesThisWeek} />
        <PrintedGroup group="medicines" lines={linesThisWeek} />
      </div>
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
    <div className="space-y-2 rounded-lg border-2 border-gray-900 px-4 py-3">
      <h2 className="text-[14pt] font-bold">Get help</h2>
      <PrintedGroup group="call_911" lines={guide.lines} />
      <PrintedGroup group="call_clinic" lines={guide.lines} />
      <p className="flex flex-wrap gap-x-8 text-[13pt] font-bold">
        <span>Daytime: {guide.daytimePhone}</span>
        <span>After hours: {guide.afterHoursPhone}</span>
        <span>Emergency: 911</span>
      </p>
      <PrintedGroup group="normal" lines={guide.lines} />
    </div>
  );
}

function PrintedGroup({ group, lines }: { group: LineGroup; lines: GuideLine[] }) {
  const { title, icon: Icon } = GROUPS[group];
  const printedLines = linesInGroup(group, lines);
  if (printedLines.length === 0) return null;
  return (
    <div>
      <h3 className="flex items-center gap-1.5 font-bold">
        <Icon className="h-4 w-4" aria-hidden />
        {title}
      </h3>
      <LineList lines={printedLines} />
    </div>
  );
}

function SecondPage({ guide }: { guide: OpenGuide }) {
  // Page 1 already has the warning signs in full, under Get help.
  const sections = filledSections(guide.lines).filter(({ id }) => id !== 'warning_signs');
  return (
    <div className="space-y-1.5">
      <h2 className="text-[14pt] font-bold">Full guide</h2>
      {sections.map((section) => (
        <div key={section.id}>
          <h3 className="border-b border-gray-400 text-[12pt] font-bold">{section.title}</h3>
          <SectionLines lines={section.lines} />
        </div>
      ))}
      <div className="break-inside-avoid border-t border-gray-400 pt-2">
        {/* Loaded with the page: a lazy image in a hidden layout would be missing on paper. */}
        <Image
          src={guide.qrCode}
          alt="QR code for this guide"
          width={QR_CODE_PX}
          height={QR_CODE_PX}
          loading="eager"
          className="float-right ml-4"
        />
        <h3 className="text-[12pt] font-bold">Who made this</h3>
        <WhoMadeThis guide={guide} />
        <p className="mt-2 text-sm wrap-anywhere">
          Scan the code to open this guide on your phone, or go to {guide.patientUrl}
        </p>
      </div>
    </div>
  );
}
