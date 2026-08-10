import { cn } from "@/lib/utils";

export function FilterChips({
  label,
  values,
  current,
  onPick,
}: {
  label: string;
  values: string[];
  current: string;
  onPick: (value: string) => void;
}) {
  return (
    <div className="space-y-1.5">
      <div className="text-[11px] font-mono uppercase tracking-wide text-muted-foreground">
        {label}
      </div>
      <div className="flex flex-wrap gap-1.5">
        <button
          onClick={() => onPick("")}
          className={cn(
            "rounded-full border px-2.5 py-1 text-xs font-mono cursor-pointer transition-colors",
            current === ""
              ? "bg-primary text-primary-foreground border-primary font-semibold"
              : "bg-secondary/50 text-muted-foreground border-border hover:text-foreground hover:border-foreground/30"
          )}
        >
          all
        </button>
        {values.map((v) => (
          <button
            key={v}
            onClick={() => onPick(v)}
            className={cn(
              "rounded-full border px-2.5 py-1 text-xs font-mono cursor-pointer transition-colors",
              current === v
                ? "bg-primary text-primary-foreground border-primary font-semibold"
                : "bg-secondary/50 text-muted-foreground border-border hover:text-foreground hover:border-foreground/30"
            )}
          >
            {v}
          </button>
        ))}
      </div>
    </div>
  );
}
