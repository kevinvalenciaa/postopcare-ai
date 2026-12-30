import type { Metadata } from 'next';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { HowWeTested } from '@/components/clinic/tested/HowWeTested';
import testResults from '@/data/testResults.json';

export const metadata: Metadata = { title: 'How we tested' };

export default function HowWeTestedPage() {
  return (
    <ClinicPage>
      <HowWeTested results={testResults} />
    </ClinicPage>
  );
}
