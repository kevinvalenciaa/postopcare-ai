/** What someone is asked before they leave a page, and what they are told about it. */
export interface LeaveQuestion {
  title: string;
  /** What happens to what they typed. */
  reason: string;
  leaveLabel: string;
}

/** `name` as in "You haven't saved line 6". */
export function aboutUnsaved(name: string): LeaveQuestion {
  return {
    title: 'Leave without saving?',
    reason: `You haven’t saved ${name}. If you leave this page, what you typed is lost.`,
    leaveLabel: 'Leave without saving',
  };
}

/** `startOver` as in "you'll have to paste your sheet again". */
export function aboutGuideBeingMade(startOver: string): LeaveQuestion {
  return {
    title: 'Leave this page?',
    reason: `Your guide is still being made. If you leave, it goes on, and you’ll find it in the list of guides. If it fails, you’ll have to ${startOver}.`,
    leaveLabel: 'Leave this page',
  };
}
