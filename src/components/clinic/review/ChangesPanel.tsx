import { undoDecision, undoEdit } from '@/lib/guideChanges';
import { Decision, Edit } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { audienceOf, forWhom } from '../audiences';
import { ChangeButton } from './ChangeButton';
import { LineText } from './LineText';
import { useReview } from './ReviewContext';
import { Tag } from '../Tag';
import { CHANGES_HEADING } from './anchors';
import { isExample } from './isExample';
import { DECISION_LABELS, filedUnder } from './labels';

const BY_YOU = { title: 'Your changes', who: 'You' };
const BY_THE_DEMO_REVIEWER = { title: 'What the reviewer changed', who: 'The demo reviewer' };

/** What the clinician did, with the old wording. Each can be undone until the guide is approved. */
export function ChangesPanel() {
  const { review } = useReview();
  const { status, edits } = review;
  const { title, who } = isExample(review) ? BY_THE_DEMO_REVIEWER : BY_YOU;
  const canUndo = status === 'draft';
  const decisions = review.decisions.filter(({ choice }) => choice !== 'confirmed');
  const confirmedCount = review.decisions.length - decisions.length;

  return (
    <Panel aria-labelledby={CHANGES_HEADING}>
      <h2 id={CHANGES_HEADING} tabIndex={-1} className="text-lg font-semibold">
        {title}
      </h2>
      {edits.length + decisions.length === 0 && (
        <p className="mt-1 text-sm text-gray-700">You haven’t changed anything.</p>
      )}
      {confirmedCount > 0 && (
        <p className="mt-1 text-sm text-gray-700">
          {who} confirmed the drafted lines on{' '}
          {confirmedCount === 1 ? '1 topic' : `${confirmedCount} topics`}.
        </p>
      )}
      <ul className="divide-y">
        {edits.map((edit) => (
          <ChangeItem key={`edit-${edit.id}`} undo={canUndo && undoEdit(edit.id)}>
            <EditDetails edit={edit} />
          </ChangeItem>
        ))}
        {decisions.map((decision) => (
          <ChangeItem key={`decision-${decision.id}`} undo={canUndo && undoDecision(decision.id)}>
            <DecisionDetails decision={decision} />
          </ChangeItem>
        ))}
      </ul>
    </Panel>
  );
}

interface ChangeItemProps {
  undo: ReturnType<typeof undoEdit> | false;
  children: React.ReactNode;
}

function ChangeItem({ undo, children }: ChangeItemProps) {
  return (
    <li className="flex flex-wrap items-start justify-between gap-3 py-3">
      <div className="min-w-48 flex-1 space-y-1">{children}</div>
      {undo && (
        <ChangeButton change={undo} focusAfter={() => CHANGES_HEADING}>
          Undo
        </ChangeButton>
      )}
    </li>
  );
}

function EditDetails({ edit: { before, after } }: { edit: Edit }) {
  if (!before) return <Described tag="Added" text={after!.text} />;
  if (!after) return <Described tag="Deleted" text={before.text} />;
  const isReworded = before.text !== after.text;
  const isMoved = filedUnder(before) !== filedUnder(after);
  const isMarked = before.option !== after.option;
  return (
    <>
      <Described tag={isReworded ? 'Changed' : isMoved ? 'Moved' : 'Marked'} text={after.text} />
      {isReworded && (
        <div className="text-sm text-gray-700 wrap-anywhere">
          It said: <LineText text={before.text} />
        </div>
      )}
      {isMoved && !isReworded && (
        <p className="text-sm text-gray-700">
          From {filedUnder(before)} to {filedUnder(after)}
        </p>
      )}
      {isMarked && (
        <p className="text-sm text-gray-700">
          Now {forWhom(audienceOf(after.option))}. It was {forWhom(audienceOf(before.option))}.
        </p>
      )}
    </>
  );
}

function DecisionDetails({ decision: { choice, about } }: { decision: Decision }) {
  return <Described tag={DECISION_LABELS[choice]} text={about} />;
}

function Described({ tag, text }: { tag: string; text: string }) {
  return (
    <>
      <Tag tone="gray">{tag}</Tag>
      <div className="wrap-anywhere">
        <LineText text={text} />
      </div>
    </>
  );
}
