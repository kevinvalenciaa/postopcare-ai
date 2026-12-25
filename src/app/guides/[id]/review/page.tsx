import type { Metadata } from 'next';
import { ClinicMessage } from '@/components/clinic/ClinicMessage';
import { ClinicPage } from '@/components/clinic/ClinicPage';
import { GuideReviewView } from '@/components/clinic/review/GuideReviewView';
import { loadGuideReview } from '@/lib/loadGuideReview';

export const metadata: Metadata = {
  title: 'Check your sheet',
  robots: { index: false },
};

interface ReviewPageProps {
  params: Promise<{ id: string }>;
}

export default async function ReviewPage({ params }: ReviewPageProps) {
  const { id } = await params;
  const review = await loadGuideReview(id);
  if (review === null) {
    return (
      <ClinicMessage title="We can’t find this guide">
        Check the address, or start again with your sheet.
      </ClinicMessage>
    );
  }
  return (
    <ClinicPage>
      <GuideReviewView id={id} initial={review} />
    </ClinicPage>
  );
}
