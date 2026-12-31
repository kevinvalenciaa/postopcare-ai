'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { loadStartOptions, loadSurgery } from '@/lib/clinicApi';
import { keepTypedName, sourcePagePath, TypedName, useTypedName } from '@/lib/typedName';
import { SurgeryWithPages } from '@/types/surgery';
import { AskBeforeLeaving } from '../AskBeforeLeaving';
import { FailureNotice } from '../FailureNotice';
import { aboutGuideBeingMade, aboutUnsaved, LeaveQuestion } from '../leaveQuestion';
import { ModelIsOff } from '../start/ModelIsOff';
import { useLoaded } from '../start/useLoaded';
import { ChooseSurgery } from './ChooseSurgery';
import { NewGuideForm } from './NewGuideForm';
import {
  NOTHING_TYPED,
  SOURCE_TEXTS,
  SourceName,
  SurgeryForGuide,
  Typed,
  unsavedName,
} from './sources';

interface NewGuideScreenProps {
  /** From the address, so it may be missing or wrong. */
  surgeryId: string | null;
}

export function NewGuideScreen({ surgeryId }: NewGuideScreenProps) {
  const [typed, setTyped] = useState(NOTHING_TYPED);
  const [sourceInUse, setSourceInUse] = useState<SourceName | null>(null);
  return (
    <>
      <NewGuide
        surgeryId={surgeryId}
        typed={typed}
        onChange={(changes) => setTyped((before) => ({ ...before, ...changes }))}
        onSending={setSourceInUse}
      />
      <AskBeforeLeaving question={questionAbout(typed, sourceInUse)} />
    </>
  );
}

function questionAbout(typed: Typed, sourceInUse: SourceName | null): LeaveQuestion | undefined {
  const unsaved = unsavedName(typed);
  if (!unsaved) return undefined;
  return sourceInUse
    ? aboutGuideBeingMade(SOURCE_TEXTS[sourceInUse].startOver)
    : aboutUnsaved(unsaved);
}

interface NewGuideProps extends NewGuideScreenProps {
  typed: Typed;
  onChange: (changes: Partial<Typed>) => void;
  onSending: (source: SourceName | null) => void;
}

function NewGuide({ surgeryId, typed, onChange, onSending }: NewGuideProps) {
  const router = useRouter();
  const typedName = useTypedName();
  const [isChanging, setIsChanging] = useState(false);
  const [hasChosenHere, setHasChosenHere] = useState(false);
  const load = useCallback(
    () => Promise.all([loadStartOptions(), surgeryId ? loadSurgery(surgeryId) : null]),
    [surgeryId]
  );
  const { value, failure, retry } = useLoaded(load);

  function choose(chosenId: string | null, newTypedName: TypedName | null) {
    keepTypedName(newTypedName);
    onChange({ usesOwnName: false });
    setIsChanging(false);
    setHasChosenHere(true);
    router.replace(sourcePagePath(chosenId));
  }

  if (failure) {
    return (
      <FailureNotice title="We can’t show this page right now" onRetry={retry}>
        {failure}
      </FailureNotice>
    );
  }
  if (!value) return <p className="text-gray-700">Loading…</p>;

  const [{ canAskModel, maxSheetLength }, listed] = value;
  const surgery = surgeryForGuide(surgeryId, listed, typedName);
  if (!canAskModel) return <NothingToStart />;
  if (!surgery || isChanging) {
    return (
      <>
        <h1 className="text-2xl font-bold sm:text-3xl">New guide</h1>
        <ChooseSurgery
          current={surgery?.name ?? null}
          onKeep={() => {
            setIsChanging(false);
            setHasChosenHere(true);
          }}
          onChoose={choose}
        />
      </>
    );
  }
  return (
    <>
      <ConfirmedSurgery
        name={surgery.name}
        isListed={surgery.surgeryId !== null}
        takesFocus={hasChosenHere}
        onChange={() => setIsChanging(true)}
      />
      <NewGuideForm
        surgery={surgery}
        ownName={ownNameFor(listed, typedName)}
        maxSheetLength={maxSheetLength}
        typed={typed}
        onChange={onChange}
        onSending={onSending}
      />
    </>
  );
}

/** Null when the clinic still has to say which one it is. */
function surgeryForGuide(
  id: string | null,
  listed: SurgeryWithPages | null,
  typedName: TypedName | null
): SurgeryForGuide | null {
  if (listed) return { surgeryId: listed.surgery.id, name: listed.surgery.name, pages: listed.pages };
  if (id === null && typedName?.surgeryId === null) {
    return { surgeryId: null, name: typedName.name, pages: [] };
  }
  return null;
}

/** The clinic's own name for a surgery on the list. Patients don't know short forms like "TKR". */
function ownNameFor(listed: SurgeryWithPages | null, typedName: TypedName | null): string | null {
  if (!listed || typedName?.surgeryId !== listed.surgery.id) return null;
  const { name, shortForms } = listed.surgery;
  const isNoOtherName = [name, ...shortForms].some(
    (each) => each.toLowerCase() === typedName.name.toLowerCase()
  );
  return isNoOtherName ? null : typedName.name;
}

interface ConfirmedSurgeryProps {
  name: string;
  isListed: boolean;
  /** For who has just chosen it, because the box they used is gone. */
  takesFocus: boolean;
  onChange: () => void;
}

function ConfirmedSurgery({ name, isListed, takesFocus, onChange }: ConfirmedSurgeryProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (takesFocus) heading.current?.focus();
  }, [takesFocus]);

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <h1
        ref={heading}
        tabIndex={-1}
        className="text-2xl font-bold text-balance wrap-anywhere sm:text-3xl"
      >
        New guide: {name}
      </h1>
      <Button type="button" variant="outline" className="h-11" onClick={onChange}>
        Change the surgery
      </Button>
      {!isListed && (
        <p className="basis-full text-gray-700">
          This name isn’t on our list, so patients read it as you typed it.
        </p>
      )}
    </div>
  );
}

function NothingToStart() {
  return (
    <>
      <h1 className="mb-6 text-2xl font-bold sm:text-3xl">New guide</h1>
      <ModelIsOff />
      <Link href="/" className="mt-6 inline-block text-blue-800 underline">
        Go to the start page
      </Link>
    </>
  );
}
