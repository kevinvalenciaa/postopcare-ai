'use client';

import { GuideNotLoaded } from '@/components/patient/GuideNotLoaded';

/** Whatever breaks, a patient sees whom to call. */
export default function PatientPageError() {
  return <GuideNotLoaded />;
}
