import { useState } from 'react';
import { NewGuide, PatientDetail } from '@/types/clinicGuide';
import { aboutGuideBeingMade, aboutUnsaved, LeaveQuestion } from '../leaveQuestion';
import {
  NOTHING_TYPED,
  Order,
  sendOrder,
  sentWith,
  SOURCE_TEXTS,
  SourceName,
  Typed,
  unsavedName,
} from './sources';

export type OrderGuide = (order: Order, confirmed: PatientDetail[]) => Promise<NewGuide>;

interface OrderBeingMade {
  source: SourceName;
  sent: Typed;
}

/**
 * Orders guides, and knows what to ask before someone leaves. It stands above the form, which goes
 * away if they change the surgery while a guide is being made.
 */
export function useGuideOrders(typed: Typed) {
  const [beingMade, setBeingMade] = useState<OrderBeingMade | null>(null);
  /** What is in the last guide that was made. */
  const [saved, setSaved] = useState(NOTHING_TYPED);

  const orderGuide: OrderGuide = async (order, confirmed) => {
    const latest = { source: order.source, sent: sentWith(order.source, typed) };
    setBeingMade(latest);
    try {
      const guide = await sendOrder(order, confirmed);
      setSaved(latest.sent);
      return guide;
    } finally {
      setBeingMade((current) => (current === latest ? null : current));
    }
  };

  return { orderGuide, question: questionAbout(typed, saved, beingMade) };
}

function questionAbout(
  typed: Typed,
  saved: Typed,
  beingMade: OrderBeingMade | null
): LeaveQuestion | undefined {
  const unsaved = unsavedName(typed, saved);
  if (!unsaved) return undefined;
  const isAllSent = beingMade !== null && !unsavedName(typed, beingMade.sent);
  return isAllSent
    ? aboutGuideBeingMade(SOURCE_TEXTS[beingMade.source].startOver)
    : aboutUnsaved(unsaved);
}
