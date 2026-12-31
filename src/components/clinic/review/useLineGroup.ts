import { useEffect, useState } from 'react';
import { loadLineGroup } from '@/lib/clinicApi';
import { ActionLevel, LineGroup, SheetLine } from '@/types/clinicGuide';
import { audienceOf } from '../audiences';

const TYPING_PAUSE_MS = 250;
const HAS_WORDS = /[A-Za-z]/; // as the API asks of a line
const ALL_GROUPS: ActionLevel[] = ['call_911', 'call_clinic', 'normal', 'none'];
const FOR_HELP: ActionLevel[] = ['call_911', 'call_clinic'];

export interface LinePlace extends LineGroup {
  /** False when the server didn't say what the words mean. */
  isRead: boolean;
}

/**
 * What a line will be if it is saved as it is typed now. `before` is the line it changes, and
 * `refusedText` the words that weren't saved because nobody had chosen a group for them.
 */
export function useLineGroup(
  text: string,
  before: SheetLine | null,
  refusedText: string | null = null
): LinePlace {
  const unread: LinePlace = {
    group: before?.actionLevel ?? 'none',
    choices: ALL_GROUPS,
    mustChoose: false,
    audience: audienceOf(before?.option ?? null),
    isRead: false,
  };
  const [read, setRead] = useState(unread);

  useEffect(() => {
    if (!HAS_WORDS.test(text)) return;
    const request = new AbortController();
    const timer = setTimeout(() => {
      loadLineGroup(text, before, request.signal).then(
        (place) => setRead({ ...place, isRead: true }),
        () => {
          if (!request.signal.aborted) setRead((last) => withoutAnswer(last, text, before));
        }
      );
    }, TYPING_PAUSE_MS);
    return () => {
      clearTimeout(timer);
      request.abort();
    };
  }, [text, before]);

  if (!HAS_WORDS.test(text)) return unread;
  const isUnasked = text === refusedText && !read.mustChoose;
  return isUnasked ? withoutAnswer(read, text, before) : read;
}

/**
 * The last answer stands, and saving applies the same rule. But new words in an urgent line may need
 * another group, and saving is refused without one, so the clinician chooses it here.
 */
function withoutAnswer(last: LinePlace, text: string, before: SheetLine | null): LinePlace {
  if (!before || !FOR_HELP.includes(before.actionLevel)) return { ...last, isRead: false };
  return {
    ...last,
    group: before.actionLevel,
    choices: ALL_GROUPS,
    mustChoose: text !== before.text,
    isRead: false,
  };
}

/** A group that the words have since ruled out no longer counts as chosen. */
export function stillChosen(
  chosen: ActionLevel | null,
  { choices }: LineGroup
): ActionLevel | null {
  return chosen && choices.includes(chosen) ? chosen : null;
}
