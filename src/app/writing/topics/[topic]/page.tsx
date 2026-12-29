import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { articleSummary, getArticlesByTopic, getTopicMap } from "@/lib/content";
import { WritingArchive } from "@/components/writing-archive";
import { site } from "@/lib/site";
import { breadcrumbJsonLd, jsonLdString, pageMetadata } from "@/lib/seo";

export async function generateStaticParams() {
  const topics = await getTopicMap();
  return Array.from(topics.keys(), (topic) => ({ topic }));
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

  return pageMetadata(`/writing/topics/${topicSlug}`, title, description);
}

export default async function TopicPage({ params }: PageProps<"/writing/topics/[topic]">) {
  const { topic: topicSlug } = await params;
  const map = await getTopicMap();
  const topic = map.get(topicSlug);
  if (!topic) notFound();

  const articles = await getArticlesByTopic(topic);

  return (
    <>
      <WritingArchive articles={articles.map(articleSummary)} title={topic} />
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
