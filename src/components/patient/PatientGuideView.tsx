import { OpenGuide } from '@/types/patientGuide';
import { DemoBanner } from './DemoBanner';
import { FullGuideScreen } from './FullGuideScreen';
import { GetHelpScreen } from './GetHelpScreen';
import { PrintedGuide } from './PrintedGuide';
import { TodayScreen } from './TodayScreen';
import './patient-guide.css';

export function PatientGuideView({ slug, guide }: { slug: string; guide: OpenGuide }) {
  return (
    <div className="min-h-screen bg-gray-50 print:bg-white">
      <main className="print:hidden">
        {guide.isDemo && <DemoBanner />}
        <div className="patient-screens mx-auto max-w-3xl px-4">
          <TodayScreen slug={slug} operationName={guide.operationName} lines={guide.lines} />
          <GetHelpScreen guide={guide} />
          <FullGuideScreen guide={guide} />
        </div>
      </main>
      <PrintedGuide guide={guide} />
    </div>
  );
}
