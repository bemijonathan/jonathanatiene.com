"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

type Props = {
  title: string;
  description: string;
  slug: string;
  readingTimeMinutes: number;
  text?: string;
  articleBodyId?: string;
  linkedTitle?: boolean;
};

type Section = { title: string; text: string };

function getSections({ title, description, text, articleBodyId }: Props): Section[] {
  const sections = [{ title: "Introduction", text: title + ". " + description + " " }];
  const body = articleBodyId && document.getElementById(articleBodyId);
  if (body) {
    for (const node of Array.from(body.children)) {
      if (node.hasAttribute("data-pull") || node.tagName === "PRE") continue;
      const content =
        node.tagName === "FIGURE"
          ? node.querySelector("figcaption")?.textContent
          : node.textContent;
      if (!content) continue;
      const clean = content.replace(/\s+/g, " ").trim();
      if (/^H[234]$/.test(node.tagName)) sections.push({ title: clean, text: clean + ". " });
      else sections[sections.length - 1].text += clean + " ";
    }
  } else {
    const source = (text ?? "")
      .replace(/```[\s\S]*?```/g, "")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
      .replace(/<Figure\b[\s\S]*?\/>/g, "");
    for (const line of source.split(/\r?\n/)) {
      const heading = /^#{2,4}\s+(.+)$/.exec(line);
      const clean = (heading?.[1] ?? line)
        .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
        .replace(/[*_`]/g, "")
        .trim();
      if (heading) sections.push({ title: clean, text: clean + ". " });
      else sections[sections.length - 1].text += clean + " ";
    }
  }
  return sections;
}

export function ListenStrip(props: Props) {
  const [status, setStatus] = useState<"idle" | "playing" | "paused" | "error">("idle");
  const [section, setSection] = useState("");
  const [progress, setProgress] = useState(0);
  const generation = useRef(0);
  const playing = useRef(false);
  const supported =
    typeof window !== "undefined" &&
    "speechSynthesis" in window &&
    "SpeechSynthesisUtterance" in window;
  const [available, setAvailable] = useState(true);

  useEffect(() => {
    const cancel = () => {
      generation.current++;
      if (playing.current) window.speechSynthesis.cancel();
      playing.current = false;
    };
    window.addEventListener("pagehide", cancel);
    return () => {
      cancel();
      window.removeEventListener("pagehide", cancel);
    };
  }, []);

  function stop() {
    generation.current++;
    playing.current = false;
    window.speechSynthesis.cancel();
    setStatus("idle");
    setProgress(0);
  }

  function toggle() {
    if (!supported) {
      setAvailable(false);
      return;
    }
    if (status === "playing") {
      window.speechSynthesis.pause();
      setStatus("paused");
      return;
    }
    if (status === "paused") {
      window.speechSynthesis.resume();
      setStatus("playing");
      return;
    }

    const sections = getSections(props);
    const chunks = sections.flatMap((entry, index) => {
      const sentences = entry.text.match(/[^.!?]+[.!?]+["”)]?\s*|[^.!?]+$/g) ?? [entry.text];
      const pieces: string[] = [];
      let buffer = "";
      for (const sentence of sentences) {
        if ((buffer + sentence).length > 220 && buffer) {
          pieces.push(buffer.trim());
          buffer = sentence;
        } else buffer += sentence;
      }
      if (buffer.trim()) pieces.push(buffer.trim());
      return pieces.map((text) => ({ index, text }));
    });
    const current = ++generation.current;
    window.speechSynthesis.cancel();
    playing.current = true;
    setStatus("playing");
    function speak(index: number) {
      if (generation.current !== current) return;
      if (index >= chunks.length) {
        playing.current = false;
        setStatus("idle");
        setProgress(0);
        return;
      }
      const chunk = chunks[index];
      setProgress(Math.round((index / chunks.length) * 100));
      setSection(
        `Section ${chunk.index + 1} of ${sections.length}: ${sections[chunk.index].title}`,
      );
      const utterance = new SpeechSynthesisUtterance(chunk.text);
      const voices = window.speechSynthesis.getVoices();
      const voice =
        voices.find((item) => /^en[-_]GB/i.test(item.lang)) ??
        voices.find((item) => /^en/i.test(item.lang));
      if (voice) utterance.voice = voice;
      utterance.lang = voice?.lang ?? "en-GB";
      utterance.onend = () => speak(index + 1);
      utterance.onerror = () => {
        if (generation.current !== current) return;
        playing.current = false;
        setStatus("error");
        setProgress(0);
      };
      window.speechSynthesis.speak(utterance);
    }
    speak(0);
  }

  return (
    <div className="listen-strip">
      <button
        className="listen-btn"
        type="button"
        data-listen-btn
        disabled={!available}
        onClick={toggle}
        aria-label={
          status === "playing"
            ? "Pause listening"
            : status === "paused"
              ? "Resume listening"
              : `Listen to ${props.title}, read aloud in a generated voice`
        }
      >
        <span data-listen-icon aria-hidden="true">
          {status === "playing" ? "❚❚" : "▶"}
        </span>
      </button>
      <div className="listen-copy">
        <p className="listen-title">
          {props.linkedTitle ? (
            <>
              Listen to this essay: <Link href={`/writing/${props.slug}`}>{props.title}</Link>
            </>
          ) : (
            "Listen to this article"
          )}
        </p>
        <p className="listen-meta" data-listen-meta aria-live="polite">
          {!available || status === "error" ? (
            <>
              Read-aloud {available ? "could not start" : "is not available"} in this browser.{" "}
              <Link href={`/writing/${props.slug}`}>Read the article instead</Link>.
            </>
          ) : status === "playing" || status === "paused" ? (
            `${status === "paused" ? "Paused" : "Generated voice"} · ${section}`
          ) : (
            `Generated voice · ${props.readingTimeMinutes} min read`
          )}
        </p>
        <div className="listen-progress" aria-hidden="true">
          <i data-listen-bar style={{ width: `${progress}%` }} />
        </div>
      </div>
      <button
        className="listen-stop"
        type="button"
        data-listen-stop
        hidden={status !== "playing" && status !== "paused"}
        onClick={stop}
      >
        Stop
      </button>
    </div>
  );
}
