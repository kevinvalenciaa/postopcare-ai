'use client';

import { confirmTopic, undoDecision } from '@/lib/guideChanges';
import { GuideReview, Topic, TopicStep } from '@/types/clinicGuide';
import { Panel } from '../../Panel';
import { primaryButtonClass } from '../../buttonStyles';
import { ChangeButton } from '../ChangeButton';
import { LineItem } from '../LineItem';
import { ProblemCard } from '../ProblemCard';
import { ProblemItem } from '../ProblemList';
import { useDraft } from '../ReviewContext';
import { Tag } from '../../Tag';
import { NumberedLine, topicAnchor } from '../anchors';
import { TOPIC_LABELS } from '../labels';
import { LineSource } from './LineSource';
import { isFinished } from './tasks';

interface TopicSectionProps {
  topic: Topic;
  lines: NumberedLine[];
  /** Undefined when nothing on the topic was left to settle or confirm. */
  step: TopicStep | undefined;
}

/** One topic: what is open, every line with its passage below it, and one confirmation. */
export function TopicSection({ topic, lines, step }: TopicSectionProps) {
  const { review, openProblem, focusOnNextTask } = useDraft();
  if (!step && lines.length === 0) return null;
  const headingId = `${topicAnchor(topic)}-heading`;
  const problemsWithoutLine = review.problems.filter(
    ({ key, lineIds }) => step?.problemKeys.includes(key) && lineIds.length === 0
  );

  function focusAfterDelete(after: GuideReview): string {
    return isListed(topic, after) ? topicAnchor(topic) : focusOnNextTask(after, topic);
  }

  return (
    <Panel
      id={topicAnchor(topic)}
      tabIndex={-1}
      aria-labelledby={headingId}
      className="scroll-mt-4 focus:outline-2 focus:outline-blue-700"
    >
      <h2 id={headingId} className="flex flex-wrap items-center gap-2 text-lg font-semibold">
        {TOPIC_LABELS[topic]}
        {(!step || isFinished(step)) && <Tag tone="green">Done</Tag>}
      </h2>
      {problemsWithoutLine.length > 0 && (
        <ul className="mt-3 space-y-3">
          {problemsWithoutLine.map((problem) => (
            <li key={problem.key}>
              <ProblemItem problem={problem} />
            </li>
          ))}
        </ul>
      )}
      <ol className="mt-3 space-y-2">
        {lines.map((line) => (
          <LineItem key={line.id} line={line} focusAfterDelete={focusAfterDelete}>
            <LineSource line={line} isDrafted={step?.lineIds.includes(line.id) ?? false} />
            {openProblem?.lineIds[0] === line.id && (
              <div className="mt-3">
                <ProblemCard problem={openProblem} />
              </div>
            )}
          </LineItem>
        ))}
      </ol>
      {step && step.lineIds.length > 0 && <Confirmation step={step} />}
    </Panel>
  );
}

function isListed(topic: Topic, review: GuideReview): boolean {
  if (review.status !== 'draft') return false;
  return [...review.lines, ...review.steps].some((item) => item.topic === topic);
}

function Confirmation({ step }: { step: TopicStep }) {
  const { topic, problemKeys, statement, decisionId } = step;
  const statementId = `${topicAnchor(topic)}-statement`;

  return (
    <div className="mt-4 border-t pt-4">
      <p id={statementId} className="font-medium">
        {statement}.
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        {decisionId !== null && <UndoButton topic={topic} decisionId={decisionId} />}
        {decisionId === null && problemKeys.length > 0 && (
          <p className="text-sm text-gray-700">You can confirm this once nothing above is open.</p>
        )}
        {decisionId === null && problemKeys.length === 0 && (
          <ConfirmButton topic={topic} statementId={statementId} />
        )}
      </div>
    </div>
  );
}

function ConfirmButton({ topic, statementId }: { topic: Topic; statementId: string }) {
  const { focusOnNextTask } = useDraft();
  return (
    <ChangeButton
      variant="default"
      className={primaryButtonClass}
      aria-describedby={statementId}
      change={confirmTopic(topic)}
      focusAfter={(review) => focusOnNextTask(review, topic)}
    >
      Confirm
    </ChangeButton>
  );
}

function UndoButton({ topic, decisionId }: { topic: Topic; decisionId: number }) {
  return (
    <>
      <Tag tone="green">Confirmed</Tag>
      <ChangeButton change={undoDecision(decisionId)} focusAfter={() => topicAnchor(topic)}>
        Undo
      </ChangeButton>
    </>
  );
}
