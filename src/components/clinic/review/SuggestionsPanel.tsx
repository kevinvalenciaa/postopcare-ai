'use client';

import { addSuggestion, skipSuggestion, takeOutSuggestion, undoDecision } from '@/lib/guideChanges';
import { Suggestion } from '@/types/clinicGuide';
import { ChangeButton } from './ChangeButton';
import { PassageCard } from './Passages';
import { useDraft } from './ReviewContext';
import { Tag } from '../Tag';
import { audienceLabel } from '../audiences';
import { suggestionAnchor } from './anchors';
import { filedUnder } from './labels';

/** Lines from published sources that the guide doesn't cover. Each needs its own yes. */
export function SuggestionsPanel() {
  const { suggestions, drafting } = useDraft().review;
  if (suggestions.length === 0) return null;
  const forEveryone = suggestions.filter((line) => line.option === null);
  const forSome = suggestions.filter((line) => line.option !== null);

  return (
    <section aria-labelledby="suggestions-heading" className="mt-8">
      <h2 id="suggestions-heading" className="text-lg font-semibold">
        Suggested lines {drafting ? 'the draft' : 'your sheet'} doesn’t have
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        Patients see a line only if you add it. You can approve the guide without answering these.
      </p>
      <SuggestionList lines={forEveryone} />
      {forSome.length > 0 && (
        <>
          <h3 className="mt-6 font-semibold">For some patients only</h3>
          <p className="mt-1 text-sm text-gray-700">
            The patient page says whom each of these is for. After approval, you can fit the guide to
            one patient.
          </p>
          <SuggestionList lines={forSome} />
        </>
      )}
    </section>
  );
}

function SuggestionList({ lines }: { lines: Suggestion[] }) {
  return (
    <ul className="mt-3 grid items-start gap-3 lg:grid-cols-2">
      {lines.map((line) => (
        <SuggestionItem key={line.key} line={line} />
      ))}
    </ul>
  );
}

function SuggestionItem({ line }: { line: Suggestion }) {
  const textId = `${suggestionAnchor(line.key)}-text`;
  return (
    <li
      id={suggestionAnchor(line.key)}
      tabIndex={-1}
      aria-labelledby={textId}
      className="scroll-mt-4 rounded-xl border bg-white p-4 shadow-sm focus:outline-2 focus:outline-blue-700"
    >
      <p className="flex flex-wrap items-center gap-2 text-sm text-gray-700">
        {line.option && <Tag tone="blue">{audienceLabel(line.option)}</Tag>}
        {filedUnder(line)}
        {line.answer === 'added' && <Tag tone="green">Added</Tag>}
        {line.answer === 'skipped' && <Tag tone="gray">Skipped</Tag>}
      </p>
      <p id={textId} className="mt-2 font-medium whitespace-pre-line wrap-anywhere">
        {line.text}
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <AnswerButtons line={line} />
      </div>
      <p className="mt-3 text-sm font-medium">From a published source:</p>
      <div className="mt-1">
        <PassageCard passage={line.passage} />
      </div>
    </li>
  );
}

function AnswerButtons({ line: { key, lineId, decisionId } }: { line: Suggestion }) {
  const added = useDraft().review.lines.find(({ id }) => id === lineId);
  const focusAfter = () => suggestionAnchor(key);
  const describedBy = `${suggestionAnchor(key)}-text`;
  const shared = { focusAfter, 'aria-describedby': describedBy };

  if (added) {
    return (
      <ChangeButton {...shared} change={takeOutSuggestion(added)}>
        Take it out
      </ChangeButton>
    );
  }
  return (
    <>
      <ChangeButton {...shared} change={addSuggestion(key)}>
        Add
      </ChangeButton>
      {decisionId === null ? (
        <ChangeButton {...shared} change={skipSuggestion(key)}>
          Skip
        </ChangeButton>
      ) : (
        <ChangeButton {...shared} change={undoDecision(decisionId)}>
          Undo skip
        </ChangeButton>
      )}
    </>
  );
}
