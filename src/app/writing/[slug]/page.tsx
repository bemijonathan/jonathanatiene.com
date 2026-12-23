import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { MDXRemote } from "next-mdx-remote/rsc";
import { getAllArticles, getArticleBySlug, getRelatedArticles, topicToSlug } from "@/lib/content";
import { mdxComponents } from "@/components/mdx";
import { mdxOptions } from "@/lib/mdx-options";
import { articleJsonLd, breadcrumbJsonLd, jsonLdString } from "@/lib/seo";
import { site } from "@/lib/site";
import { extractToc } from "@/lib/toc";
import { TableOfContents } from "@/components/toc";
import { ListenStrip } from "@/components/writing/listen-strip";
import { RelatedArticles } from "@/components/related-articles";

export async function generateStaticParams() {
  const all = await getAllArticles();
  return all.map((a) => ({ slug: a.slug }));
}

export async function generateMetadata({
  params,
}: PageProps<"/writing/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const article = await getArticleBySlug(slug);
  if (!article) return {};

  const canonical = article.canonical ?? `/writing/${article.slug}`;
  const ogImage =
    article.image ??
    `/api/og?title=${encodeURIComponent(article.title)}&kicker=${encodeURIComponent(article.topics[0] ?? "Writing")}`;

  return {
    title: article.title,
    description: article.description,
    alternates: { canonical },
    openGraph: {
      type: "article",
      title: article.title,
      description: article.description,
      url: `${site.url}/writing/${article.slug}`,
      publishedTime: article.date,
      modifiedTime: article.updated ?? article.date,
      authors: [site.name],
      tags: article.topics,
      images: [{ url: ogImage, width: 1200, height: 630, alt: article.title }],
    },
    twitter: {
      card: "summary_large_image",
      title: article.title,
      description: article.description,
      images: [ogImage],
    },
  };
}

export default async function ArticlePage({ params }: PageProps<"/writing/[slug]">) {
  const { slug } = await params;
  const article = await getArticleBySlug(slug);
  if (!article) notFound();

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString("en-GB", {
      timeZone: "UTC",
      day: "numeric",
      month: "long",
      year: "numeric",
    });
  const publishedDate = formatDate(article.date);
  const wasUpdated = !!article.updated && article.updated !== article.date;
  const updatedDate = wasUpdated ? formatDate(article.updated!) : null;

  const toc = extractToc(article.content);
  const related = await getRelatedArticles(article.slug, 3);

  return (
    <article className="article-shell">
      <div className="article-top">
        <Link className="text-link" href="/writing">
          Back to Writing
        </Link>
        {article.originalUrl && (
          <a className="text-link" href={article.originalUrl}>
            Original article
          </a>
        )}
      </div>
      <header className="article-head">
        {article.topics[0] && (
          <Link
            className="article-category"
            href={`/writing/topics/${topicToSlug(article.topics[0])}`}
          >
            {article.topics[0]}
          </Link>
        )}
        <h1 className="article-title" tabIndex={-1}>
          {article.title}
        </h1>
        <p className="article-subtitle">{article.description}</p>
        <div className="byline">
          <span className="avatar" aria-hidden="true">
            JA
          </span>
          <span>
            <span className="byline-name">{site.name}</span>
            <span className="byline-meta">
              <time dateTime={article.date}>{publishedDate}</time>
              {wasUpdated && (
                <>
                  {" "}
                  · Updated <time dateTime={article.updated}>{updatedDate}</time>
                </>
              )}
              {" · "}
              {article.readingTimeMinutes} min read
            </span>
          </span>
        </div>
        <ListenStrip
          title={article.title}
          slug={article.slug}
          description={article.description}
          readingTimeMinutes={article.readingTimeMinutes}
          articleBodyId="sec-introduction"
        />
      </header>
      <div className="article-grid">
        <TableOfContents headings={toc} />
        <div className="article-main">
          <TableOfContents headings={toc} mobile />
          <div className="article-body" id="sec-introduction">
            <MDXRemote
              source={article.content}
              components={mdxComponents}
              options={{ mdxOptions }}
            />
          </div>
          <div className="article-end">
            {article.topics.length > 0 && (
              <ul className="tag-row" aria-label="Topics">
                {article.topics.map((topic) => (
                  <li key={topic}>
                    <Link href={`/writing/topics/${topicToSlug(topic)}`}>{topic}</Link>
                  </li>
                ))}
              </ul>
            )}
            {article.originalUrl && (
              <div className="original-block">
                <p>Originally published on {new URL(article.originalUrl).hostname}.</p>
                <a className="text-link" href={article.originalUrl}>
                  Read the original article
                </a>
              </div>
            )}
            <p>
              <Link className="text-link" href="/writing">
                Back to Writing
              </Link>
            </p>
          </div>
          <RelatedArticles articles={related} />
        </div>
      </div>

      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: jsonLdString(articleJsonLd(article)) }}
      />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: jsonLdString(
            breadcrumbJsonLd([
              { name: "Home", path: "/" },
              { name: "Writing", path: "/writing" },
              { name: article.title, path: `/writing/${article.slug}` },
            ]),
          ),
        }}
      />
    </article>
  );
}
