import { GuideLine } from '@/types/patientGuide';
import { TeachBack } from '@/types/guideCopy';
import { LineList } from '../../patient/LineList';

const QUESTIONS: Record<keyof TeachBack, string> = {
  callUs: 'What would make you call us?',
  call911: 'What would make you call 911?',
  notThisWeek: 'What can’t you do this week?',
};

export function ThreeQuestions({ teachBack }: { teachBack: TeachBack }) {
  return (
    <>
      <h2 id="questions-heading" className="text-lg font-semibold">
        Ask the patient to tell you
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        In their own words. It shows whether the guide was understood.
      </p>
      <ol className="mt-3 list-decimal space-y-4 pl-6 marker:font-semibold">
        {(Object.keys(QUESTIONS) as (keyof TeachBack)[]).map((question) => (
          <li key={question}>
            <p className="font-semibold">“{QUESTIONS[question]}”</p>
            <WhatTheGuideSays about={QUESTIONS[question]} lines={teachBack[question]} />
          </li>
        ))}
      </ol>
      <p className="mt-5 border-t pt-4 text-gray-700">
        The app never sends anything to a patient, so it never needs a phone number or an email.
      </p>
    </>
  );
}

function WhatTheGuideSays({ about, lines }: { about: string; lines: GuideLine[] }) {
  return (
    <details className="mt-1">
      <summary className="min-h-11 cursor-pointer content-center text-blue-800 underline">
        What this guide says
        <span className="sr-only"> about “{about}”</span>
      </summary>
      {lines.length > 0 ? (
        <LineList lines={lines} />
      ) : (
        <p className="text-gray-700">This guide has no line about it.</p>
      )}
    </details>
  );
}
