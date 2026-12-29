import { pageMetadata } from "@/lib/seo";
import { articleSummary, getAllArticles, getFeaturedArticles, getTopics } from "@/lib/content";
import { WritingArchive } from "@/components/writing-archive";

export const metadata = pageMetadata(
  "/writing",
  "Writing",
  "Essays, technical notes and ideas about intelligent systems, agents and the engineering behind them.",
);

const archiveTopics = ["Agentic Systems", "AI Engineering", "Research", "Career", "Human Behaviour", "Writing"];

export default async function WritingIndex() {
  const [all, [featured], topics] = await Promise.all([
    getAllArticles(),
    getFeaturedArticles(),
    getTopics(),
  ]);
  const articles = all
    .filter((article) => !article.draft)
    .map(articleSummary);
  return (
    <WritingArchive
      articles={articles}
      featured={featured}
      topics={[
        ...archiveTopics,
        ...topics.filter((topic) => topic !== "Career / Engineering" && !archiveTopics.includes(topic)),
      ]}
    />
  );
}
