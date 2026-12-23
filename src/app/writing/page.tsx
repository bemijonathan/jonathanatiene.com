import type { Metadata } from "next";
import { getAllArticles, getFeaturedArticles, getTopics } from "@/lib/content";
import { WritingArchive } from "@/components/writing-archive";

export const metadata: Metadata = {
  title: "Writing",
  description:
    "Essays, technical notes and ideas about intelligent systems, agents and the engineering behind them.",
  alternates: { canonical: "/writing" },
};

export default async function WritingIndex() {
  const [all, [featured], topics] = await Promise.all([
    getAllArticles(),
    getFeaturedArticles(),
    getTopics(),
  ]);
  const articles = all
    .filter((article) => !article.draft)
    .map(({ slug, title, description, date, topics, featured, readingTimeMinutes, question }) => ({
      slug,
      title,
      description,
      date,
      topics,
      featured,
      readingTimeMinutes,
      question,
    }));
  return (
    <WritingArchive
      articles={articles}
      featured={featured}
      topics={[
        "Agentic Systems",
        "AI Engineering",
        "Research",
        "Career",
        "Human Behaviour",
        "Writing",
        ...topics.filter(
          (topic) =>
            ![
              "Agentic Systems",
              "AI Engineering",
              "Research",
              "Career",
              "Career / Engineering",
              "Human Behaviour",
              "Writing",
            ].includes(topic),
        ),
      ]}
    />
  );
}
