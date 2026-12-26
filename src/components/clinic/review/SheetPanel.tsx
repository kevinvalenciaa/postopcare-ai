'use client';

import { Pencil, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { deleteLine } from '@/lib/guideChanges';
import { whenLabel } from '@/lib/guideDays';
import { cn } from '@/lib/utils';
import { Problem } from '@/types/clinicGuide';
import { Panel } from '../Panel';
import { ChangeButton } from './ChangeButton';
import { EditLineForm, NewLineForm } from './LineForm';
import { PhoneForm } from './PhoneForm';
import { useDraft } from './ReviewContext';
import {
  lastLineAnchor,
  lineAnchor,
  numbered,
  NumberedLine,
  PHONE_FORM,
  SHEET_HEADING,
} from './anchors';
import { filedUnder, OPTION_LABELS, PROBLEM_KINDS } from './labels';
import { asNewLine, editOf, isInSheet, newLine, TypedLine } from './useTypedText';

/** Every line of the guide. Each can be edited or deleted, with or without a problem. */
export function SheetPanel() {
  const { review, typedText, openProblem } = useDraft();
  const forms = typedText.lines.filter((form) => isInSheet(form, openProblem));

  return (
    <Panel aria-labelledby={SHEET_HEADING}>
      <h2 id={SHEET_HEADING} tabIndex={-1} className="text-lg font-semibold">
        Your sheet, line by line
      </h2>
      <PhoneNumbers />
      <ol className="mt-4 space-y-1">
        {numbered(review.lines).map((line) => (
          <SheetLineItem
            key={line.id}
            line={line}
            form={forms.find((form) => form.line?.id === line.id)}
            problems={review.problems.filter((problem) => problem.lineIds.includes(line.id))}
          />
        ))}
      </ol>
      <DeletedLines forms={forms} />
      <NewLines forms={forms} />
    </Panel>
  );
}

function PhoneNumbers() {
  const { review, typedText, openProblem, moveFocus } = useDraft();
  const { daytimePhone, afterHoursPhone } = review;
  const areAskedForInAProblem = openProblem?.missing === 'phone_numbers';

  if (typedText.phones && !areAskedForInAProblem) {
    return (
      <div className="mt-3">
        <PhoneForm focusAfter={() => SHEET_HEADING} onCancel={typedText.closePhones} />
      </div>
    );
  }
  return (
    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm text-gray-700">
      <dl>
        <Phone label="Daytime phone" number={daytimePhone} />
        <Phone label="After-hours phone" number={afterHoursPhone} />
      </dl>
      <Button
        type="button"
        variant="outline"
        className="h-11"
        onClick={() => {
          typedText.typePhones({ daytimePhone, afterHoursPhone }, {});
          moveFocus(PHONE_FORM);
        }}
      >
        Change the numbers
      </Button>
    </div>
  );
}

function Phone({ label, number }: { label: string; number: string }) {
  return (
    <div className="flex flex-wrap gap-x-1">
      <dt>{label}:</dt>
      <dd>{number || 'not given'}</dd>
    </div>
  );
}

interface SheetLineItemProps {
  line: NumberedLine;
  form: TypedLine | undefined;
  problems: Problem[];
}

function SheetLineItem({ line, form, problems }: SheetLineItemProps) {
  const { openLineForm } = useDraft();

  return (
    <li
      id={lineAnchor(line.id)}
      tabIndex={-1}
      className={cn(
        'scroll-mt-4 rounded-lg border border-transparent px-2 py-2 focus:border-blue-700',
        problems.length > 0 && 'border-amber-300 bg-amber-50'
      )}
    >
      {form ? (
        <EditLineForm form={form} line={line} focusAfter={() => lineAnchor(line.id)} />
      ) : (
        <LineToRead
          line={line}
          problems={problems}
          onEdit={() => openLineForm(editOf(line, null))}
        />
      )}
    </li>
  );
}

interface LineToReadProps {
  line: NumberedLine;
  problems: Problem[];
  onEdit: () => void;
}

function LineToRead({ line, problems, onEdit }: LineToReadProps) {
  const { chooseProblem } = useDraft();
  const details = [filedUnder(line), whenLabel(line), line.option && OPTION_LABELS[line.option]];

  return (
    <div className="flex flex-wrap gap-x-3">
      <span className="w-5 shrink-0 text-right text-gray-700" aria-hidden>
        {line.number}
      </span>
      <div className="min-w-0 flex-1">
        <p className="whitespace-pre-line wrap-anywhere">{line.text}</p>
        <p className="text-sm text-gray-700">{details.filter(Boolean).join(' · ')}</p>
        {problems.map((problem) => (
          <button
            key={problem.key}
            type="button"
            className="mr-4 min-h-8 text-left text-sm text-blue-800 underline"
            onClick={() => chooseProblem(problem.key)}
          >
            Problem: {PROBLEM_KINDS[problem.kind].label}
          </button>
        ))}
      </div>
      <div className="flex max-w-full flex-wrap self-start">
        <Button
          type="button"
          variant="ghost"
          size="icon-lg"
          aria-label={`Edit line ${line.number}`}
          onClick={onEdit}
        >
          <Pencil aria-hidden />
        </Button>
        <ChangeButton
          variant="ghost"
          size="icon-lg"
          className="min-h-10"
          aria-label={`Delete line ${line.number}`}
          change={deleteLine(line.id)}
          focusAfter={() => SHEET_HEADING}
        >
          <Trash2 aria-hidden />
        </ChangeButton>
      </div>
    </div>
  );
}

/** What was typed for a line that has been deleted since, such as in another tab. */
function DeletedLines({ forms }: { forms: TypedLine[] }) {
  const { lines } = useDraft().review;
  const lost = forms.filter(({ line }) => line && !lines.some(({ id }) => id === line.id));

  return lost.map((form) => (
    <div key={form.id} className="mt-4">
      <p className="mb-2">
        This line is no longer in the sheet. You can add what you typed as a new line.
      </p>
      <NewLineForm
        form={asNewLine(form)}
        label="Add what you typed"
        saveLabel="Add as a new line"
        focusAfter={lastLineAnchor}
      />
    </div>
  ));
}

function NewLines({ forms }: { forms: TypedLine[] }) {
  const { openLineForm } = useDraft();
  const newLines = forms.filter(({ line }) => line === null);

  return (
    <>
      {newLines.map((form) => (
        <div key={form.id} className="mt-4">
          <NewLineForm form={form} label="Add a line" focusAfter={lastLineAnchor} />
        </div>
      ))}
      <Button
        type="button"
        variant="outline"
        className="mt-4 h-11"
        onClick={() => openLineForm(newLine({ text: '', topic: 'other', actionLevel: null }, null))}
      >
        Add a line
      </Button>
    </>
  );
}
