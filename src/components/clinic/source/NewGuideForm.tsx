'use client';

import { useEffect, useRef, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { NoRecoverySheet } from '@/lib/clinicApi';
import { FailureNotice } from '../FailureNotice';
import { Panel } from '../Panel';
import { PatientDetailsWarning } from '../PatientDetailsWarning';
import { PhoneFields } from '../PhoneFields';
import { primaryButtonClass } from '../buttonStyles';
import { useOpenNewGuide } from '../start/useOpenNewGuide';
import { useConfirmedSend } from '../useConfirmedSend';
import { NoSheetWarning } from './NoSheetWarning';
import { PublishedPages } from './PublishedPages';
import { SheetField } from './SheetField';
import { SourceChoice } from './SourceChoice';
import {
  canBeDrafted,
  Order,
  sendOrder,
  SOURCE_TEXTS,
  SourceName,
  SurgeryForGuide,
  Typed,
} from './sources';

interface NewGuideFormProps {
  surgery: SurgeryForGuide;
  /** The clinic's own name for the surgery, if it typed another one than the list has. */
  ownName: string | null;
  maxSheetLength: number;
  typed: Typed;
  onChange: (changes: Partial<Typed>) => void;
  /** Told the source while a guide is made from it, and null otherwise. */
  onSending: (source: SourceName | null) => void;
}

export function NewGuideForm({
  surgery,
  ownName,
  maxSheetLength,
  typed,
  onChange,
  onSending,
}: NewGuideFormProps) {
  const openNewGuide = useOpenNewGuide();
  const { outcome, submit, confirm } = useConfirmedSend<Order>(async (order, confirmed) =>
    openNewGuide(await sendOrder(order, confirmed))
  );
  /** The text that someone said is a recovery sheet. Any other text is looked at again. */
  const [acceptedSheet, setAcceptedSheet] = useState<string | null>(null);
  const form = useRef<HTMLFormElement>(null);
  const isSending = outcome.status === 'sending' || outcome.status === 'sent';
  const order = orderOf(typed, surgery, ownName, acceptedSheet === typed.sheet);
  const texts = SOURCE_TEXTS[order.source];
  const sourceInUse = isSending ? order.source : null;

  useEffect(() => {
    onSending(sourceInUse);
    return () => onSending(null); // this form goes away if someone changes the surgery meanwhile
  }, [sourceInUse, onSending]);

  function useSheetAnyway() {
    setAcceptedSheet(typed.sheet);
    submit(orderOf(typed, surgery, ownName, true));
  }

  return (
    <form
      ref={form}
      className="mt-6"
      onSubmit={(event) => {
        event.preventDefault();
        submit(order);
      }}
    >
      <fieldset
        disabled={isSending}
        className="grid items-start gap-6 lg:grid-cols-[3fr_2fr] lg:grid-rows-[auto_1fr]"
      >
        <Panel aria-label="Source of the guide" className="space-y-6">
          {canBeDrafted(surgery) && (
            <SourceChoice chosen={order.source} onChoose={(source) => onChange({ source })} />
          )}
          {order.source === 'own-sheet' ? (
            <>
              {ownName && (
                <OwnNameOption
                  name={ownName}
                  isUsed={typed.usesOwnName}
                  onChange={(usesOwnName) => onChange({ usesOwnName })}
                />
              )}
              <SheetField
                sheet={typed.sheet}
                maxLength={maxSheetLength}
                onChange={(sheet) => onChange({ sheet })}
              />
            </>
          ) : (
            <AboutDrafts />
          )}
        </Panel>
        <Panel aria-label="Published pages" className="lg:col-start-2 lg:row-span-2 lg:row-start-1">
          <PublishedPages
            title={texts.pagesTitle}
            pages={
              order.source === 'own-sheet'
                ? surgery.pages
                : surgery.pages.filter((page) => page.isDraftedFrom)
            }
          />
        </Panel>
        <Panel aria-label="Phone numbers and start" className="space-y-6">
          <div>
            <h2 className="mb-2 text-lg font-semibold">Your phone numbers</h2>
            <PhoneFields
              daytimePhone={typed.daytimePhone}
              afterHoursPhone={typed.afterHoursPhone}
              hint="Your clinic’s numbers, for patients to call. You can leave them empty for now."
              onChange={onChange}
            />
          </div>
          {outcome.status === 'details-found' && (
            <PatientDetailsWarning
              details={outcome.details}
              onConfirm={() => confirm(order, outcome.details)}
            />
          )}
          {outcome.status === 'failed' &&
            (outcome.error instanceof NoRecoverySheet ? (
              <NoSheetWarning onUseAnyway={useSheetAnyway} />
            ) : (
              <FailureNotice
                title={texts.failureTitle}
                onRetry={() => form.current?.requestSubmit()}
              >
                {outcome.error.message} Nothing was saved. What you typed is still here.
              </FailureNotice>
            ))}
          <div>
            <Button
              type="submit"
              size="lg"
              className={`h-12 w-full text-base sm:w-auto ${primaryButtonClass}`}
              disabled={isSending}
            >
              {isSending && <Loader2 className="animate-spin" aria-hidden />}
              {texts.submitLabel}
            </Button>
            <p role="status" className="mt-3 text-sm text-gray-700 empty:hidden">
              {isSending && texts.progress}
            </p>
            <p className="mt-3 text-sm text-gray-700">
              The checks compare wording and numbers. They don’t judge medical advice.
            </p>
          </div>
        </Panel>
      </fieldset>
    </form>
  );
}

function orderOf(
  { source, sheet, daytimePhone, afterHoursPhone, usesOwnName }: Typed,
  surgery: SurgeryForGuide,
  ownName: string | null,
  isConfirmedSheet: boolean
): Order {
  const phones = { daytimePhone, afterHoursPhone };
  const { surgeryId, name } = surgery;
  if (source === 'published' && surgeryId !== null && canBeDrafted(surgery)) {
    return { source, draft: { surgeryId, ...phones } };
  }
  const guideName = (usesOwnName && ownName) || name;
  return {
    source: 'own-sheet',
    pasted: { surgery: guideName, sheet, isConfirmedSheet, ...phones },
  };
}

interface OwnNameOptionProps {
  name: string;
  isUsed: boolean;
  onChange: (isUsed: boolean) => void;
}

function OwnNameOption({ name, isUsed, onChange }: OwnNameOptionProps) {
  return (
    <label className="flex min-h-11 items-center gap-3">
      <input
        type="checkbox"
        className="h-5 w-5 shrink-0 accent-blue-700"
        checked={isUsed}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="wrap-anywhere">Call it “{name}” on the guide, as you typed it</span>
    </label>
  );
}

function AboutDrafts() {
  return (
    <div className="space-y-3 text-gray-700">
      <p>
        An AI model picks the advice from these pages and words it for US patients. Beside each line
        you’ll see the exact passage it stands on.
      </p>
      <p>
        <strong className="font-semibold">
          Limits such as lifting and driving stay blank for the surgeon.
        </strong>{' '}
        The pages often disagree on them, so nobody but you fills them in.
      </p>
      <p>Nothing is written until you click the button, and no patient sees a draft.</p>
    </div>
  );
}
