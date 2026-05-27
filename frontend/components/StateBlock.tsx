import { Card, CardContent } from "@/components/ui/card";

export function StateBlock({
  title,
  description,
}: {
  title: string;
  description?: string;
}) {
  return (
    <Card>
      <CardContent className="p-6">
        <p className="text-sm font-semibold text-foreground">{title}</p>
        {description ? <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p> : null}
      </CardContent>
    </Card>
  );
}
