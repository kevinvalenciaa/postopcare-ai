import { LucideIcon } from 'lucide-react';
import { cn } from '@/lib/utils';

interface IconHeadingProps {
  as: 'h2' | 'h3';
  icon: LucideIcon;
  iconClass: string;
  children: string;
}

export function IconHeading({ as: Heading, icon: Icon, iconClass, children }: IconHeadingProps) {
  return (
    <Heading className="mb-2 flex items-center gap-3 text-lg font-semibold text-gray-900">
      <span className={cn('rounded-lg p-2', iconClass)}>
        <Icon className="h-5 w-5" aria-hidden />
      </span>
      {children}
    </Heading>
  );
}
