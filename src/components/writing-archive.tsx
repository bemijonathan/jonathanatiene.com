"use client";

import { useState } from "react";
import Link from "next/link";
import type { Article } from "@/lib/content";
import { ListenStrip } from "@/components/writing/listen-strip";

export type ArchiveArticle = Pick<
  Article,
  | "slug"
  | "title"
  | "description"
  | "date"
  | "topics"
  | "featured"
  | "readingTimeMinutes"
  | "question"
>;

const dateFormat = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const intro =
  "Essays and research notes from a senior AI engineer and researcher: how agent systems should be built, evaluated and trusted, and what software becomes next.";

export function WritingArchive({
  articles,
  featured,
  title = "Writing",
  topics = [],
}: {
  articles: ArchiveArticle[];
  featured?: Article;
  title?: string;
  topics?: string[];
}) {
  const [query, setQuery] = useState("");
  const [topic, setTopic] = useState("All");
  const matches = articles.filter(
    (article) =>
      (topic === "All" ||
        article.topics.some(
          (value) => value === topic || (value === "Career / Engineering" && topic === "Career"),
        )) &&
      [article.title, article.description, article.question, ...article.topics]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );

  return (
    <section className="subpage" aria-label="All articles" id="page-writing">
      <div className="wrap">
        <div className="page-head">
          <h1 tabIndex={-1}>{title}</h1>
          <p className="page-intro">
            {title === "Writing" ? intro : `Essays and notes on ${title}.`}
          </p>
          <p className="page-count" id="articleCount" role="status">
            {matches.length === articles.length
              ? `${articles.length} articles`
              : `${matches.length} of ${articles.length} articles`}
          </p>
        </div>
        {featured && <ListenStrip {...featured} text={featured.content} linkedTitle />}
        <div className="filter-row" role="group" aria-label="Filter articles by topic">
          {["All", ...topics].map((item) => (
            <button
              className="chip"
              key={item}
              type="button"
              data-topic-filter={item}
              aria-pressed={item === topic}
              onClick={() => setTopic(item)}
            >
              {item}
            </button>
          ))}
          <label className="search-box">
            <span className="sr-only">Search articles</span>
            <input
              id="articleSearch"
              type="search"
              placeholder="Search articles"
              autoComplete="off"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </label>
        </div>
        <ul className="write-list" id="archiveList">
          {matches.map((article) => (
            <li key={article.slug} data-article-row data-topics={article.topics.join("|")}>
              <Link className="write-row" href={`/writing/${article.slug}`}>
                <span>
                  <h2 className="write-title">{article.title}</h2>
                  <p className="write-q">{article.description || article.question}</p>
                </span>
                <span className="archive-meta">
                  <time dateTime={article.date}>{dateFormat.format(new Date(article.date))}</time> ·{" "}
                  {article.readingTimeMinutes} min read
                  <br />
                  {article.topics.join(" · ")}
                </span>
              </Link>
            </li>
          ))}
        </ul>
        <p className="empty-note" id="archiveEmpty" hidden={matches.length !== 0}>
          No articles match that search. Try a different word or topic.
        </p>
      </div>
    </section>
  );
}
