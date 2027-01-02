'use client';

import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { flushSync } from 'react-dom';
import { changeGuide, GroupMissing, GuideHasChanged } from '@/lib/clinicApi';
import { GuideChange, withConfirmed } from '@/lib/guideChanges';
import { DraftReview, GuideReview, PatientDetail, Problem, Topic } from '@/types/clinicGuide';
import { APPROVE_BAR, openProblemOf, problemAnchor } from './anchors';
import { finishedLinesToOffer, finishedNeighborsToOffer } from './clearedBoxes';
import { nextTask, topicOf } from './drafted/tasks';
import { TypedLine, TypedText, Unsaved, useTypedText } from './useTypedText';

/**
 * Picks the id of the element that takes the focus once a change is on the screen, unless the person
 * went on to something else while it was being saved.
 */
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
  const lastFailure = useRef<Error | null>(null);
  /** What had the focus at the last click on a save, or got it once one was done. */
  const focusOfSave = useRef<Element | null>(null);

  useEffect(() => {
    if (focus) moveFocusTo(focus.id);
  }, [focus]);

  function show(review: GuideReview, { isUndo = false }: Pick<GuideChange, 'isUndo'>) {
    const raised = raisedBetween(latest.current, review);
    latest.current = review;
    setShown({ review, raised, wasUndone: isUndo });
    typedText.bringUpToDate(review);
    router.refresh(); // so that the browser's Back button returns to the guide as it is now
  }

  async function send(
    change: GuideChange,
    { confirmed, focusAfter, onSaved, onGroupMissing }: SaveOptions
  ) {
    try {
      const sent = withConfirmed(change, confirmed);
      const review = await changeGuide(id, revisionOf(latest.current), sent);
      // At once, so that the focus is no longer on something that this change took off the page.
      flushSync(() => {
        onSaved?.();
        finishedNeighborsToOffer(typedText.filledIn, latest.current, review).forEach(
          typedText.openLine
        );
        show(review, change);
        setRefusal(null);
      });
      if (!isFocusElsewhere(focusOfSave.current)) {
        flushSync(() => moveFocus(focusAfter(review)));
        focusOfSave.current = document.activeElement;
      }
    } catch (error) {
      if (error instanceof GroupMissing) onGroupMissing?.();
      if (error instanceof GuideHasChanged) {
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
   * One at a time, since each change is made on what the one before it returned. If that one fails
   * after the click on this one, the guide isn't what the clinician thought it would be by now.
   */
  function save(change: GuideChange, options: SaveOptions) {
    focusOfSave.current = document.activeElement;
    const failureSeen = lastFailure.current;
    const saved = lastSave.current.then(() => {
      const failure = lastFailure.current;
      if (failure && failure !== failureSeen) throw reasonNotSent(failure);
      return send(change, options);
    });
    lastSave.current = saved.catch((error) => {
      lastFailure.current = error;
    });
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

/** Whether somebody moved it there. It falls back to the body when its element goes or is disabled. */
function isFocusElsewhere(before: Element | null): boolean {
  const { activeElement, body } = document;
  return activeElement !== null && activeElement !== body && activeElement !== before;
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

/** For a change that was waiting for the one that failed. */
function reasonNotSent(failure: Error): Error {
  if (failure instanceof GuideHasChanged) return failure;
  return new Error('The change before this one wasn’t saved.');
}

function revisionOf(review: GuideReview): string {
  return review.status === 'draft' ? review.revision : '';
}

function raisedBetween(before: GuideReview, after: GuideReview): Problem[] {
  if (before.status !== 'draft' || after.status !== 'draft') return [];
  const known = new Set(before.problems.map((problem) => problem.key));
  return after.problems.filter((problem) => !known.has(problem.key));
}
