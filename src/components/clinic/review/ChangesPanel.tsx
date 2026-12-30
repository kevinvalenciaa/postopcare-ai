import { undoDecision, undoEdit } from '@/lib/guideChanges';
import { Decision, Edit } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { ChangeButton } from './ChangeButton';
import { LineText } from './LineText';
import { useReview } from './ReviewContext';
import { Tag } from '../Tag';
import { CHANGES_HEADING } from './anchors';
import { DECISION_LABELS, filedUnder } from './labels';

/** What the clinician did, with the old wording. Each can be undone until the guide is approved. */
export function ChangesPanel() {
  const { status, edits, ...review } = useReview().review;
  const canUndo = status === 'draft';
  const decisions = review.decisions.filter(({ choice }) => choice !== 'confirmed');
  const confirmedCount = review.decisions.length - decisions.length;

  return (
    <Panel aria-labelledby={CHANGES_HEADING}>
      <h2 id={CHANGES_HEADING} tabIndex={-1} className="text-lg font-semibold">
        Your changes
      </h2>
      {edits.length + decisions.length === 0 && (
        <p className="mt-1 text-sm text-gray-700">You haven’t changed anything.</p>
      )}
      {confirmedCount > 0 && (
        <p className="mt-1 text-sm text-gray-700">
          You confirmed the drafted lines on{' '}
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
  if (before.text === after.text) {
    return (
      <>
        <Described tag="Moved" text={after.text} />
        <p className="text-sm text-gray-700">
          From {filedUnder(before)} to {filedUnder(after)}
        </p>
      </>
    );
  }
  return (
    <>
      <Described tag="Changed" text={after.text} />
      <div className="text-sm text-gray-700 wrap-anywhere">
        It said: <LineText text={before.text} />
      </div>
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
