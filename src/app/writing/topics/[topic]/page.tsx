import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getAllArticles, getArticlesByTopic, getTopicMap, topicToSlug } from "@/lib/content";
import { WritingArchive } from "@/components/writing-archive";
import { site } from "@/lib/site";
import { breadcrumbJsonLd, jsonLdString } from "@/lib/seo";

export async function generateStaticParams() {
  const all = await getAllArticles();
  const topics = new Set<string>();
  for (const a of all) for (const t of a.topics) topics.add(t);
  return [...topics].map((t) => ({ topic: topicToSlug(t) }));
}

export async function generateMetadata({
  params,
}: PageProps<"/writing/topics/[topic]">): Promise<Metadata> {
  const { topic: topicSlug } = await params;
  const map = await getTopicMap();
  const topic = map.get(topicSlug);
  if (!topic) return {};

  const title = `${topic} — Writing`;
  const description = `Essays and notes on ${topic.toLowerCase()} by ${site.name}.`;

  return {
    title,
    description,
    alternates: { canonical: `/writing/topics/${topicSlug}` },
    openGraph: {
      type: "website",
      title,
      description,
      url: `${site.url}/writing/topics/${topicSlug}`,
    },
  };
}

export default async function TopicPage({ params }: PageProps<"/writing/topics/[topic]">) {
  const { topic: topicSlug } = await params;
  const map = await getTopicMap();
  const topic = map.get(topicSlug);
  if (!topic) notFound();

  const articles = await getArticlesByTopic(topic);

  const summaries = articles.map(
    ({ slug, title, description, date, topics, featured, readingTimeMinutes, question }) => ({
      slug,
      title,
      description,
      date,
      topics,
      featured,
      readingTimeMinutes,
      question,
    }),
  );

  return (
    <>
      <WritingArchive articles={summaries} title={topic} />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: jsonLdString(
            breadcrumbJsonLd([
              { name: "Home", path: "/" },
              { name: "Writing", path: "/writing" },
              { name: topic, path: `/writing/topics/${topicSlug}` },
            ]),
          ),
        }}
      />
    </>
  );
}
