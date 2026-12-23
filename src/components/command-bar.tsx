"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { site } from "@/lib/site";

import { clusters } from "./machine/clusters";

type Action = { label: string; hint: string; href: string; cluster?: string };

const actions: Action[] = [
  ...clusters.map(({ key: cluster, label: name }) => ({
    label: `Spin up the ${name} GPU`,
    hint: `gpu("${cluster}")`,
    href: `/#gpu-${cluster}`,
    cluster,
  })),
  { label: "Download CV", hint: "resume.pdf", href: "/resume.pdf" },
  { label: "Email Jonathan", hint: "mailto", href: `mailto:${site.email}` },
  { label: "Selected systems", hint: "#systems", href: "/#systems" },
  ...[
    "Projects",
    "Writing",
    "Research",
    "Press and contact",
    "Media",
    "Experience",
    "About",
    "Talks",
  ].map((label) => {
    const href = "/" + label.split(" ")[0].toLowerCase();
    return { label, hint: href, href };
  }),
  { label: "GitHub", hint: "@bemijonathan", href: site.social.github },
];

export function CommandBar() {
  const dialog = useRef<HTMLDialogElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const path = usePathname();
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);
  const matches = actions.filter(({ label, hint }) =>
    (label + " " + hint).toLowerCase().includes(query.trim().toLowerCase()),
  );

  function open() {
    setQuery("");
    setIndex(0);
    dialog.current?.showModal();
    input.current?.focus();
  }

  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (!(event.metaKey || event.ctrlKey) || event.key.toLowerCase() !== "k") return;
      event.preventDefault();
      if (dialog.current?.open) dialog.current.close();
      else open();
    }
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, []);

  function choose(action: Action) {
    dialog.current?.close();
    if (action.cluster && path === "/") {
      document.dispatchEvent(new CustomEvent("machine:run", { detail: action.cluster }));
    } else if (action.href.startsWith("/") && action.href !== "/resume.pdf") {
      router.push(action.href);
    } else {
      window.location.assign(action.href);
    }
  }

  return (
    <>
      <button className="kbd-btn" id="kbdBtn" aria-label="Open command bar" onClick={open}>
        ⌘K
      </button>
      <dialog
        className="palette-back"
        id="paletteBack"
        ref={dialog}
        aria-label="Command bar"
        onClick={(event) => {
          if (event.target === event.currentTarget) dialog.current?.close();
        }}
      >
        <div className="palette">
          <input
            id="paletteInput"
            ref={input}
            type="text"
            placeholder="Spin up a GPU…  (try “inference”, “training”, “cv”)"
            autoComplete="off"
            aria-label="Command search"
            role="combobox"
            aria-expanded="true"
            aria-controls="paletteList"
            aria-activedescendant={matches.length ? `command-${index}` : undefined}
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setIndex(0);
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter" && matches[index]) choose(matches[index]);
              if (matches.length && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
                event.preventDefault();
                const next = Math.max(
                  0,
                  Math.min(matches.length - 1, index + (event.key === "ArrowDown" ? 1 : -1)),
                );
                setIndex(next);
                document.getElementById(`command-${next}`)?.scrollIntoView({ block: "nearest" });
              }
            }}
          />
          <ul className="pal-list" id="paletteList" role="listbox" aria-label="Commands">
            {matches.map((action, i) => (
              <li key={action.href} role="option" id={`command-${i}`} aria-selected={i === index}>
                <button
                  type="button"
                  tabIndex={-1}
                  className={i === index ? "sel" : ""}
                  onMouseEnter={() => setIndex(i)}
                  onClick={() => choose(action)}
                >
                  {action.label}
                  <span className="pal-fn">{action.hint}</span>
                </button>
              </li>
            ))}
            {!matches.length && (
              <li role="option" aria-selected="false" aria-disabled="true">
                <button disabled>No GPU matches, try “training”</button>
              </li>
            )}
          </ul>
          <div className="pal-foot">
            <span>up / down navigate</span>
            <span>enter to run</span>
            <span>esc close</span>
          </div>
        </div>
      </dialog>
    </>
  );
}
