import { Card } from '@/components/ui/card';
import { cn } from '@/lib/utils';

export function PatientCard({ className, ...props }: React.ComponentProps<typeof Card>) {
  return <Card className={cn('gap-0 p-4 sm:p-5', className)} {...props} />;
}
