import { GuideReview } from '@/types/clinicGuide';

/** Whether it ships with the app, so that whoever looks at it isn't its reviewer. */
export function isExample(review: GuideReview): boolean {
  return review.status === 'published' && review.isExample;
}
