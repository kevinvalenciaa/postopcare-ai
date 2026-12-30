'use client';

import { Drafting } from '@/types/clinicGuide';
import { Panel } from '../../Panel';
import { AiCheckStatus } from '../AiCheckStatus';
import { ChangesPanel } from '../ChangesPanel';
import { NotesPanel } from '../NotesPanel';
import { PhoneNumbers } from '../PhoneNumbers';
import { ProblemItem } from '../ProblemList';
import { useDraft } from '../ReviewContext';
import { UnlistedForms } from '../UnlistedForms';
import { linesOn, numbered, SHEET_HEADING } from '../anchors';
import { TOPICS } from '../labels';
import { DraftedNotice } from './DraftedNotice';
import { TopicSection } from './TopicSection';
import { UnusedPanel } from './UnusedPanel';
import { topicOf } from './tasks';

/** A guide that was drafted from published pages. All that a topic needs is in one place. */
export function DraftedGuide({ drafting }: { drafting: Drafting }) {
  const { review } = useDraft();
  const lines = numbered(review);

  return (
    <>
      <DraftedNotice drafting={drafting} />
      <AiCheckStatus />
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="space-y-6">
          <PhonesSection />
          {TOPICS.map((topic) => (
            <TopicSection
              key={topic}
              topic={topic}
              lines={linesOn(topic, lines)}
              step={review.steps.find((step) => step.topic === topic)}
            />
          ))}
          <UnlistedForms />
        </div>
        <div className="space-y-6">
          <ChangesPanel />
          <UnusedPanel unused={drafting.unused} />
          <NotesPanel notes={review.notes} />
        </div>
      </div>
    </>
  );
}

function PhonesSection() {
  const { review, openProblem } = useDraft();
  const problems = review.problems.filter((problem) => topicOf(problem, review) === null);

  return (
    <Panel aria-labelledby={SHEET_HEADING}>
      <h2 id={SHEET_HEADING} tabIndex={-1} className="text-lg font-semibold">
        Phone numbers
      </h2>
      {problems.map((problem) => (
        <div key={problem.key} className="mt-3">
          <ProblemItem problem={problem} />
        </div>
      ))}
      {(!openProblem || !problems.includes(openProblem)) && <PhoneNumbers />}
    </Panel>
  );
}
