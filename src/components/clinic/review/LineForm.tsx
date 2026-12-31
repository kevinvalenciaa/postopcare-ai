'use client';

import { useId, useState } from 'react';
import { Button } from '@/components/ui/button';
import { addLine, changeLines, GuideChange } from '@/lib/guideChanges';
import { ActionLevel, Audience, Topic, WrittenLine } from '@/types/clinicGuide';
import { audienceLabel, AUDIENCES } from '../audiences';
import { primaryButtonClass } from '../buttonStyles';
import { hintClass, inputClass, labelClass } from '../fieldStyles';
import { ApprovalStopped } from './ApprovalStopped';
import { FocusAfter, useDraft } from './ReviewContext';
import { NumberedLine } from './anchors';
import { GROUP_LABELS, TOPIC_LABELS } from './labels';
import { LinePlace, stillChosen, useLineGroup } from './useLineGroup';
import { useSave } from './useSave';
import { TypedLine } from './useTypedText';

const MAX_LINE_LENGTH = 12_000; // MAX_TEXT_LENGTH in src/backend/api/typed_text.py

interface LineFormProps {
  form: TypedLine;
  label: string;
  saveLabel?: string;
  changeFor: (line: WrittenLine) => GuideChange;
  focusAfter: FocusAfter;
}

/** Writes or rewrites one line. */
function LineForm({ form, label, saveLabel = 'Save', changeFor, focusAfter }: LineFormProps) {
  const { review, typedText } = useDraft();
  const { text, topic, actionLevel, audience } = form.typed;
  const [refusedText, setRefusedText] = useState<string | null>(null);
  // As it is now: an undo or another tab can move the line to another group while it is edited.
  const line = review.lines.find(({ id }) => id === form.line?.id) ?? null;
  const lineGroup = useLineGroup(text, line, refusedText);
  const chosen = stillChosen(actionLevel, lineGroup);
  const { submit, isSaving, problem } = useSave({
    change: changeFor({ text, topic, actionLevel: chosen, audience }),
    focusAfter,
    onSaved: () => typedText.closeLine(form.id),
    onGroupMissing: () => setRefusedText(text),
  });
  const hintId = useId();

  function change(changes: Partial<WrittenLine>) {
    typedText.typeLine(form.id, changes);
  }

  return (
    <form
      aria-label={label}
      className="scroll-mt-4 w-full rounded-lg border border-gray-300 bg-white p-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <ApprovalStopped formId={form.id} />
      <label className={labelClass}>
        What patients will read
        <textarea
          id={form.id}
          required
          rows={3}
          maxLength={MAX_LINE_LENGTH}
          className={inputClass}
          value={text}
          aria-describedby={hintId}
          onChange={(event) => change({ text: event.target.value })}
        />
      </label>
      <p id={hintId} className={hintClass}>
        To show it on some days only, say so in the line, such as “for 2 weeks”.
      </p>
      <label className={`${labelClass} mt-4`}>
        Topic
        <select
          className={inputClass}
          value={topic}
          onChange={(event) => change({ topic: event.target.value as Topic })}
        >
          {Object.entries(TOPIC_LABELS).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <GroupField
        lineGroup={lineGroup}
        chosen={chosen}
        onChange={(level) => change({ actionLevel: level })}
      />
      <AudienceField
        value={audience ?? lineGroup.audience}
        onChange={(readers) => change({ audience: readers })}
      />
      {problem}
      <div className="mt-4 flex gap-3">
        <Button type="submit" className={`h-11 ${primaryButtonClass}`} disabled={isSaving}>
          {saveLabel}
        </Button>
        <Button
          type="button"
          variant="outline"
          className="h-11"
          onClick={() => typedText.closeLine(form.id)}
        >
          Cancel
        </Button>
      </div>
    </form>
  );
}

interface EditLineFormProps extends Pick<LineFormProps, 'form' | 'focusAfter'> {
  line: NumberedLine;
}

export function EditLineForm({ line, ...props }: EditLineFormProps) {
  return (
    <LineForm
      label={`Edit line ${line.number}`}
      changeFor={(written) => changeLines([{ id: line.id, ...written }])}
      {...props}
    />
  );
}

export function NewLineForm(props: Omit<LineFormProps, 'changeFor'>) {
  return <LineForm changeFor={addLine} {...props} />;
}

interface GroupFieldProps {
  lineGroup: LinePlace;
  /** Null while the clinician leaves it alone. */
  chosen: ActionLevel | null;
  onChange: (actionLevel: ActionLevel) => void;
}

export function GroupField({ lineGroup, chosen, onChange }: GroupFieldProps) {
  const name = useId();
  const { group, choices, mustChoose } = lineGroup;
  const value = chosen ?? (mustChoose ? null : group);
  return (
    <fieldset className="mt-4">
      <legend className={labelClass}>Group</legend>
      <div className="mt-1 grid gap-2 sm:grid-cols-2">
        {(Object.keys(GROUP_LABELS) as ActionLevel[]).map((actionLevel) => (
          <label
            key={actionLevel}
            className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 has-checked:border-blue-700 has-checked:bg-blue-50 has-disabled:bg-gray-100 has-disabled:text-gray-600"
          >
            <input
              type="radio"
              name={name}
              className="h-5 w-5 accent-blue-700"
              required={mustChoose}
              checked={value === actionLevel}
              disabled={!choices.includes(actionLevel)}
              onChange={() => onChange(actionLevel)}
            />
            {GROUP_LABELS[actionLevel]}
          </label>
        ))}
      </div>
      <p
        aria-live="polite"
        className={`empty:hidden ${mustChoose ? 'mt-2 font-medium text-amber-900' : hintClass}`}
      >
        {mustChoose ? whyChoose(lineGroup) : whyNotLower(choices)}
      </p>
    </fieldset>
  );
}

interface AudienceFieldProps {
  value: Audience;
  onChange: (audience: Audience) => void;
}

function AudienceField({ value, onChange }: AudienceFieldProps) {
  const hintId = useId();
  return (
    <>
      <label className={`${labelClass} mt-4`}>
        Who it is for
        <select
          className={inputClass}
          value={value}
          aria-describedby={hintId}
          onChange={(event) => onChange(event.target.value as Audience)}
        >
          {AUDIENCES.map((audience) => (
            <option key={audience} value={audience}>
              {audienceLabel(audience)}
            </option>
          ))}
        </select>
      </label>
      <p id={hintId} className={hintClass}>
        {value === 'everyone'
          ? 'Every copy of the guide has this line.'
          : 'When staff fit the guide to a patient, they can leave this line out.'}
      </p>
    </>
  );
}

function whyChoose({ group, isRead }: LinePlace): string {
  const reason = isRead
    ? 'We can’t tell from these words whether patients should get help.'
    : 'We couldn’t check which group these words fit.';
  return `${reason} The line was under “${GROUP_LABELS[group]}”. Choose where it goes now.`;
}

function whyNotLower(choices: ActionLevel[]): string | null {
  if (!choices.includes('call_clinic')) return 'These words send patients to 911.';
  if (!choices.includes('none')) return 'With these words, patients should call you.';
  return null;
}
