import Link from "next/link";
import type { Article } from "@/lib/content";

const dateFormat = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});

export function WritingRow({
  article,
}: {
  article: Pick<Article, "slug" | "title" | "description" | "date" | "readingTimeMinutes"> & {
    question?: string;
  };
}) {
  return (
    <li>
      <Link className="write-row" href={`/writing/${article.slug}`}>
        <span>
          <h3 className="write-title">{article.title}</h3>
          <p className="write-q">{article.question ?? article.description}</p>
        </span>
        <span className="write-meta">
          <time dateTime={article.date}>{dateFormat.format(new Date(article.date))}</time> ·{" "}
          {article.readingTimeMinutes} min read
        </span>
      </Link>
    </li>
  );
}

export function RelatedArticles({ articles }: { articles: Article[] }) {
  if (!articles.length) return null;
  return (
    <section className="related" aria-label="More writing">
      <h2>More writing</h2>
      <ul className="write-list">
        {articles.map((article) => (
          <WritingRow key={article.slug} article={article} />
        ))}
      </ul>
    </section>
  );
}
