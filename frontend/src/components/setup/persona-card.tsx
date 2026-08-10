import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ConfigProfile } from "@/lib/types";

export function PersonaCard({ name, profile }: { name: string; profile: ConfigProfile }) {
  return (
    <Card className="border-border bg-card">
      <CardHeader>
        <div className="flex items-center justify-between gap-3">
          <CardTitle className="text-sm font-medium">{profile.label}</CardTitle>
          <Badge variant="outline" className="border-primary/30 text-primary font-mono text-[10px]">
            {profile.domain}
          </Badge>
        </div>
        <p className="text-xs text-muted-foreground font-mono">
          {name} · {profile.experience_years}+ yrs target
        </p>
      </CardHeader>
      <CardContent className="space-y-3">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-wide text-muted-foreground mb-1.5">
            Strong keywords ({profile.strong_keywords.length})
          </div>
          <div className="flex flex-wrap gap-1">
            {profile.strong_keywords.map((k) => (
              <Badge
                key={k}
                variant="outline"
                className="border-emerald-500/25 text-emerald-400 bg-emerald-500/5 font-mono text-[10px] font-normal"
              >
                {k}
              </Badge>
            ))}
          </div>
        </div>
        <div>
          <div className="text-[11px] font-mono uppercase tracking-wide text-muted-foreground mb-1.5">
            Support keywords ({profile.support_keywords.length})
          </div>
          <div className="flex flex-wrap gap-1">
            {profile.support_keywords.map((k) => (
              <Badge
                key={k}
                variant="outline"
                className="border-border text-muted-foreground font-mono text-[10px] font-normal"
              >
                {k}
              </Badge>
            ))}
          </div>
        </div>
        {profile.exclude_keywords.length > 0 && (
          <div>
            <div className="text-[11px] font-mono uppercase tracking-wide text-muted-foreground mb-1.5">
              Excluded ({profile.exclude_keywords.length})
            </div>
            <div className="flex flex-wrap gap-1">
              {profile.exclude_keywords.map((k) => (
                <Badge
                  key={k}
                  variant="outline"
                  className="border-red-500/25 text-red-400 bg-red-500/5 font-mono text-[10px] font-normal"
                >
                  {k}
                </Badge>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
