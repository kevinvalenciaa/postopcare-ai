import { GuideReview, Problem, Topic, TopicStep } from '@/types/clinicGuide';
import { problemAnchor, topicAnchor } from '../anchors';
import { TOPICS } from '../labels';

interface Task {
  /** The element to work on. */
  anchor: string;
  /** Null when the task is to confirm a topic's lines. */
  problemKey: string | null;
}

/** What is left to do, from a topic on: the rest of it, the topics after it, then the others. */
export function nextTask(review: GuideReview, topic: Topic | null): Task | undefined {
  if (review.status !== 'draft') return undefined;
  const { problems, steps } = review;
  const unfinished = steps.filter((step) => !isFinished(step));
  const next = unfinished.find((step) => positionOf(step.topic) >= positionOf(topic));
  const step = next ?? unfinished[0];
  const problemKey = step ? step.problemKeys[0] : problems[0]?.key;
  if (problemKey) return { anchor: problemAnchor(problemKey), problemKey };
  return step && { anchor: topicAnchor(step.topic), problemKey: null };
}

export function isFinished(step: TopicStep): boolean {
  return step.problemKeys.length === 0 && !needsConfirming(step);
}

export function needsConfirming({ lineIds, decisionId }: TopicStep): boolean {
  return lineIds.length > 0 && decisionId === null;
}

/** Null for the phone numbers, which are in no topic. */
export function topicOf(problem: Problem | undefined, review: GuideReview): Topic | null {
  if (review.status !== 'draft' || !problem) return null;
  return review.steps.find((step) => step.problemKeys.includes(problem.key))?.topic ?? null;
}

function positionOf(topic: Topic | null): number {
  return topic === null ? 0 : TOPICS.indexOf(topic);
}
