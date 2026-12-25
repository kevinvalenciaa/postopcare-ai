'use client';

import { useId, useState } from 'react';
import { Button } from '@/components/ui/button';
import { changeLines, GuideChange } from '@/lib/guideChanges';
import { ActionLevel, Topic, WrittenLine } from '@/types/clinicGuide';
import { primaryButtonClass } from '../buttonStyles';
import { hintClass, inputClass, labelClass } from '../fieldStyles';
import { FocusAfter } from './ReviewContext';
import { NumberedLine } from './anchors';
import { GROUP_LABELS, TOPIC_LABELS } from './labels';
import { useSave } from './useSave';

const MAX_LINE_LENGTH = 12_000; // MAX_TEXT_LENGTH in src/backend/api/typed_text.py

interface LineFormProps {
  label: string;
  initial: WrittenLine;
  changeFor: (line: WrittenLine) => GuideChange;
  focusAfter: FocusAfter;
  onClose: () => void;
}

/** Writes or rewrites one line. It takes the focus, since a button has just opened it. */
export function LineForm({ label, initial, changeFor, focusAfter, onClose }: LineFormProps) {
  const [line, setLine] = useState(initial);
  const { submit, isSaving, problem } = useSave({
    change: changeFor(line),
    focusAfter,
    onSaved: onClose,
  });
  const hintId = useId();

  function change(changes: Partial<WrittenLine>) {
    setLine((before) => ({ ...before, ...changes }));
  }

  return (
    <form
      aria-label={label}
      className="w-full rounded-lg border border-gray-300 bg-white p-4"
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <label className={labelClass}>
        What patients will read
        <textarea
          autoFocus
          required
          rows={3}
          maxLength={MAX_LINE_LENGTH}
          className={inputClass}
          value={line.text}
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
          value={line.topic}
          onChange={(event) => change({ topic: event.target.value as Topic })}
        >
          {Object.entries(TOPIC_LABELS).map(([topic, name]) => (
            <option key={topic} value={topic}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <GroupField
        value={line.actionLevel}
        onChange={(actionLevel) => change({ actionLevel })}
      />
      {problem}
      <div className="mt-4 flex gap-3">
        <Button type="submit" className={`h-11 ${primaryButtonClass}`} disabled={isSaving}>
          Save
        </Button>
        <Button type="button" variant="outline" className="h-11" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

interface EditLineFormProps extends Pick<LineFormProps, 'focusAfter' | 'onClose'> {
  line: NumberedLine;
}

export function EditLineForm({ line, ...props }: EditLineFormProps) {
  return (
    <LineForm
      label={`Edit line ${line.number}`}
      initial={{ text: line.text, topic: line.topic, actionLevel: line.actionLevel }}
      changeFor={(written) => changeLines([{ id: line.id, ...written }])}
      {...props}
    />
  );
}

interface GroupFieldProps {
  value: ActionLevel;
  onChange: (actionLevel: ActionLevel) => void;
}

function GroupField({ value, onChange }: GroupFieldProps) {
  const name = useId();
  return (
    <fieldset className="mt-4">
      <legend className={labelClass}>Group</legend>
      <div className="mt-1 grid gap-2 sm:grid-cols-2">
        {(Object.keys(GROUP_LABELS) as ActionLevel[]).map((actionLevel) => (
          <label
            key={actionLevel}
            className="flex min-h-11 items-center gap-3 rounded-lg border border-gray-300 px-3 has-checked:border-blue-700 has-checked:bg-blue-50"
          >
            <input
              type="radio"
              name={name}
              className="h-5 w-5 accent-blue-700"
              checked={value === actionLevel}
              onChange={() => onChange(actionLevel)}
            />
            {GROUP_LABELS[actionLevel]}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
