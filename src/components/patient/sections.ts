import {
  Activity,
  AlertTriangle,
  Bandage,
  Calendar,
  ClipboardList,
  LucideIcon,
  Pill,
  Utensils,
} from 'lucide-react';
import { GuideLine, SectionId } from '@/types/patientGuide';

interface SectionStyle {
  title: string;
  icon: LucideIcon;
  iconClass: string;
}

export interface FilledSection extends SectionStyle {
  id: SectionId;
  lines: GuideLine[];
}

/** In the order the guide shows them. */
const SECTIONS: Record<SectionId, SectionStyle> = {
  warning_signs: {
    title: 'Warning signs',
    icon: AlertTriangle,
    iconClass: 'bg-red-50 text-red-600',
  },
  medicines: {
    title: 'Pain and medicines',
    icon: Pill,
    iconClass: 'bg-purple-50 text-purple-600',
  },
  wound: { title: 'Wound care', icon: Bandage, iconClass: 'bg-teal-50 text-teal-600' },
  activity: { title: 'Activity', icon: Activity, iconClass: 'bg-orange-50 text-orange-600' },
  food: { title: 'Food and nausea', icon: Utensils, iconClass: 'bg-blue-50 text-blue-600' },
  follow_up: { title: 'Follow-up', icon: Calendar, iconClass: 'bg-green-50 text-green-600' },
  other: {
    title: 'Other advice',
    icon: ClipboardList,
    iconClass: 'bg-gray-100 text-gray-600',
  },
};

const SECTION_IDS = Object.keys(SECTIONS) as SectionId[];

export function filledSections(lines: GuideLine[]): FilledSection[] {
  return SECTION_IDS.map((id) => ({
    id,
    ...SECTIONS[id],
    lines: lines.filter((line) => line.section === id),
  })).filter((section) => section.lines.length > 0);
}
