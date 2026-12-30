import { OpenGuide, Reader } from '@/types/patientGuide';

interface Title {
  /** Stands above the name of the surgery. */
  lead: string;
  inOneRow: (surgery: string) => string;
}

const TITLES: Record<Reader, Title> = {
  patient: {
    lead: 'After your surgery',
    inOneRow: (surgery) => `After your surgery: ${surgery}`,
  },
  helper: {
    lead: 'Caring for someone after',
    inOneRow: (surgery) => `Caring for someone after ${surgery}`,
  },
};

export function titleLead({ reader }: Pick<OpenGuide, 'reader'>): string {
  return TITLES[reader].lead;
}

/** The name of the surgery stays as the clinic wrote it. */
export function titleInOneRow(reader: Reader, operationName: string): string {
  return TITLES[reader].inOneRow(operationName);
}
