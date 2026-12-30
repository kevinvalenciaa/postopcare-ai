import { useEffect, useState } from 'react';
import { searchSurgeries } from '@/lib/clinicApi';
import { TypedName } from '@/lib/typedName';
import { FoundSurgery, SurgeryAnswer } from '@/types/surgery';

const TYPING_PAUSE_MS = 350;

export type SearchOutcome =
  | { status: 'nothing-typed' }
  | { status: 'searching' }
  | { status: 'failed'; reason: string }
  | { status: 'answered'; answer: SurgeryAnswer };

/** A surgery on the list, or a name to go on with although the list doesn't have it. */
export type Choice = FoundSurgery | 'none-of-these';

export interface SurgerySearch {
  name: string;
  typeName: (name: string) => void;
  outcome: SearchOutcome;
  retry: () => void;
  /** What someone picked when the name could mean several surgeries. */
  choice: Choice | null;
  choose: (choice: Choice) => void;
  /** Null until the name means one thing. */
  found: Choice | null;
  /** The typed words, if they are a name for what was found. */
  typedName: TypedName | null;
}

type Settled = { name: string; outcome: SearchOutcome };

/** Finds what a typed name means, once the person stops typing. */
export function useSurgerySearch(): SurgerySearch {
  const [name, setName] = useState('');
  const [settled, setSettled] = useState<Settled | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const typed = name.trim();
  const isSettled = settled?.name === typed;

  useEffect(() => {
    if (!typed || isSettled) return;
    const request = new AbortController();
    const settle = (outcome: SearchOutcome) => {
      if (!request.signal.aborted) setSettled({ name: typed, outcome });
    };
    const timer = setTimeout(() => {
      searchSurgeries(typed, request.signal).then(
        (answer) => settle({ status: 'answered', answer }),
        (error: Error) => settle({ status: 'failed', reason: error.message })
      );
    }, TYPING_PAUSE_MS);
    return () => {
      clearTimeout(timer);
      request.abort();
    };
  }, [typed, isSettled]);

  // An answer to another name never shows: its button would start the wrong guide.
  const outcome = outcomeFor(typed, isSettled ? settled : null);
  const found = foundIn(outcome, choice);
  return {
    name,
    typeName: (newName) => {
      setName(newName);
      setChoice(null);
    },
    outcome,
    retry: () => setSettled(null),
    choice,
    choose: setChoice,
    found,
    typedName: typedNameFor(typed, found, choice),
  };
}

function outcomeFor(typed: string, settled: Settled | null): SearchOutcome {
  if (!typed) return { status: 'nothing-typed' };
  return settled ? settled.outcome : { status: 'searching' };
}

function foundIn(outcome: SearchOutcome, choice: Choice | null): Choice | null {
  if (outcome.status !== 'answered') return null;
  const { answer } = outcome;
  switch (answer.result) {
    case 'ask_which':
      return choice;
    case 'not_an_operation':
      return null;
    case 'unknown':
      return 'none-of-these';
    default:
      return answer;
  }
}

function typedNameFor(name: string, found: Choice | null, choice: Choice | null) {
  if (!found) return null;
  const surgeryId = surgeryIdOf(found);
  // "Hernia repair" is no name for the inguinal one that someone picked.
  const isUnclear = choice !== null && surgeryId !== null;
  return isUnclear ? null : { name, surgeryId };
}

export function surgeryIdOf(choice: Choice): string | null {
  return choice === 'none-of-these' ? null : choice.surgery.id;
}
