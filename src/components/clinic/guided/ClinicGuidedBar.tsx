'use client';

import { useEffect } from 'react';
import { leadToPatientPage } from '@/lib/guidedExample';
import { GuidedBar } from './GuidedBar';
import { StepName } from './steps';

interface ClinicGuidedBarProps {
  guideId: string;
  step: StepName;
  /** Once the guide has one. */
  patientPath?: string;
}

/** At the top of a clinician's screen. It scrolls with the page, so it never covers a line. */
export function ClinicGuidedBar({ guideId, step, patientPath }: ClinicGuidedBarProps) {
  useEffect(() => {
    if (patientPath) leadToPatientPage(guideId, patientPath);
  }, [guideId, patientPath]);

  return (
    <GuidedBar
      place={{ guideId }}
      step={step}
      className="-mx-4 -mt-8 mb-6 sm:rounded-b-lg"
    />
  );
}
