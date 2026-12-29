import type { Metadata } from "next";
import Link from "next/link";
import { websites } from "@/data/websites";

export const metadata: Metadata = {
  title: "Research",
  description:
    "My research sits between artificial intelligence, neuroscience and efficient machine-learning systems.",
  alternates: { canonical: "/research" },
};

export default function ResearchPage() {
  return (
    <section className="subpage" id="page-research" aria-label="Research">
      <div className="wrap">
        <div className="page-head">
          <h1 tabIndex={-1}>Research</h1>
          <p className="page-intro">
            My research sits between artificial intelligence, neuroscience and efficient
            machine-learning systems.
          </p>
        </div>
        <div className="research-list">
          <article className="research-thread">
            <h2>Model efficiency</h2>
            <div>
              <p>
                How much can you take away from a model before its behaviour meaningfully degrades?
                My MSc thesis, Efficient Brain Tumour Segmentation with RAAGR²-Net, used parameter
                sharing and pruning to reduce model complexity while preserving segmentation
                quality. The same question runs through my work on pruning, fine-tuning and open
                models that can run closer to the user.
              </p>
              <div className="research-links">
                <Link href="/projects#project-raagr">See RAAGR²-Net</Link>
                <Link href="/writing/ai-model-pruning-optimization">Read the pruning note</Link>
                <Link href="/writing/ship-your-own-ai-i-built-a-desktop-app-that-turns-any-dataset-into-a-fine-tuned-model">
                  Local fine-tuning
                </Link>
              </div>
            </div>
          </article>
          <article className="research-thread">
            <h2>Retrieval representation</h2>
            <div>
              <p>
                Retrieval quality depends on what we choose to embed, not only on the embedding
                model. Axon searches and reranks more than 70,000 clinical checklist records for
                structured, cited answers. My current writing asks whether passages, propositions,
                context, metadata or synthetic questions make the better retrieval unit.
              </p>
              <div className="research-links">
                <Link href="/writing/what-should-we-embed-rethinking-representation-in-rag">
                  What should we embed?
                </Link>
                <a href={websites.neurochecklists}>Visit Neurochecklists</a>
              </div>
            </div>
          </article>
          <article className="research-thread">
            <h2>Agent evaluation and reliability</h2>
            <div>
              <p>
                What evidence would make you trust an agent’s output? I study the engineering around
                the model: context, memory, tools, structured outputs, tracing, evaluation, human
                approval and recovery. At HiveScience AI, that work scaled processing from roughly
                20 runs a month to more than 60 a week.
              </p>
              <div className="research-links">
                <Link href="/writing/how-i-do-agentic-coding-in-2026">Agentic coding workflow</Link>
                <Link href="/experience#hive-science">HiveScience experience</Link>
                <Link href="/#gpu-evaluation" data-cluster-link="evaluation">
                  Open Evaluation
                </Link>
              </div>
            </div>
          </article>
          <article className="research-thread">
            <h2>Currently exploring</h2>
            <div>
              <p>
                Agentic memory: what should an agent remember, and what should it forget? Open-model
                fine-tuning: how far can a small open model be pushed on task? AI system
                reliability: where do agent systems actually fail in production? Context
                engineering: what belongs in the window, and who decides?
              </p>
              <div className="research-links">
                <Link href="/writing">Read the writing</Link>
                <Link href="/projects">See the projects</Link>
              </div>
            </div>
          </article>
        </div>
      </div>
    </section>
  );
}
