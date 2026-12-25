'use client';

import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { changeGuide, GuideHasChanged } from '@/lib/clinicApi';
import { GuideChange, withConfirmed } from '@/lib/guideChanges';
import { DraftReview, GuideReview, PatientDetail, Problem } from '@/types/clinicGuide';
import { APPROVE_BAR, openProblemOf, problemAnchor } from './anchors';

/** Picks the id of the element that takes the focus once a change is on the screen. */
export type FocusAfter = (review: GuideReview) => string;

interface ReviewState {
  review: GuideReview;
  /** The problems that the last change brought up. */
  raised: Problem[];
  /** Why the last change was refused, when the guide wasn't what this page showed. */
  refusal: string | null;
  save: (change: GuideChange, confirmed: PatientDetail[], focusAfter: FocusAfter) => Promise<void>;
  openProblem: Problem | undefined;
  chooseProblem: (key: string) => void;
  /** For a change that may settle the open problem. */
  focusOnNextProblem: FocusAfter;
}

const ReviewContext = createContext<ReviewState | null>(null);

interface ReviewProviderProps {
  id: string;
  initial: GuideReview;
  children: React.ReactNode;
}

/** Holds the guide as the server last returned it. Every change goes through `save`. */
export function ReviewProvider({ id, initial, children }: ReviewProviderProps) {
  const router = useRouter();
  const [shown, setShown] = useState({ review: initial, raised: [] as Problem[] });
  const [refusal, setRefusal] = useState<string | null>(null);
  const [chosenKey, setChosenKey] = useState<string | null>(null);
  const [focus, setFocus] = useState<{ id: string } | null>(null);
  const latest = useRef(initial);
  const lastSave = useRef(Promise.resolve());

  useEffect(() => {
    if (focus) moveFocusTo(focus.id);
  }, [focus]);

  function show(review: GuideReview) {
    const raised = raisedBetween(latest.current, review);
    latest.current = review;
    setShown({ review, raised });
    router.refresh(); // so that the browser's Back button returns to the guide as it is now
  }

  async function send(change: GuideChange, focusAfter: FocusAfter) {
    try {
      const review = await changeGuide(id, revisionOf(latest.current), change);
      show(review);
      setRefusal(null);
      setFocus({ id: focusAfter(review) });
    } catch (error) {
      if (error instanceof GuideHasChanged) {
        show(error.review);
        setRefusal(error.message);
      }
      throw error;
    }
  }

  /** One at a time, since each change is made on what the one before it returned. */
  function save(change: GuideChange, confirmed: PatientDetail[], focusAfter: FocusAfter) {
    const saved = lastSave.current.then(() => send(withConfirmed(change, confirmed), focusAfter));
    lastSave.current = saved.catch(() => {});
    return saved;
  }

  function chooseProblem(key: string) {
    setChosenKey(key);
    setFocus({ id: problemAnchor(key) });
  }

  function focusOnNextProblem(review: GuideReview): string {
    const next = openProblemOf(review, chosenKey);
    return next ? problemAnchor(next.key) : APPROVE_BAR;
  }

  const openProblem = openProblemOf(shown.review, chosenKey);
  return (
    <ReviewContext
      value={{ ...shown, refusal, save, openProblem, chooseProblem, focusOnNextProblem }}
    >
      {children}
    </ReviewContext>
  );
}

export function useReview(): ReviewState {
  const state = useContext(ReviewContext);
  if (!state) throw new Error('This component needs a ReviewProvider around it');
  return state;
}

/** For the parts of the screen that only a draft has. */
export function useDraft(): ReviewState & { review: DraftReview } {
  const { review, ...state } = useReview();
  if (review.status !== 'draft') throw new Error('This component is for a draft');
  return { ...state, review };
}

/** Shows the top of an element that is taller than half the window, such as an open problem. */
function moveFocusTo(id: string) {
  const element = document.getElementById(id);
  if (!element) return;
  const isTall = element.offsetHeight > window.innerHeight / 2;
  element.focus({ preventScroll: true });
  element.scrollIntoView({ block: isTall ? 'start' : 'nearest' });
}

function revisionOf(review: GuideReview): string {
  return review.status === 'draft' ? review.revision : '';
}

function raisedBetween(before: GuideReview, after: GuideReview): Problem[] {
  if (before.status !== 'draft' || after.status !== 'draft') return [];
  const known = new Set(before.problems.map((problem) => problem.key));
  return after.problems.filter((problem) => !known.has(problem.key));
}
