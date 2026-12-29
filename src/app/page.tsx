import Image from "next/image";
import Link from "next/link";
import { MachineRoom } from "@/components/machine-room";
import { ListenStrip } from "@/components/writing/listen-strip";
import { WritingRow } from "@/components/related-articles";
import { experience } from "@/data/experience";
import { getAllArticles } from "@/lib/content";
import { site } from "@/lib/site";
import { websites } from "@/data/websites";

export default async function HomePage() {
  const articles = (await getAllArticles()).filter((article) => !article.draft);
  // The four curated essays have a homepage question in MDX frontmatter.
  const picks = articles.filter(
    (article) => article.question && !article.archived,
  );
  const writing = [
    ...picks,
    ...articles.filter((article) => !article.question && !article.archived),
  ].slice(0, 4);
  const featured = writing.find((article) => article.featured) ?? writing[0];

  return (
    <div id="homeView">
      <Introduction />
      <MachineRoom />
      {featured && (
        <section
          className="page-section wrap"
          id="writing"
          aria-label="Writing"
        >
          <div className="section-head">
            <h2>Writing</h2>
          </div>
          <ListenStrip
            title={featured.title}
            slug={featured.slug}
            description={featured.description}
            readingTimeMinutes={featured.readingTimeMinutes}
            text={featured.content}
            linkedTitle
          />
          <ul className="write-list">
            {writing.map((article) => (
              <WritingRow key={article.slug} article={article} />
            ))}
          </ul>
          <Link className="view-all" href="/writing">
            View all {articles.length} articles
          </Link>
        </section>
      )}
      <SelectedSystems />
      <Expertise />
    </div>
  );
}

function Introduction() {
  const degrees = experience.filter((entry) => entry.type === "education").reverse();
  return (
    <>
      <section className="hero" aria-label="Introduction">
        <div className="wrap">
          <div className="hero-copy">
            <div className="name-row">
              <span className="name">Jonathan Atiene</span>
              <span className="swarm-status" aria-hidden="true">
                <span className="sloths">
                  <span>🦥</span>
                  <span>🦥</span>
                  <span>🦥</span>
                </span>
              </span>
            </div>

            <h1>
              {site.jobTitle}{" "}
              <span className="phil">
                building intelligent systems people can depend on.
              </span>
            </h1>

            <p className="hero-description">
              I study how AI systems reason, remember and act, then turn that
              research into production software. My work spans agents,
              retrieval, model training, inference and evaluation.
            </p>

            <ul className="education" aria-label="Education">
              {degrees.map((degree) => (
                <li key={degree.title}>
                  <span className="degree">
                    {degree.title}&nbsp;<span className="sep" aria-hidden="true">·</span>
                  </span>{" "}
                  <span className="school">{degree.company} ({degree.period.split(" – ").pop()})</span>
                </li>
              ))}
            </ul>

            <div className="cta-row">
              <span className="ant-guide" aria-hidden="true">
                <span className="ant-trail">
                  <i></i>
                  <i></i>
                  <i></i>
                </span>
                <span className="ant">🐜</span>
              </span>
              <a
                className="btn btn-dark"
                href={`mailto:${site.email}?subject=Consulting%20%2F%20speaking%20enquiry`}
              >
                Consulting &amp; speaking
              </a>
              <a className="btn btn-light" href="/resume.pdf">
                Download CV
              </a>
            </div>
          </div>
        </div>
      </section>

      <section
        className="shipped wrap"
        aria-label="Teams Jonathan has worked with"
      >
        <div className="lab">Teams I have worked with</div>
        <div className="shipped-row">
          <a href={websites.hiveScience}>
            <Image
              unoptimized
              className="logo-hive"
              src="/images/teams/hive-science.png"
              alt="Hive Science"
              width="542"
              height="113"
              loading="lazy"
            />
          </a>
          <a className="logo-lockup" href={websites.trendMind}>
            <Image
              unoptimized
              className="logo-trend"
              src="/images/teams/trendmind.png"
              alt="TrendMind"
              width="256"
              height="256"
              loading="lazy"
            />
            <span className="word" aria-hidden="true">
              TrendMind
            </span>
          </a>
          <a href={websites.codeRabbit}>
            <Image
              unoptimized
              className="logo-cr"
              src="/images/teams/coderabbit.png"
              alt="CodeRabbit"
              width="2094"
              height="314"
              loading="lazy"
            />
          </a>
          <a href={websites.oaksLab}>
            <Image
              unoptimized
              className="logo-oaks"
              src="/images/teams/oaks-lab.png"
              alt="OAK'S LAB"
              width="1584"
              height="192"
              loading="lazy"
            />
          </a>
          <a href={websites.secondCompany}>
            <Image
              unoptimized
              className="logo-second"
              src="/images/teams/second-company.png"
              alt="Second Company"
              width="1108"
              height="196"
              loading="lazy"
            />
          </a>
          <a href={websites.deposits}>
            <Image
              unoptimized
              className="logo-swys"
              src="/images/teams/swys.png"
              alt="Deposits, swys"
              width="493"
              height="150"
              loading="lazy"
            />
          </a>
          <a href={websites.engage}>
            <Image
              unoptimized
              className="logo-engage"
              src="/images/teams/engage.png"
              alt="Engage"
              width="1080"
              height="280"
              loading="lazy"
            />
          </a>
        </div>
      </section>
    </>
  );
}

