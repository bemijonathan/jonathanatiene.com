"use client";

import { useEffect, useRef, useState } from "react";

const categories = ["All", "Work", "Research", "Life"] as const;
type Category = (typeof categories)[number];

const items = [
  { category: "Work", ratio: "wide", color: "sage", caption: "a moment from work." },
  { category: "Life", ratio: "tall", color: "amber", caption: "somewhere that stayed with you." },
  { category: "Research", ratio: "land", color: "indigo", caption: "research in progress." },
  {
    category: "Life",
    ratio: "port",
    color: "rose",
    caption: "a short clip from life off the clock.",
    video: true,
  },
  {
    category: "Work",
    ratio: "wide",
    color: "teal",
    caption: "a demo or walkthrough.",
    video: true,
  },
  {
    category: "Research",
    ratio: "square",
    color: "plum",
    caption: "notes, diagrams or experiments.",
  },
  { category: "Life", ratio: "land", color: "sand", caption: "people, places, ordinary days." },
  { category: "Work", ratio: "tall", color: "blue", caption: "building in public." },
  {
    category: "Research",
    ratio: "wide",
    color: "slate",
    caption: "a talk, test or prototype in motion.",
    video: true,
  },
];

export function MediaGallery() {
  const [category, setCategory] = useState<Category>("All");
  const [active, setActive] = useState<number | null>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const returnFocus = useRef<HTMLButtonElement>(null);
  const visible = items.filter((item) => category === "All" || item.category === category);
  const selected = active === null ? null : visible[active];
  const open = active !== null;

  useEffect(() => {
    if (!open) return;
    closeButton.current?.focus();
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setActive(null);
        returnFocus.current?.focus();
      } else if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        const direction = event.key === "ArrowRight" ? 1 : -1;
        setActive((index) =>
          index === null ? null : (index + direction + visible.length) % visible.length,
        );
      }
    };
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [open, visible.length]);

  function close() {
    setActive(null);
    returnFocus.current?.focus();
  }

  function step(direction: number) {
    setActive((index) =>
      index === null ? null : (index + direction + visible.length) % visible.length,
    );
  }

  return (
    <>
      <section className="subpage" id="page-media" aria-label="Life through my lens">
        <div className="wrap">
          <div className="page-head">
            <h1 tabIndex={-1}>Life through my lens</h1>
            <p className="page-intro">Work, research and the things I notice along the way.</p>
            <p className="page-count">
              Placeholder frames for now. Swap each one with your own photo or video, then replace
              the caption.
            </p>
          </div>
          <div className="filter-row" role="group" aria-label="Filter media">
            {categories.map((filter) => (
              <button
                key={filter}
                className="chip"
                type="button"
                data-media-filter={filter}
                aria-pressed={filter === category}
                onClick={() => setCategory(filter)}
              >
                {filter}
              </button>
            ))}
          </div>
          <div className="media-grid" id="mediaGrid">
            {items.map((item) => {
              const label = item.video ? "Video placeholder" : "Photo placeholder";
              const caption = "Add caption: " + item.caption;
              return (
                <figure
                  key={item.color}
                  className="media-item"
                  data-media-cat={item.category}
                  hidden={category !== "All" && item.category !== category}
                >
                  <button
                    className={`media-frame ratio-${item.ratio} ph-${item.color}`}
                    type="button"
                    data-lightbox=""
                    data-ph-class={`ph-${item.color}`}
                    data-ph-label={label}
                    data-ph-cat={item.category}
                    data-ph-cap={caption}
                    aria-label={`Open ${label.toLowerCase()}, ${item.category}`}
                    onClick={(event) => {
                      returnFocus.current = event.currentTarget;
                      setActive(visible.indexOf(item));
                    }}
                  >
                    <span>
                      {item.video && (
                        <span className="ph-play" aria-hidden="true">
                          ▶
                        </span>
                      )}
                      <span className="ph-label">{label}</span>
                      <span className="ph-cat">{item.category}</span>
                    </span>
                  </button>
                  <figcaption className="media-cap">{caption}</figcaption>
                </figure>
              );
            })}
          </div>
        </div>
      </section>
      <div
        className={`lightbox${open ? " open" : ""}`}
        id="lightbox"
        role="dialog"
        aria-modal="true"
        aria-label="Media preview"
        hidden={!open}
        onClick={(event) => {
          if (event.target === event.currentTarget) close();
        }}
      >
        <div className="lightbox-in">
          <div className={`lightbox-frame ph-${selected?.color ?? "sage"}`} id="lightboxFrame">
            <span>
              <span className="ph-label" id="lightboxLabel">
                {selected?.video ? "Video placeholder" : "Photo placeholder"}
              </span>
              <span className="ph-cat" id="lightboxCat">
                {selected?.category ?? "Work"}
              </span>
            </span>
          </div>
          <p className="lightbox-cap" id="lightboxCap">
            {selected ? "Add caption: " + selected.caption : "Add caption."}
          </p>
          <p className="lightbox-cap">
            Swap this placeholder with your photo or video when you are ready.
          </p>
          <div className="lightbox-actions">
            <button className="lb-btn" type="button" id="lightboxPrev" onClick={() => step(-1)}>
              Previous
            </button>
            <button className="lb-btn" type="button" id="lightboxNext" onClick={() => step(1)}>
              Next
            </button>
            <button
              className="lb-btn primary"
              type="button"
              id="lightboxClose"
              ref={closeButton}
              onClick={close}
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
