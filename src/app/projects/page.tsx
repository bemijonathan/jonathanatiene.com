import Image from "next/image";
import type { Metadata } from "next";
import Link from "next/link";
import { ProjectLegacyHash } from "@/components/subpages/project-legacy-hash";
import { websites } from "@/data/websites";

export const metadata: Metadata = {
  title: "Projects",
  description:
    "I use projects to explore ideas outside proprietary commercial work: agentic systems and AI infrastructure, applied machine-learning research, and tools I want to exist.",
  alternates: { canonical: "/projects" },
};

export default function ProjectsPage() {
  return (
    <section className="subpage" id="page-projects" aria-label="Projects">
      <ProjectLegacyHash />
      <div className="wrap">
        <div className="page-head">
          <h1 tabIndex={-1}>Projects</h1>
          <p className="page-intro">
            I use projects to explore ideas outside proprietary commercial work: agentic systems and
            AI infrastructure, applied machine-learning research, and tools I want to exist.
          </p>
        </div>

        <div className="project-list">
          <article className="project-row" id="project-docket">
            <span
              id="docket-ai"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Product · 2026</p>
              <h2 className="project-title">Docket AI</h2>
              <p className="project-claim">
                A WhatsApp-native assistant that lets small businesses create branded, numbered
                invoices, quotes, receipts, agreements and delivery notes by sending a message.
              </p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    Small businesses sell on WhatsApp, but the paperwork, invoices, receipts and
                    agreements, still happens somewhere else, often by hand.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    The agent works inside a chat people already use: it asks for missing details
                    instead of guessing, turns messy messages into structured documents, and keeps
                    every document in a web workspace.
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <a href={websites.docket}>Visit Docket</a>
                <Link href="/writing/introducing-docket-ai-invoices-and-receipts-from-whatsapp">
                  Read the launch essay
                </Link>
              </div>
            </div>
            <div className="project-visual">
              <Image
                src="/images/docket/landing.webp"
                alt="Docket AI landing page: create invoices and receipts from WhatsApp"
                width="2000"
                height="1090"
                loading="lazy"
              />
            </div>
          </article>

          <article className="project-row flip" id="project-askhook">
            <span
              id="askhook"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Product · 2025</p>
              <h2 className="project-title">AskHook</h2>
              <p className="project-claim">
                A social-intelligence platform that analyses more than 500 short-form videos in
                minutes, distinguishes organic virality from paid promotion, and turns winning
                patterns into usable content decisions.
              </p>
              <p className="project-outcome">
                More than 500 short-form videos analysed in minutes.
              </p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    Trend data shows what moved, but rarely explains whether a pattern was earned,
                    bought, or repeatable.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    The agentic harness has to coordinate large-volume multimodal analysis, preserve
                    evidence, and reduce noisy observations into decisions a strategist can defend.
                  </dd>
                </div>
                <div>
                  <dt>What I learned</dt>
                  <dd>
                    At this scale, orchestration and recovery paths matter as much as analysis
                    quality. A useful agent needs to know what completed, what failed, and what
                    evidence supports each conclusion.
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <a href={websites.askHook}>Visit AskHook</a>
              </div>
            </div>
            <div className="project-visual film-hook" aria-hidden="true">
              <div className="project-panel">
                <div className="visual-card">
                  <table className="evidence-table">
                    <thead>
                      <tr>
                        <th scope="col">Signal</th>
                        <th scope="col">Organic</th>
                        <th scope="col">Paid</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td>Saves and shares</td>
                        <td className="verdict">Strong</td>
                        <td>Weak</td>
                      </tr>
                      <tr>
                        <td>Comments</td>
                        <td className="verdict">Specific</td>
                        <td>Generic</td>
                      </tr>
                      <tr>
                        <td>Promotion markers</td>
                        <td className="verdict">Absent</td>
                        <td>Present</td>
                      </tr>
                      <tr>
                        <td>Pattern repeats</td>
                        <td className="verdict">Yes</td>
                        <td>No</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </article>

          <article className="project-row" id="project-axon">
            <span
              id="neurochecklists"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Product · 2025</p>
              <h2 className="project-title">Axon · Neurochecklists</h2>
              <p className="project-claim">
                An evidence-grounded neurology agent that searches and reranks more than 70,000
                clinical checklist records to return structured, cited answers in under 2.5 seconds.
              </p>
              <p className="project-outcome">
                More than 70,000 clinical records, structured cited answers in under 2.5 seconds.
              </p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    Clinicians and researchers need precise answers from a large specialist corpus
                    without losing provenance, privacy, or time.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    This is retrieval under real constraints: relevance is not enough unless the
                    answer is fast, traceable to evidence, and shaped for a high-stakes workflow.
                  </dd>
                </div>
                <div>
                  <dt>What I learned</dt>
                  <dd>
                    Good RAG depends on the representation and reranking strategy around the vector
                    store, not simply the choice of embedding model.
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <a href={websites.neurochecklists}>Visit Neurochecklists</a>
                <a href="https://theneurologylounge.com/2026/08/03/introducing-axon-the-future-of-ai-powered-neurology-search-and-conversation/">
                  Read the Axon announcement
                </a>
                <Link href="/writing/what-should-we-embed-rethinking-representation-in-rag">
                  Read the retrieval essay
                </Link>
              </div>
            </div>
            <div className="project-visual film-axon" aria-hidden="true">
              <div className="project-panel">
                <div className="visual-card">
                  <p className="answer-q">What does the evidence say?</p>
                  <p className="answer-text">
                    A structured answer assembled from the highest ranked records, with every claim
                    tied to its source.<sup> [1] [2] [3]</sup>
                  </p>
                  <div className="cite-row">
                    <span className="cite-chip">[1] Checklist record</span>
                    <span className="cite-chip">[2] Checklist record</span>
                    <span className="cite-chip">[3] Checklist record</span>
                  </div>
                </div>
              </div>
            </div>
          </article>

          <article className="project-row flip" id="project-trendmind">
            <span
              id="trendmind"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Product · 2024</p>
              <h2 className="project-title">TrendMind</h2>
              <p className="project-claim">
                An AI-assisted personal-branding platform exploring how intelligent systems can
                behave like a persistent content strategist.
              </p>
              <p className="project-outcome">Strategy planning time reduced by 25%.</p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    Consistent, adaptive content across platforms is expensive to produce and hard
                    to keep on-brand.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    It is an applied experiment in agentic workflows, content intelligence and
                    platform adaptation: one product touching every part of production AI I care
                    about.
                  </dd>
                </div>
                <div>
                  <dt>What I learned</dt>
                  <dd>
                    The harness around a model, retrieval, memory, feedback and approvals, matters
                    more than the model itself when reliability is the goal.
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <a href={websites.trendMind}>Visit TrendMind</a>
                <Link href="/experience">See the experience</Link>
              </div>
            </div>
            <div className="project-visual">
              <Image
                src="/images/projects/trendmind.webp"
                alt="TrendMind dashboard showing content strategies and upcoming content"
                width="1200"
                height="880"
                loading="lazy"
              />
            </div>
          </article>

          <article className="project-row" id="project-code-critique">
            <span
              id="code-critique"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Open Source · 1 April 2023</p>
              <h2 className="project-title">Code-critique</h2>
              <p className="project-claim">
                An AI-powered CLI that reviews code inside your project before a pull request is
                opened.
              </p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    PR review latency and context-loss make expensive humans re-explain the same
                    issues on every branch.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    The interesting problem is not the review itself. It is compressing project
                    context into something a model can act on without hallucinating.
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <a href="https://github.com/bemijonathan/code-critique-ai">View on GitHub</a>
              </div>
            </div>
            <div className="project-visual contain">
              <Image
                src="/images/projects/code-critique.webp"
                alt="Code Critique logo with the line Faster Code Reviews"
                width="908"
                height="904"
                loading="lazy"
              />
            </div>
          </article>

          <article className="project-row flip" id="project-raagr">
            <span
              id="brain-tumour-segmentation"
              aria-hidden="true"
              style={{ position: "absolute", scrollMarginTop: 92 }}
            />
            <div className="project-copy">
              <p className="project-meta">Research · 2025</p>
              <h2 className="project-title">Efficient Brain Tumour Segmentation (RAAGR²-Net)</h2>
              <p className="project-claim">
                MSc research on reducing model complexity in brain tumour segmentation through
                parameter sharing and pruning, preserving segmentation quality while cutting
                computational cost.
              </p>
              <dl className="project-details">
                <div>
                  <dt>The problem</dt>
                  <dd>
                    State-of-the-art segmentation models are too heavy to deploy at the point of
                    care.
                  </dd>
                </div>
                <div>
                  <dt>Why it is interesting</dt>
                  <dd>
                    A concrete case of the efficiency question I keep coming back to: how much can
                    you take away from a model before its behaviour meaningfully degrades?
                  </dd>
                </div>
              </dl>
              <div className="project-links">
                <Link href="/research">Explore the research</Link>
                <Link href="/writing/ai-model-pruning-optimization">Read the pruning note</Link>
              </div>
            </div>
            <div className="project-visual raagr-panel" aria-hidden="true">
              <div className="project-panel">
                <div className="raagr-card">
                  <h3>RAAGR²-Net</h3>
                  <ul className="raagr-steps">
                    <li>
                      <span>Parameter sharing</span>
                      <span>Smaller model</span>
                    </li>
                    <li>
                      <span>Pruning</span>
                      <span>Lower cost</span>
                    </li>
                    <li>
                      <span>Segmentation quality</span>
                      <span>Preserved</span>
                    </li>
                    <li>
                      <span>Deployment</span>
                      <span>Point of care</span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </article>
        </div>

        <div className="project-group">
          <h2>Also</h2>
          <ul className="compact-list">
            <li className="compact-row" id="techcify">
              <h3>
                <a href="https://techcify.com">Techcify</a>
              </h3>
              <p>
                Personalized practice exams and AI-powered learning tools for AWS certifications,
                with a reported 95% first-attempt pass rate.
              </p>
              <span className="compact-meta">Product · 15 July 2023</span>
            </li>
            <li className="compact-row" id="vaspera">
              <h3>
                <a href="https://github.com/glitzsoftware/vaspera">Vaspera</a>
              </h3>
              <p>
                Predictive modelling and analytics platform designed to combat Antimicrobial
                Resistance (AMR) by improving prediction of resistance patterns.
              </p>
              <span className="compact-meta">Product · 2023</span>
            </li>
            <li className="compact-row" id="sayonate">
              <h3>
                <a href="https://sayonate.com">Sayonate</a>
              </h3>
              <p>
                A reimagination of API documentation: AI-assisted, readable, and generated from
                code.
              </p>
              <span className="compact-meta">Product · 2023</span>
            </li>
            <li className="compact-row" id="synthflow">
              <h3>SynthFlow</h3>
              <p>
                Synthetic Data for LLMs and Agentic Systems. Co-authored exploration of synthetic
                data pipelines for training and evaluating LLMs and agentic systems.
              </p>
              <span className="compact-meta">Research · 2025</span>
            </li>
          </ul>
        </div>

        <div className="project-group">
          <h2>Archive</h2>
          <p className="section-intro">
            Commercial work from earlier in my career. Included for context, not currency.
          </p>
          <ul className="archive-list">
            <li className="archive-row" id="coderabbit">
              <h3>
                <a href={websites.codeRabbit}>CodeRabbit</a>
              </h3>
              <p>
                AI-driven contextual code review for engineering teams, built as senior full-stack
                engineer at the company.
              </p>
              <span className="archive-year">2023</span>
            </li>
            <li className="archive-row" id="cravekitchens">
              <h3>
                <a href="https://www.oakslab.com/case-studies/crave">CraveKitchens</a>
              </h3>
              <p>
                A multi-tenant platform for ordering one meal from several kitchens: white-label
                restaurant retail systems.
              </p>
              <span className="archive-year">2023</span>
            </li>
            <li className="archive-row" id="karus-ai">
              <h3>
                <a href={websites.karus}>Karus AI</a>
              </h3>
              <p>
                AI-driven risk-analytics platform for auto finance.{" "}
                <a href="https://www.oakslab.com/case-studies/karus">Read the case study</a>
              </p>
              <span className="archive-year">2022</span>
            </li>
            <li className="archive-row" id="igarage">
              <h3>
                <a href={websites.iGarage}>iGarage</a>
              </h3>
              <p>
                A mobility platform connecting car-owners, garages, and commercial partners.{" "}
                <a href="https://apps.apple.com/gb/app/igarage-car-passport/id1117766263">
                  View on the App Store
                </a>
              </p>
              <span className="archive-year">2022</span>
            </li>
            <li className="archive-row" id="talenton">
              <h3>
                <a href="https://talenton.nu/">TalentOn</a>
              </h3>
              <p>A digital platform for on-the-job training.</p>
              <span className="archive-year">2022</span>
            </li>
            <li className="archive-row" id="alphacruise">
              <h3>
                <a href="https://alphacruisetravels.com">AlphaCruise</a>
              </h3>
              <p>A travel-agency platform for booking and managing travel in Nigeria.</p>
              <span className="archive-year">2022</span>
            </li>
          </ul>
        </div>
      </div>
    </section>
  );
}
