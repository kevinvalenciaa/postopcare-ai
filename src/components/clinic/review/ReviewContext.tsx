'use client';

import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { changeGuide, GroupMissing, GuideHasChanged } from '@/lib/clinicApi';
import { GuideChange, withConfirmed } from '@/lib/guideChanges';
import { DraftReview, GuideReview, PatientDetail, Problem, Topic } from '@/types/clinicGuide';
import { APPROVE_BAR, openProblemOf, problemAnchor } from './anchors';
import { finishedLinesToOffer, finishedNeighborsToOffer } from './clearedBoxes';
import { nextTask, topicOf } from './drafted/tasks';
import { TypedLine, TypedText, Unsaved, useTypedText } from './useTypedText';

/** Picks the id of the element that takes the focus once a change is on the screen. */
export type FocusAfter = (review: GuideReview) => string;

export interface SaveOptions {
  confirmed: PatientDetail[];
  focusAfter: FocusAfter;
  onSaved?: () => void;
  /** The new words of an urgent line need a group, and none was sent. */
  onGroupMissing?: () => void;
}

interface ReviewState {
  review: GuideReview;
  /** The problems that the last change brought up. */
  raised: Problem[];
  /** Whether that change was an undo, so that they aren't new. */
  wasUndone: boolean;
  /** Why the last change was refused, when the guide wasn't what this page showed. */
  refusal: string | null;
  save: (change: GuideChange, options: SaveOptions) => Promise<void>;
  openProblem: Problem | undefined;
  chooseProblem: (key: string) => void;
  /** For a change that may settle the open problem. */
  focusOnNextProblem: FocusAfter;
  /** For a change that finishes something on a topic of a drafted guide. */
  focusOnNextTask: (review: GuideReview, topic: Topic | null) => string;
  typedText: TypedText;
  openLineForm: (form: TypedLine) => void;
  stopApprovalAt: (unsaved: Unsaved) => void;
  goTo: (unsaved: Unsaved) => void;
  moveFocus: (id: string) => void;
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
  const [shown, setShown] = useState({
    review: initial,
    raised: [] as Problem[],
    wasUndone: false,
  });
  const [refusal, setRefusal] = useState<string | null>(null);
  const [chosenKey, setChosenKey] = useState<string | null>(null);
  const [focus, setFocus] = useState<{ id: string } | null>(null);
  const typedText = useTypedText();
  const latest = useRef(initial);
  const lastSave = useRef(Promise.resolve());
  const lastRefusal = useRef<GuideHasChanged | null>(null);

  useEffect(() => {
    if (focus) moveFocusTo(focus.id);
  }, [focus]);

  function show(review: GuideReview, { isUndo = false }: Pick<GuideChange, 'isUndo'>) {
    const raised = raisedBetween(latest.current, review);
    latest.current = review;
    setShown({ review, raised, wasUndone: isUndo });
    typedText.closeOutdated(review);
    router.refresh(); // so that the browser's Back button returns to the guide as it is now
  }

  async function send(
    change: GuideChange,
    { confirmed, focusAfter, onSaved, onGroupMissing }: SaveOptions
  ) {
    try {
      const sent = withConfirmed(change, confirmed);
      const review = await changeGuide(id, revisionOf(latest.current), sent);
      onSaved?.();
      finishedNeighborsToOffer(typedText.filledIn, latest.current, review).forEach(
        typedText.openLine
      );
      show(review, change);
      setRefusal(null);
      moveFocus(focusAfter(review));
    } catch (error) {
      if (error instanceof GroupMissing) onGroupMissing?.();
      if (error instanceof GuideHasChanged) {
        lastRefusal.current = error;
        keepOpen(latest.current, error.review);
        show(error.review, {});
        setRefusal(error.message);
      }
      throw error;
    }
  }

  /** Nobody asked for the guide to change, so what they were working on stays where it was. */
  function keepOpen(before: GuideReview, now: GuideReview) {
    setChosenKey((chosen) => openProblemOf(before, chosen)?.key ?? null);
    finishedLinesToOffer(typedText.filledIn, before, now).forEach(typedText.openLine);
    typedText.closeUnchanged();
  }

  /**
   * One at a time, since each change is made on what the one before it returned. If that one was
   * refused, the others were made for a guide that is no longer there, and nobody has seen this one.
   */
  function save(change: GuideChange, options: SaveOptions) {
    const refusalSeen = lastRefusal.current;
    const saved = lastSave.current.then(() => {
      if (lastRefusal.current && lastRefusal.current !== refusalSeen) throw lastRefusal.current;
      return send(change, options);
    });
    lastSave.current = saved.catch(() => {});
    return saved;
  }

  function moveFocus(elementId: string) {
    setFocus({ id: elementId });
  }

  function chooseProblem(key: string) {
    setChosenKey(key);
    moveFocus(problemAnchor(key));
  }

  function openLineForm(form: TypedLine) {
    typedText.openLine(form);
    moveFocus(form.id);
  }

  function goTo({ id: elementId, problemKey }: Unsaved) {
    if (problemKey) setChosenKey(problemKey);
    moveFocus(elementId);
  }

  function stopApprovalAt(unsaved: Unsaved) {
    typedText.setStoppedAt(unsaved.id);
    goTo(unsaved);
  }

  /** Opens the task if it is a problem, since only an open problem can take the focus. */
  function focusOnNextTask(review: GuideReview, topic: Topic | null): string {
    const task = nextTask(review, topic);
    setChosenKey(task?.problemKey ?? null);
    return task?.anchor ?? APPROVE_BAR;
  }

  function focusOnNextProblem(review: GuideReview): string {
    if (review.status === 'draft' && review.drafting) {
      return focusOnNextTask(review, topicOf(openProblem, shown.review));
    }
    const next = openProblemOf(review, chosenKey);
    return next ? problemAnchor(next.key) : APPROVE_BAR;
  }

  const openProblem = openProblemOf(shown.review, chosenKey);
  return (
    <ReviewContext
      value={{
        ...shown,
        refusal,
        save,
        openProblem,
        chooseProblem,
        focusOnNextProblem,
        focusOnNextTask,
        typedText,
        openLineForm,
        stopApprovalAt,
        goTo,
        moveFocus,
      }}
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

/** Shows a field with its whole form, which can say why the focus moved there. */
function moveFocusTo(id: string) {
  const element = document.getElementById(id);
  if (!element) return;
  element.focus({ preventScroll: true });
  bringIntoView(element.closest('form') ?? element);
}

/** Shows the top of an element that is taller than half the window, such as an open problem. */
function bringIntoView(element: HTMLElement) {
  const isTall = element.offsetHeight > window.innerHeight / 2;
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
