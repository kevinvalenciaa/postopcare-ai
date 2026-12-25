import { ClipboardList } from 'lucide-react';
import { OpenGuide } from '@/types/patientGuide';
import { GetHelpLink } from './GetHelpLink';
import { IconHeading } from './IconHeading';
import { PatientCard } from './PatientCard';
import { PrintButton } from './PrintButton';
import { Screen, ScreenTitle } from './Screen';
import { SectionLines } from './SectionLines';
import { WhoMadeThis } from './WhoMadeThis';
import { filledSections } from './sections';

export function FullGuideScreen({ guide }: { guide: OpenGuide }) {
  const sections = filledSections(guide.lines);
  return (
    <Screen id="guide">
      <ScreenTitle id="guide">Full guide</ScreenTitle>
      <GetHelpLink />
      <nav aria-label="Sections">
        <ul className="flex flex-wrap gap-2">
          {sections.map((section) => (
            <JumpLink key={section.id} to={section.id} title={section.title} />
          ))}
          <JumpLink to="who" title="Who made this" />
        </ul>
      </nav>
      {sections.map((section) => (
        <GuideCard key={section.id} id={section.id}>
          <IconHeading as="h2" icon={section.icon} iconClass={section.iconClass}>
            {section.title}
          </IconHeading>
          <SectionLines lines={section.lines} />
        </GuideCard>
      ))}
      <GuideCard id="who">
        <IconHeading as="h2" icon={ClipboardList} iconClass="bg-blue-50 text-blue-600">
          Who made this
        </IconHeading>
        <WhoMadeThis guide={guide} />
      </GuideCard>
      <div className="flex">
        <PrintButton />
      </div>
    </Screen>
  );
}

function JumpLink({ to, title }: { to: string; title: string }) {
  return (
    <li>
      <a
        href={`#guide-${to}`}
        className="flex min-h-11 items-center rounded-full border border-gray-300 bg-white px-4 text-gray-900 hover:bg-gray-100"
      >
        {title}
      </a>
    </li>
  );
}

function GuideCard({ id, children }: { id: string; children: React.ReactNode }) {
  return (
    // The margin keeps the heading clear of the Get help button, which stays at the top.
    <PatientCard id={`guide-${id}`} tabIndex={-1} className="scroll-mt-22 outline-none">
      {children}
    </PatientCard>
  );
}
