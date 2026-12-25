import type { Metadata } from 'next';
import { GuideNotLoaded } from '@/components/patient/GuideNotLoaded';
import { PatientGuideView } from '@/components/patient/PatientGuideView';
import { WithdrawnNotice } from '@/components/patient/WithdrawnNotice';
import { loadPatientGuide } from '@/lib/loadPatientGuide';

interface PatientPageProps {
  params: Promise<{ slug: string }>;
}

export async function generateMetadata({ params }: PatientPageProps): Promise<Metadata> {
  const { slug } = await params;
  const guide = await loadPatientGuide(slug);
  return {
    title: guide?.status === 'open' ? `After your surgery: ${guide.operationName}` : 'Recovery guide',
    description: 'What to do, what to avoid and when to get help.',
    robots: { index: false },
    // Phones turn numbers into links by themselves, and a demo must not dial.
    formatDetection: { telephone: false },
  };
}

export default async function PatientPage({ params }: PatientPageProps) {
  const { slug } = await params;
  const guide = await loadPatientGuide(slug);
  if (guide === null) return <GuideNotLoaded />;
  if (guide.status === 'withdrawn') return <WithdrawnNotice guide={guide} />;
  return <PatientGuideView slug={slug} guide={guide} />;
}
