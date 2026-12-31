'use client';

import Link from 'next/link';
import { ClipboardList } from 'lucide-react';
import { createSampleGuide, loadStartOptions } from '@/lib/clinicApi';
import { startGuidedExample } from '@/lib/guidedExample';
import { keepTypedName, sourcePagePath } from '@/lib/typedName';
import { Panel } from '../Panel';
import { GuidesMadeHere } from './GuidesMadeHere';
import { ModelIsOff } from './ModelIsOff';
import { NewGuideButton } from './NewGuideButton';
import { NextStep } from './NextStep';
import { ReadyGuide } from './ReadyGuide';
import { SurgerySearchBox } from './SurgerySearchBox';
import { useLoaded } from './useLoaded';
import { Choice, SurgerySearch, surgeryIdOf, useSurgerySearch } from './useSurgerySearch';

export function HomeScreen() {
  const { value: options } = useLoaded(loadStartOptions);
  const search = useSurgerySearch();
  // Until the options are there, the steps stay on. The next page looks again.
  const isModelOff = options?.canAskModel === false;

  return (
    <>
      {isModelOff && (
        <div className="mb-6">
          <ModelIsOff />
        </div>
      )}
      <div className="grid items-start gap-6 lg:grid-cols-[3fr_2fr]">
        <Panel aria-labelledby="question">
          <h1 id="question" className="text-2xl font-bold text-balance">
            What surgery did the patient have?
          </h1>
          <SurgerySearchBox
            search={search}
            questionId="question"
            stepFor={(choice) => stepFor(choice, search, isModelOff)}
          />
        </Panel>
        <Panel aria-label="Other ways to start">
          <h2 className="text-lg font-semibold">Already have an instruction sheet?</h2>
          <p className="mt-1 text-gray-700">
            Paste it for any surgery. We’ll show what is missing, vague or contradictory, and keep
            your wording.
          </p>
          <div className="mt-3">
            <NextStep {...toSourcePage(search)} look="other" isOff={isModelOff}>
              <ClipboardList aria-hidden />
              Use our own sheet
            </NextStep>
          </div>
          <h2 className="mt-6 text-lg font-semibold">Just looking?</h2>
          <p className="mt-1 text-gray-700">
            Follow a gallbladder surgery sheet with four problems in it, from the check to the
            patient page. It uses no AI model.
          </p>
          <div className="mt-3">
            <NewGuideButton create={startSample} failureTitle="We couldn’t open the sample">
              Try the sample sheet
            </NewGuideButton>
          </div>
          <p className="mt-4">
            <Link href="/how-we-tested" className="text-blue-800 underline">
              How we tested the check, and what it missed
            </Link>
          </p>
        </Panel>
      </div>
      <GuidesMadeHere />
    </>
  );
}

async function startSample() {
  const guide = await createSampleGuide();
  startGuidedExample(guide.id);
  return guide;
}

function stepFor(choice: Choice, search: SurgerySearch, isModelOff: boolean) {
  if (choice !== 'none-of-these' && choice.guide) {
    const ownGuide = { ...toSourcePage(search), isOff: isModelOff };
    return <ReadyGuide guide={choice.guide} ownGuide={ownGuide} />;
  }
  const canBeDrafted = choice !== 'none-of-these' && choice.result === 'can_be_drafted';
  return (
    <NextStep {...toSourcePage(search)} isOff={isModelOff}>
      {canBeDrafted ? 'Start this guide' : 'Paste your sheet'}
    </NextStep>
  );
}

/** Takes along what the search has found so far, if anything. */
function toSourcePage({ found, typedName }: SurgerySearch) {
  return {
    href: sourcePagePath(found && surgeryIdOf(found)),
    onGo: () => keepTypedName(typedName),
  };
}