function SelectedSystems() {
  return (
    <section
      className="page-section wrap"
      id="systems"
      aria-label="Selected systems"
    >
      <div className="section-head">
        <h2>Selected systems</h2>
      </div>

      <div className="sys-grid">
        <a className="sys-card" href={websites.docket}>
          <div className="film film-docket" aria-hidden="true">
            <div className="chat">
              <div className="bubble">
                Invoice Amara £450 for the branding work, due Friday
              </div>
              <div className="bubble small">Done, branded invoice sent ✓</div>
            </div>
            <div className="invoice">
              <div className="inv-h">INV-0001</div>
              <i style={{ width: "88%" }}></i>
              <i style={{ width: "64%" }}></i>
              <i style={{ width: "76%" }}></i>
              <div className="inv-total">£450.00</div>
            </div>
          </div>
          <div className="sys-body">
            <div className="sys-role">Product · 2026</div>
            <h3>Docket AI</h3>
            <p className="sys-claim">
              Business documents from a WhatsApp message.
            </p>
            <p className="sys-copy">
              Small businesses sell on WhatsApp, but invoices, receipts and
              agreements still happen somewhere else, often by hand. Docket
              turns a plain message into a branded, numbered document, asking
              for missing details instead of guessing.
            </p>
            <p className="sys-outcome">
              Invoices, quotes, receipts, agreements and delivery notes from one
              message.
            </p>
            <span className="sys-link">Visit docketbusiness.com</span>
          </div>
        </a>

        <a className="sys-card" href={websites.hiveScience}>
          <div className="film film-hive" aria-hidden="true">
            <div className="visual-card">
              <div className="visual-head">
                <span>Agent run</span>
                <span className="visual-status">Completed</span>
              </div>
              <ul className="run-steps">
                <li>
                  <span>Load context and memory</span>
                  <span className="step-status">✓ Done</span>
                </li>
                <li>
                  <span>Plan and call tools</span>
                  <span className="step-status">✓ Done</span>
                </li>
                <li>
                  <span>Validate structured output</span>
                  <span className="step-status">✓ Passed</span>
                </li>
                <li>
                  <span>Recover from a failed step</span>
                  <span className="step-status">✓ Recovered</span>
                </li>
              </ul>
            </div>
          </div>
          <div className="sys-body">
            <div className="sys-role">Employer work · Current</div>
            <h3>HiveScience AI</h3>
            <p className="sys-claim">
              Audience intelligence at enterprise scale.
            </p>
            <p className="sys-copy">
              A patent-pending ML environment for Fortune 500 teams. I build the
              production agent system around the model: context, memory, tool
              orchestration, structured outputs, validation and failure
              recovery.
            </p>
            <p className="sys-outcome">
              Processing scaled from roughly 20 runs a month to more than 60 a
              week, helping revenue grow by over 100%.
            </p>
            <span className="sys-link">Visit Hive Science</span>
          </div>
        </a>

        <a className="sys-card" href={websites.neurochecklists}>
          <div className="film film-axon" aria-hidden="true">
            <div className="visual-card">
              <p className="answer-q">What does the evidence say?</p>
              <p className="answer-text">
                A structured answer assembled from the highest ranked records,
                with every claim tied to its source.<sup> [1] [2] [3]</sup>
              </p>
              <div className="cite-row">
                <span className="cite-chip">[1] Checklist record</span>
                <span className="cite-chip">[2] Checklist record</span>
                <span className="cite-chip">[3] Checklist record</span>
              </div>
            </div>
          </div>
          <div className="sys-body">
            <div className="sys-role">Product · 2025</div>
            <h3>Axon · NeuroChecklists</h3>
            <p className="sys-claim">
              Evidence-grounded answers for neurology.
            </p>
            <p className="sys-copy">
              Clinicians need precise answers from a large specialist corpus
              without losing provenance. Axon searches and reranks more than
              70,000 clinical checklist records and returns structured, cited
              answers.
            </p>
            <p className="sys-outcome">
              More than 70,000 clinical records searched, with structured cited
              answers in under 2.5 seconds.
            </p>
            <span className="sys-link">Visit Neurochecklists</span>
          </div>
        </a>

        <a className="sys-card" href={websites.askHook}>
          <div className="film film-hook" aria-hidden="true">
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
          <div className="sys-body">
            <div className="sys-role">Product · 2025</div>
            <h3>AskHook</h3>
            <p className="sys-claim">
              Social intelligence from short-form video.
            </p>
            <p className="sys-copy">
              Trend data shows what moved, not whether a pattern was earned,
              bought or repeatable. AskHook analyses more than 500 short-form
              videos in minutes, separates organic virality from paid promotion,
              and turns the patterns into content decisions a strategist can
              defend.
            </p>
            <p className="sys-outcome">
              More than 500 short-form videos analysed in minutes.
            </p>
            <span className="sys-link">Visit AskHook</span>
          </div>
        </a>
      </div>
      <div className="systems-more">
        <Link className="view-all" href="/projects">
          View all projects
        </Link>
      </div>
    </section>
  );
}

