// Specialty categories for procedures
export type Specialty = 'Orthopedic' | 'General Surgery' | 'OB/GYN' | 'Emergency';

// Individual procedure
export interface Procedure {
  id: string;
  name: string;
  specialty: Specialty;
  description?: string;
}

// Section types for handouts
export type SectionType =
  | 'overview'
  | 'pain-management'
  | 'activity-restrictions'
  | 'wound-care'
  | 'warning-signs'
  | 'follow-up-care';

// Citation in AMA format
export interface Citation {
  id: number;
  authors: string;
  title: string;
  journal: string;
  year: number;
  volume?: string;
  pages?: string;
  doi?: string;
  pmid?: string;
}

// Section content with citations
export interface HandoutSection {
  id: string;
  type: SectionType;
  title: string;
  content: string; // HTML content with citation superscripts
  citationIds: number[];
}

// Complete handout
export interface Handout {
  id: string;
  procedure: string;
  procedureCode?: string;
  generatedAt: string;
  title: string;
  sections: HandoutSection[];
  citations: Citation[];
  slug?: string;
  publicUrl?: string;
  qrUrl?: string;
}
