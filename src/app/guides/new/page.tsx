import type { Metadata } from 'next';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { NewGuideScreen } from '@/components/clinic/source/NewGuideScreen';

export const metadata: Metadata = { title: 'New guide' };

interface NewGuidePageProps {
  searchParams: Promise<{ surgery?: string | string[] }>;
}

export default async function NewGuidePage({ searchParams }: NewGuidePageProps) {
  const { surgery } = await searchParams;
  return (
    <ClinicPage>
      <NewGuideScreen surgeryId={typeof surgery === 'string' && surgery ? surgery : null} />
    </ClinicPage>
  );
}
