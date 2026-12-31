'use client';

import { useState } from 'react';
import { ArrowRight, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { loadCopyCode } from '@/lib/clinicApi';
import { fitPath, handOverPath } from '@/lib/copyAddress';
import { GuideCopy } from '@/types/guideCopy';
import { LineList } from '../../patient/LineList';
import { Panel } from '../Panel';
import { primaryButtonClass } from '../buttonStyles';
import { ClinicGuidedBar } from '../guided/ClinicGuidedBar';
import { CopyFailure } from './CopyFailure';
import { CopyHeading } from './CopyHeading';
import { OptionQuestion } from './OptionQuestion';
import { ReaderQuestion } from './ReaderQuestion';
import { UnknownCodeNotice } from './UnknownCodeNotice';
import { WhatChanges } from './WhatChanges';
import { answerTo, QUESTIONS, withAnswer } from './questions';

/** Every choice switches approved lines on or off. No AI model is asked, and nothing is saved. */
export function FitScreen({ id, copy }: { id: string; copy: GuideCopy }) {
  const [choices, setChoices] = useState(copy.choices);
  const [isOpening, setIsOpening] = useState(false);
  const [failure, setFailure] = useState<Error | null>(null);

  async function handOver() {
    setIsOpening(true);
    setFailure(null);
    try {
      const code = await loadCopyCode(id, copy.guide.versionNumber, choices);
      // The Back button then returns to these choices, and only a new address starts afresh.
      window.history.replaceState(null, '', fitPath(id, code));
      // It can also show this page as it was left, so the choices must not stay locked.
      window.addEventListener('pagehide', () => setIsOpening(false), { once: true });
      window.location.assign(handOverPath(id, code));
    } catch (error) {
      setFailure(error as Error);
      setIsOpening(false);
    }
  }

  return (
    <>
      <ClinicGuidedBar guideId={id} step="fit" patientPath={copy.patientPath} />
      <CopyHeading id={id} title="Fit to the patient" guide={copy.guide} />
      {copy.isCodeUnknown && <UnknownCodeNotice versionNumber={copy.guide.versionNumber} />}
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[3fr_2fr]">
        {/* Locked while a copy opens: a choice made now would not be in it. */}
        <Panel aria-label="About the patient" className="space-y-7" inert={isOpening}>
          {QUESTIONS.map((question) => (
            <OptionQuestion
              key={question.title}
              question={question}
              answer={answerTo(question, choices)}
              linesForSome={copy.linesForSome}
              onAnswer={(answer) =>
                setChoices(withAnswer(choices, question, answer, copy.linesForSome))
              }
            />
          ))}
          <ReaderQuestion
            reader={choices.reader}
            onChoose={(reader) => setChoices({ ...choices, reader })}
          />
          <FollowUpVisit copy={copy} />
          <p className="text-sm text-gray-700">
            There is nowhere to type a name, a date or a note, and nothing here is saved.
          </p>
        </Panel>
        <Panel aria-labelledby="changes-heading">
          <h2 id="changes-heading" className="text-lg font-semibold">
            What changes in this copy
          </h2>
          <WhatChanges choices={choices} copy={copy} />
          <Button
            type="button"
            size="lg"
            className={`mt-6 h-12 w-full text-base ${primaryButtonClass}`}
            disabled={isOpening}
            onClick={handOver}
          >
            {isOpening && <Loader2 className="animate-spin" aria-hidden />}
            Hand over this copy
            <ArrowRight aria-hidden />
          </Button>
          {failure && <CopyFailure id={id} failure={failure} onRetry={handOver} />}
        </Panel>
      </div>
    </>
  );
}

/** Only shown: another time here would be a text that nobody approved. */
function FollowUpVisit({ copy: { guide } }: { copy: GuideCopy }) {
  const lines = guide.lines.filter(({ section }) => section === 'follow_up');
  return (
    <div>
      <h2 className="text-lg font-semibold">Follow-up visit</h2>
      {lines.length > 0 ? (
        <>
          <p className="mt-1 mb-2 text-sm text-gray-700">
            As the guide says it. For another time, change the guide.
          </p>
          <LineList lines={lines} />
        </>
      ) : (
        <p className="mt-1 text-gray-700">The guide has no line about a follow-up visit.</p>
      )}
    </div>
  );
}
