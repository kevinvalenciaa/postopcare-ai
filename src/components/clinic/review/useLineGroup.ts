import { useEffect, useState } from 'react';
import { loadLineGroup } from '@/lib/clinicApi';
import { ActionLevel, LineGroup, SheetLine } from '@/types/clinicGuide';
import { audienceOf } from '../audiences';

const TYPING_PAUSE_MS = 250;
const HAS_WORDS = /[A-Za-z]/; // as the API asks of a line

/** What a line will be if it is saved as it is typed now. `before` is the line it changes. */
export function useLineGroup(text: string, before: SheetLine | null): LineGroup {
  const unread: LineGroup = {
    group: before?.actionLevel ?? 'none',
    choices: ['call_911', 'call_clinic', 'normal', 'none'],
    mustChoose: false,
    audience: audienceOf(before?.option ?? null),
  };
  const [read, setRead] = useState(unread);

  useEffect(() => {
    if (!HAS_WORDS.test(text)) return;
    const request = new AbortController();
    const timer = setTimeout(() => {
      // Without an answer the last one stands. Saving applies the same rule, and shows the result.
      loadLineGroup(text, before, request.signal).then(setRead, () => {});
    }, TYPING_PAUSE_MS);
    return () => {
      clearTimeout(timer);
      request.abort();
    };
  }, [text, before]);

  return HAS_WORDS.test(text) ? read : unread;
}

/** A group that the words have since ruled out no longer counts as chosen. */
export function stillChosen(
  chosen: ActionLevel | null,
  { choices }: LineGroup
): ActionLevel | null {
  return chosen && choices.includes(chosen) ? chosen : null;
}
