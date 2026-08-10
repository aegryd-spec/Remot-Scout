"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ActionBar } from "./action-bar";
import { LayoutDashboard, ListTree, SlidersHorizontal } from "lucide-react";
import { cn } from "@/lib/utils";

const MOBILE_NAV = [
  { href: "/", icon: LayoutDashboard, label: "Dashboard" },
  { href: "/pipeline", icon: ListTree, label: "Pipeline" },
  { href: "/setup", icon: SlidersHorizontal, label: "Setup" },
];

export function Topbar({ title, subtitle }: { title: string; subtitle?: string }) {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/85 backdrop-blur">
      <div className="flex h-16 items-center justify-between gap-4 px-4 md:px-6">
        <div className="min-w-0">
          <h1 className="font-heading text-base font-semibold tracking-tight truncate">
            {title}
          </h1>
          {subtitle && (
            <p className="text-xs text-muted-foreground font-mono truncate">{subtitle}</p>
          )}
        </div>
        <ActionBar />
      </div>
      <nav className="flex md:hidden items-center gap-1 px-3 pb-2">
        {MOBILE_NAV.map((item) => {
          const active = pathname === item.href;
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium cursor-pointer",
                active ? "bg-primary/12 text-primary" : "text-muted-foreground hover:text-foreground"
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </header>
  );
}
