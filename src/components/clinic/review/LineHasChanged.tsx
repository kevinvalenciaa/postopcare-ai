'use client';

import { useId } from 'react';
import { Button } from '@/components/ui/button';
import { WrittenLine } from '@/types/clinicGuide';
import { Tag } from '../Tag';
import { audienceLabel } from '../audiences';
import { ApprovalStopped } from './ApprovalStopped';
import { LineText } from './LineText';
import { useDraft } from './ReviewContext';
import { lineAnchor, NumberedLine } from './anchors';
import { filedUnder, GROUP_LABELS, TOPIC_LABELS } from './labels';
import { carriedOver, changesIn, TypedLine } from './useTypedText';

interface LineHasChangedProps {
  form: TypedLine;
  /** What the guide has now under the id of the line that the form was opened for. */
  line: NumberedLine;
}

/** In the place of a form that would write over words that nobody saw while they typed. */
export function LineHasChanged({ form, line }: LineHasChangedProps) {
  const { typedText, moveFocus } = useDraft();
  const titleId = useId();

  function putInThisLine() {
    typedText.carryOver(form, line);
    moveFocus(form.id);
  }

  function putInNewLine() {
    moveFocus(typedText.moveToNewLine(form));
  }

  function drop() {
    typedText.closeLine(form.id);
    moveFocus(lineAnchor(line.id));
  }

  return (
    <section
      id={form.id}
      tabIndex={-1}
      aria-labelledby={titleId}
      className="@container w-full scroll-mt-4 rounded-lg border border-amber-400 bg-white p-4 focus:outline-2 focus:outline-blue-700"
    >
      <ApprovalStopped formId={form.id}>
        Choose below what should happen to what you typed.
      </ApprovalStopped>
      <p id={titleId} className="font-semibold">
        Line {line.number} isn’t what it was when you started
      </p>
      <p className="mt-1 text-sm text-gray-700">
        It was changed since, or a new line took its place. What you typed isn’t saved.
      </p>
      <div className="mt-3 grid gap-3 @md:grid-cols-2">
        <Version title="The line now" text={line.text}>
          {line.option && <Tag tone="blue">{audienceLabel(line.option)}</Tag>}
          {filedUnder(line)}
        </Version>
        <Version title="What you typed" text={carriedOver(form, line).typed.text}>
          {chosenPlace(changesIn(form))}
        </Version>
      </div>
      <p className="mt-4">
        What should happen to what you typed? You can still change it before you save it.
      </p>
      <div className="mt-3 flex flex-wrap gap-3">
        <Choice onClick={putInThisLine}>Use it for this line</Choice>
        <Choice onClick={putInNewLine}>Use it for a new line</Choice>
        <Choice onClick={drop}>Drop it and keep the line</Choice>
      </div>
    </section>
  );
}

interface VersionProps {
  title: string;
  text: string;
  /** Where it goes and whom it is for. */
  children: React.ReactNode;
}

function Version({ title, text, children }: VersionProps) {
  return (
    <div className="min-w-0 rounded-lg bg-gray-100 p-3">
      <p className="text-sm font-medium">{title}</p>
      <div className="mt-1 wrap-anywhere">
        <LineText text={text} />
      </div>
      <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-gray-700 empty:hidden">
        {children}
      </p>
    </div>
  );
}

function Choice(props: Pick<React.ComponentProps<typeof Button>, 'onClick' | 'children'>) {
  return (
    <Button
      type="button"
      variant="outline"
      className="h-auto min-h-11 whitespace-normal"
      {...props}
    />
  );
}

/** What the clinician chose beside the words. Empty if they left it all alone. */
function chosenPlace({ topic, actionLevel, audience }: Partial<WrittenLine>): string {
  const chosen = [
    topic && TOPIC_LABELS[topic],
    actionLevel && GROUP_LABELS[actionLevel],
    audience && audienceLabel(audience),
  ];
  return chosen.filter(Boolean).join(' · ');
}
