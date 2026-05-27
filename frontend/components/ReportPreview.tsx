import { Card, CardContent } from "@/components/ui/card";

export function ReportPreview({ markdown }: { markdown: string }) {
  return (
    <Card>
      <CardContent className="p-0">
        <pre className="max-h-[720px] overflow-auto whitespace-pre-wrap rounded-2xl bg-slate-950 p-6 text-sm leading-7 text-slate-100">
          {markdown}
        </pre>
      </CardContent>
    </Card>
  );
}
