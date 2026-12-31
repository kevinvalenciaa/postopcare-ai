import { createBrowserStore, useStored } from './browserStore';

/** The sample guide that this browser is led through, from its review to the patient page. */
interface GuidedExample {
  guideId: string;
  /** Without the code of a copy. Null until the guide is approved. */
  patientPath: string | null;
}

/** Either is enough to know it by. The patient page must not know the guide's id. */
export type GuidePlace = { guideId: string } | { patientPath: string };

const store = createBrowserStore<GuidedExample | null>({
  key: 'guided-example',
  storage: () => localStorage,
  restore: (stored) => (isGuidedExample(stored) ? stored : null),
});

export function startGuidedExample(guideId: string) {
  store.write({ guideId, patientPath: null });
}

export function closeGuidedExample() {
  store.write(null);
}

export function useIsGuided(place: GuidePlace): boolean {
  const example = useStored(store);
  if (example === null) return false;
  if ('guideId' in place) return example.guideId === place.guideId;
  return example.patientPath === withoutCode(place.patientPath);
}

/** Lets the patient page know that the guided example leads there. */
export function leadToPatientPage(guideId: string, path: string) {
  const patientPath = withoutCode(path);
  const example = store.read();
  if (example?.guideId !== guideId || example.patientPath === patientPath) return;
  store.write({ guideId, patientPath });
}

function withoutCode(path: string): string {
  return path.split('?')[0];
}

function isGuidedExample(stored: unknown): stored is GuidedExample {
  const { guideId, patientPath } = (stored ?? {}) as Partial<GuidedExample>;
  return typeof guideId === 'string' && (patientPath === null || typeof patientPath === 'string');
}