function Expertise() {
  return (
    <>
      <section
        className="page-section wrap"
        id="depth"
        aria-label="Deep technical skills"
      >
        <div className="section-head">
          <h2>Depth behind the systems</h2>
        </div>
        <p className="section-intro">
          The machine room shows the shape of the work. This is the technical
          depth underneath it, from agent architecture and retrieval to model
          efficiency and the platforms that keep systems running.
        </p>
        <div className="depth-grid">
          <article className="depth-item">
            <h3>LLM and agent architecture</h3>
            <p>
              Production agent harnesses, multi-agent workflows, LangGraph state
              graphs, tool orchestration, Pydantic-validated structured outputs,
              context windows, long-term memory, human approval gates and
              failure recovery.
            </p>
            <div className="depth-links">
              <a href="#machine-room" data-cluster-link="agentic">
                Open Agentic Systems
              </a>
              <Link href="/writing/how-i-do-agentic-coding-in-2026">
                Read the workflow
              </Link>
            </div>
          </article>
          <article className="depth-item">
            <h3>Retrieval and knowledge systems</h3>
            <p>
              RAG pipelines, vector retrieval with Qdrant, query and document
              representation, reranking, citation grounding and knowledge
              graphs, including retrieval across more than 70,000 clinical
              records.
            </p>
            <div className="depth-links">
              <Link href="/writing/what-should-we-embed-rethinking-representation-in-rag">
                What should we embed?
              </Link>
              <a href={websites.neurochecklists}>Visit Neurochecklists</a>
            </div>
          </article>
          <article className="depth-item">
            <h3>Language models and fine-tuning</h3>
            <p>
              Llama 3B fine-tuning with PyTorch, Hugging Face and Vertex AI;
              dataset preparation, synthetic-data pipelines, prompt and context
              optimisation, and open-model inference workflows.
            </p>
            <div className="depth-links">
              <a href="#machine-room" data-cluster-link="training">
                Open AI Training
              </a>
              <Link href="/writing/ship-your-own-ai-i-built-a-desktop-app-that-turns-any-dataset-into-a-fine-tuned-model">
                Ship your own AI
              </Link>
            </div>
          </article>
          <article className="depth-item">
            <h3>Deep learning and model efficiency</h3>
            <p>
              RAAGR²-Net brain-tumour segmentation, model pruning, weight
              sharing and parameter-efficiency research focused on reducing
              model size and deployment cost without losing useful performance.
            </p>
            <div className="depth-links">
              <Link href="/research">Explore the research</Link>
              <Link href="/projects#project-raagr">See RAAGR²-Net</Link>
            </div>
          </article>
          <article className="depth-item">
            <h3>Evaluation and reliability</h3>
            <p>
              Agent evaluation, red teaming, Langfuse tracing, schema
              validation, evidence checks, observability and recovery paths for
              long-running model and tool workflows.
            </p>
            <div className="depth-links">
              <a href="#machine-room" data-cluster-link="evaluation">
                Open Evaluation
              </a>
              <Link href="/writing/how-i-do-agentic-coding-in-2026">
                Verification in practice
              </Link>
            </div>
          </article>
          <article className="depth-item">
            <h3>AI platform engineering</h3>
            <p>
              Python, TypeScript, Node.js, PostgreSQL, AWS Glue, serverless AWS
              services, GCP, Docker, Terraform, CI/CD and scalable data and ML
              pipelines.
            </p>
            <div className="depth-links">
              <a href="#machine-room" data-cluster-link="pipelines">
                Open Data Pipelines
              </a>
              <Link href="/experience">See the experience</Link>
            </div>
          </article>
        </div>
      </section>

      <section
        className="page-section wrap"
        id="exploring"
        aria-label="Currently exploring"
      >
        <div className="section-head">
          <h2>Currently exploring</h2>
        </div>
        <ul className="explore-list">
          <li>
            <span className="explore-topic">Agentic memory</span>
            <p className="explore-q">
              What should an agent remember, and what should it forget?
            </p>
          </li>
          <li>
            <span className="explore-topic">Open-model fine-tuning</span>
            <p className="explore-q">
              How far can a small open model be pushed on task?
            </p>
          </li>
          <li>
            <span className="explore-topic">AI system reliability</span>
            <p className="explore-q">
              Where do agent systems actually fail in production?
            </p>
          </li>
          <li>
            <span className="explore-topic">Agent evaluation</span>
            <p className="explore-q">
              What evidence would make you trust an agent&rsquo;s output?
            </p>
          </li>
          <li>
            <span className="explore-topic">Context engineering</span>
            <p className="explore-q">
              What belongs in the window, and who decides?
            </p>
          </li>
        </ul>
        <section className="newsletter" aria-labelledby="newsletterTitle">
          <div className="newsletter-grid">
            <div>
              <h2 id="newsletterTitle">Essays in your inbox</h2>
              <p>
                Occasional writing about intelligent systems, agents and the
                engineering behind them.
              </p>
            </div>
            <div>
              <form
                className="newsletter-form"
                id="newsletterForm"
                action={`${site.social.substack}/api/v1/free`}
                method="post"
                target="_blank"
              >
                <label>
                  <span className="sr-only">Email address</span>
                  <input
                    type="email"
                    name="email"
                    placeholder="your@email.com"
                    autoComplete="email"
                    required
                  />
                </label>
                <button className="btn btn-dark" type="submit">
                  Subscribe
                </button>
              </form>
              <p
                className="newsletter-status"
                id="newsletterStatus"
                role="status"
                aria-live="polite"
              >
                Substack opens in a new tab to finish subscribing.
              </p>
            </div>
          </div>
        </section>
      </section>
    </>
  );
}
