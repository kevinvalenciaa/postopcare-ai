import Link from 'next/link';
import { OpenGuide } from '@/types/patientGuide';
import { GuidedBar } from '../clinic/guided/GuidedBar';
import { DemoBanner } from './DemoBanner';
import { FullGuideScreen } from './FullGuideScreen';
import { GetHelpScreen } from './GetHelpScreen';
import { PrintedGuide } from './PrintedGuide';
import { TodayScreen } from './TodayScreen';
import './patient-guide.css';

interface PatientGuideViewProps {
  slug: string;
  guide: OpenGuide;
  /** Whether this browser prints a heading again on each page that its list goes on on. */
  headingsRepeat: boolean;
}

export function PatientGuideView({ slug, guide, headingsRepeat }: PatientGuideViewProps) {
  return (
    <div className="min-h-screen bg-gray-50 print:bg-white">
      <GuidedBar place={{ patientPath: `/h/${slug}` }} step="read">
        <Link href="/" className="inline-flex min-h-11 items-center underline">
          Start page
        </Link>
      </GuidedBar>
      <main className="print:hidden">
        {guide.isDemo && <DemoBanner />}
        <div className="patient-screens mx-auto max-w-3xl px-4">
          <TodayScreen slug={slug} guide={guide} />
          <GetHelpScreen guide={guide} />
          <FullGuideScreen guide={guide} />
        </div>
      </main>
      <PrintedGuide guide={guide} headingsRepeat={headingsRepeat} />
    </div>
  );
}
