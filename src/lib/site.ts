export const site = {
  name: "Jonathan Atiene",
  jobTitle: "Senior AI Product Engineer",
  descriptor: "Senior AI product engineer building tools for customer research teams and small businesses.",
  tagline:
    "I architect and ship agent harnesses, RAG and reranking pipelines, context and memory systems, evaluation frameworks, structured outputs, tool orchestration and human-in-the-loop workflows. My work spans Llama fine-tuning and deep-learning research through to Python and TypeScript platforms on AWS.",
  metaDescription:
    "Jonathan Atiene is a senior AI product engineer in London. His work includes AI tools for customer research and Docket AI, which turns WhatsApp messages into invoices.",
  url: "https://jonathanatiene.com",
  locale: "en_GB",
  email: "bemijonathan@gmail.com",
  social: {
    github: "https://github.com/bemijonathan",
    x: "https://x.com/bemijonathan",
    linkedin: "https://www.linkedin.com/in/bemijonathan/",
    substack: "https://mixedcode.substack.com",
  },
  themes: [
    "AI Engineering",
    "Agentic Systems",
    "Memory",
    "AI & Language",
    "Research",
    "Career / Engineering",
    "Notes",
  ] as const,
} as const;

export type SiteConfig = typeof site;
