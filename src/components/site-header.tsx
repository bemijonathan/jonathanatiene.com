"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { site } from "@/lib/site";
import { CommandBar } from "./command-bar";

const pages = ["Writing", "Projects", "Media", "Experience", "About"];

function Navigation({ mobile = false }: { mobile?: boolean }) {
  const current = usePathname().split("/")[1];
  return (
    <nav
      className={mobile ? "mobile-nav" : "topnav"}
      aria-label={mobile ? "Primary mobile" : "Primary"}
    >
      {pages.map((page) => {
        const slug = page.toLowerCase();
        return (
          <Link href={`/${slug}`} key={slug} aria-current={slug === current ? "page" : undefined}>
            {page}
          </Link>
        );
      })}
    </nav>
  );
}

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
    >
      <span className="to-dark">
        <span className="sr-only">Switch to dark mode</span>
        <svg aria-hidden="true" viewBox="0 0 24 24">
          <path d="M20.8 14.1A9 9 0 0 1 9.9 3.2a9 9 0 1 0 10.9 10.9Z" />
        </svg>
      </span>
      <span className="to-light">
        <span className="sr-only">Switch to light mode</span>
        <svg aria-hidden="true" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
        </svg>
      </span>
    </button>
  );
}

function RunPill() {
  const home = usePathname() === "/";
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const wrapper = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function dismiss(event: Event) {
      if (!wrapper.current?.contains(event.target as Node)) setOpen(false);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        wrapper.current?.querySelector("button")?.focus();
      }
    }
    document.addEventListener("pointerdown", dismiss);
    document.addEventListener("focusin", dismiss);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", dismiss);
      document.removeEventListener("focusin", dismiss);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);

  return (
    <div className="pill-wrap" ref={wrapper}>
      <button
        className="trace-pill"
        id="tracePill"
        aria-expanded={open}
        aria-controls="pillPanel"
        aria-label="Show current agent run"
        onClick={() => setOpen(!open)}
      >
        <span className="dotmatrix" id="dotMatrix" aria-hidden="true" />
        <span id="pillRun">run_001</span>
        <span className="pill-stage" id="pillStage">
          retrieve
        </span>
        <span className="pill-chev" aria-hidden="true">
          +
        </span>
      </button>
      <div
        className={`pill-panel${open ? " open" : ""}`}
        id="pillPanel"
        role="dialog"
        aria-label="Current agent run"
      >
        <h2>Current run</h2>
        <div className="run-id" id="pillRunId">
          run_001 · gpu(&quot;agentic&quot;)
        </div>
        <div className="pill-summary">
          <div className="ps-row">
            <span className="ps-k">cluster</span>
            <span className="ps-v" id="pillCluster">
              Agentic Systems
            </span>
          </div>
          <div className="ps-row">
            <span className="ps-k">status</span>
            <span className="ps-v" id="pillStatus">
              {home ? "running 🦥" : "ready"}
            </span>
          </div>
        </div>
        <div className="pill-foot">
          <button
            className="replay-btn"
            id="replayBtn"
            onClick={() => {
              if (!home) {
                setOpen(false);
                const key = wrapper.current?.dataset.cluster ?? "agentic";
                router.push(`/#gpu-${key}`);
              }
            }}
          >
            Replay run
          </button>
          <div className="pill-clock">
            <span id="pillMeta">gpu: agentic · spinning up</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function SiteHeader() {
  return (
    <header className="topbar" id="topbar">
      <div className="wrap topbar-in">
        <Link className="wordmark" href="/" aria-label="Jonathan Atiene, home">
          JA<span className="dot">.</span>
        </Link>
        <Navigation />
        <nav className="social-nav" aria-label="Social">
          <a href={site.social.github} aria-label="GitHub, bemijonathan">
            <span className="soc-full">GitHub</span>
            <span className="soc-short" aria-hidden="true">
              GH
            </span>
          </a>
          <a href={site.social.linkedin} aria-label="LinkedIn, Jonathan Atiene">
            <span className="soc-full">LinkedIn</span>
            <span className="soc-short" aria-hidden="true">
              in
            </span>
          </a>
        </nav>
        <ThemeToggle />
        <RunPill />
        <CommandBar />
      </div>
      <Navigation mobile />
    </header>
  );
}
