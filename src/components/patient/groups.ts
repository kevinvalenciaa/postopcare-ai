import { Ban, Check, CircleCheck, LucideIcon, Phone, TriangleAlert } from 'lucide-react';
import { GuideLine, LineGroup } from '@/types/patientGuide';

export const GROUPS: Record<LineGroup, { title: string; icon: LucideIcon }> = {
  call_911: { title: 'Call 911', icon: Phone },
  call_clinic: { title: 'Call us today', icon: TriangleAlert },
  do: { title: 'Do', icon: Check },
  avoid: { title: 'Avoid', icon: Ban },
  normal: { title: 'Usually normal', icon: CircleCheck },
};

export function linesInGroup(group: LineGroup, lines: GuideLine[]): GuideLine[] {
  return lines.filter((line) => line.group === group);
}
