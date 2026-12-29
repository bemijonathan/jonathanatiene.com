import Image from "next/image";
import type { Metadata } from "next";
import { websites } from "@/data/websites";

export const metadata: Metadata = {
  title: "Experience",
  description:
    "Teams I have built with, and what changed because of the work. From production AI systems today back to the full stack products that taught me how software survives real users.",
  alternates: { canonical: "/experience" },
};

export default function ExperiencePage() {
  return (
    <section className="subpage" id="page-experience" aria-label="Work experience">
      <div className="wrap">
        <div className="page-head">
          <h1 tabIndex={-1}>Experience</h1>
          <p className="page-intro">
            Teams I have built with, and what changed because of the work. From production AI
            systems today back to the full stack products that taught me how software survives real
            users.
          </p>
          <div className="cta-row-static">
            <a className="btn btn-dark" href="/resume.pdf">
              Download CV
            </a>
          </div>
        </div>
        <div className="exp-list">
          <article className="exp-row" id="hive-science" style={{ scrollMarginTop: 92 }}>
            <div className="exp-copy">
              <Image
                unoptimized
                width={542}
                height={113}
                className="exp-logo"
                src="/images/teams/hive-science.png"
                alt="Hive Science"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.hiveScience}>HiveScience AI</a>
              </h2>
              <p className="exp-role">Senior AI Engineer</p>
              <p className="exp-dates">Oct 2025 to Present</p>
              <p className="exp-story">
                I architected a patent-pending ML environment and the production agent harness
                around it, spanning context, memory, tools, structured outputs and recovery. The
                work is less about a clever prompt and more about a system a team can run every week
                and trust.
              </p>
              <p className="exp-outcome">
                Processing scaled from roughly 20 runs a month to more than 60 a week, helping
                revenue grow by over 100%.
              </p>
            </div>
            <div className="exp-panel panel-green" aria-hidden="true">
              <Image
                unoptimized
                width={542}
                height={113}
                src="/images/teams/hive-science.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row flip">
            <div className="exp-copy">
              <Image
                unoptimized
                width={256}
                height={256}
                className="exp-logo tall"
                src="/images/teams/trendmind.png"
                alt="TrendMind"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.trendMind}>TrendMind</a>
              </h2>
              <p className="exp-role">Co-founder and AI Engineer</p>
              <p className="exp-dates">Oct 2024 to Present</p>
              <p className="exp-story">
                I co-founded TrendMind and built its multi-agent content platform, with human
                approval, retrieval, analytics and model fine-tuning workflows. Features went from
                first implementation through deployment with me owning the path.
              </p>
              <p className="exp-outcome">Strategy planning time reduced by 25%.</p>
            </div>
            <div className="exp-panel panel-violet" aria-hidden="true">
              <Image
                unoptimized
                width={256}
                height={256}
                className="tall"
                src="/images/teams/trendmind.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row">
            <div className="exp-copy">
              <Image
                unoptimized
                width={2094}
                height={314}
                className="exp-logo"
                src="/images/teams/coderabbit.png"
                alt="CodeRabbit"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.codeRabbit}>CodeRabbit</a>
              </h2>
              <p className="exp-role">Senior Full Stack Engineer</p>
              <p className="exp-dates">Aug 2023 to Nov 2023</p>
              <p className="exp-story">
                At CodeRabbit I worked on the LLM layer behind code review: optimising prompt
                templates and context packing, migrating review configuration to YAML, and building
                Jira and Linear integrations.
              </p>
              <p className="exp-outcome">
                LLM cost cut by about 15% through prompt and context optimisation.
              </p>
            </div>
            <div className="exp-panel panel-amber" aria-hidden="true">
              <Image
                unoptimized
                width={2094}
                height={314}
                src="/images/teams/coderabbit.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row flip">
            <div className="exp-copy">
              <Image
                unoptimized
                width={1584}
                height={192}
                className="exp-logo"
                src="/images/teams/oaks-lab.png"
                alt="OAK&#x27;S LAB"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.oaksLab}>OAK&#x27;S LAB</a>
              </h2>
              <p className="exp-role">Senior Full Stack Engineer</p>
              <p className="exp-dates">Jul 2022 to Feb 2024</p>
              <p className="exp-story">
                I led large features across five startup projects at OAK&#x27;S LAB and
                re-architected the admin portal front-end and APIs. It was agency pace with product
                standards: ship, measure, then make it faster.
              </p>
              <p className="exp-outcome">
                Throughput improved by about 30% and error rates cut by about 20%.
              </p>
            </div>
            <div className="exp-panel panel-blue" aria-hidden="true">
              <Image
                unoptimized
                width={1584}
                height={192}
                src="/images/teams/oaks-lab.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row">
            <div className="exp-copy">
              <Image
                unoptimized
                width={1108}
                height={196}
                className="exp-logo"
                src="/images/teams/second-company.png"
                alt="Second Company"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.secondCompany}>Second Company</a>
              </h2>
              <p className="exp-role">Full Stack Engineer</p>
              <p className="exp-dates">Sep 2021 to Jun 2023</p>
              <p className="exp-story">
                I worked on <a href={websites.iGarage}>iGarage</a> in React Native, improving performance
                and building native modules, then refactored auth and notifications and built a
                multi-tenant dashboard system used across clients.
              </p>
              <p className="exp-outcome">
                Shipped: iGarage performance work, native modules, auth and notifications refactor,
                multi-tenant dashboard.
              </p>
            </div>
            <div className="exp-panel panel-rose" aria-hidden="true">
              <Image
                unoptimized
                width={1108}
                height={196}
                src="/images/teams/second-company.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row flip">
            <div className="exp-copy">
              <Image
                unoptimized
                width={493}
                height={150}
                className="exp-logo"
                src="/images/teams/swys.png"
                alt="Deposits, swys"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.deposits}>Deposits</a>
              </h2>
              <p className="exp-role">Full Stack Developer, Lab Head</p>
              <p className="exp-dates">Apr 2021 to Oct 2021</p>
              <p className="exp-story">
                As lab head at Deposits I built Renapay&#x27;s web app in Vue.js, rebuilt the
                invoicing system, and automated white-label deployments through a custom CI/CD
                pipeline so new brands could launch without manual release work.
              </p>
              <p className="exp-outcome">
                Shipped: Renapay web app, invoicing rebuild, white-label CI/CD.
              </p>
            </div>
            <div className="exp-panel panel-teal" aria-hidden="true">
              <Image
                unoptimized
                width={493}
                height={150}
                src="/images/teams/swys.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
          <article className="exp-row">
            <div className="exp-copy">
              <Image
                unoptimized
                width={1080}
                height={280}
                className="exp-logo"
                src="/images/teams/engage.png"
                alt="Engage"
                loading="lazy"
              />
              <h2 className="exp-company">
                <a href={websites.engage}>Engage</a>
              </h2>
              <p className="exp-role">Full Stack Developer</p>
              <p className="exp-dates">Mar 2021 to Apr 2022</p>
              <p className="exp-story">
                At Engage I built a drag-and-drop email template editor, shipped two-factor
                authentication and multi-role access, and improved the SDK utilities and
                observability that other developers built on.
              </p>
              <p className="exp-outcome">
                Shipped: email template editor, 2FA, multi-role access, SDK and observability
                improvements.
              </p>
            </div>
            <div className="exp-panel panel-sand" aria-hidden="true">
              <Image
                unoptimized
                width={1080}
                height={280}
                src="/images/teams/engage.png"
                alt=""
                loading="lazy"
              />
            </div>
          </article>
        </div>
        <div className="edu-block">
          <h2>Education</h2>
          <div className="edu-row">
            <div>
              <p className="edu-degree">MSc Artificial Intelligence</p>
              <p className="edu-school">De Montfort University</p>
              <p className="edu-note">
                Deep Learning, Machine Learning, Data Mining, Evolutionary Computing, Fuzzy Systems,
                NLP. Thesis on efficient brain-tumour segmentation using parameter sharing and
                pruning in RAAGR²-Net.
              </p>
            </div>
            <span className="edu-dates">Feb 2024 to Jun 2025</span>
          </div>
          <div className="edu-row">
            <div>
              <p className="edu-degree">BSc Human Anatomy / Neuroscience</p>
              <p className="edu-school">University of Port Harcourt</p>
              <p className="edu-note">
                Anatomy, biochemistry, neuroscience, research methods, histology. Project on neural
                pathway mapping and cognitive function analysis.
              </p>
            </div>
            <span className="edu-dates">Jan 2014 to Dec 2019</span>
          </div>
        </div>
      </div>
    </section>
  );
}
