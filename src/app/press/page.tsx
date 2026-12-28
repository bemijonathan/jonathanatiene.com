import Image from "next/image";
import type { Metadata } from "next";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  title: "Press & contact",
  description:
    "Everything an organiser or journalist should need to prepare an event page or article, without needing to email me.",
  alternates: { canonical: "/press" },
};

export default function PressPage() {
  return (
    <section className="subpage" id="page-press" aria-label="Press and contact">
      <div className="wrap">
        <div className="press-hero">
          <div>
            <div className="page-head" style={{ marginBottom: 0 }}>
              <h1 tabIndex={-1}>Press &amp; contact</h1>
              <p className="page-intro">
                Everything an organiser or journalist should need to prepare an event page or
                article, without needing to email me.
              </p>
            </div>
            <div className="cta-row-static">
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
                href="mailto:bemijonathan@gmail.com?subject=Consulting%20%2F%20speaking%20enquiry"
              >
                Consulting &amp; speaking
              </a>
              <a className="btn btn-light" href="/resume.pdf">
                Download CV
              </a>
            </div>
            <div className="contact-links">
              <a href="mailto:bemijonathan@gmail.com">bemijonathan@gmail.com</a>
              <a href="https://github.com/bemijonathan">GitHub</a>
              <a href={site.social.linkedin}>LinkedIn</a>
              <a href="https://x.com/bemijonathan">X</a>
            </div>
          </div>
          <div>
            <Image
              className="press-portrait"
              src="/images/me.jpg"
              alt="Portrait of Jonathan Atiene"
              width="1290"
              height="1295"
            />
            <div className="press-download">
              <a className="text-link" href="/images/me.jpg" download>
                Download headshot
              </a>
            </div>
          </div>
        </div>

        <section className="bio-block" aria-labelledby="shortBioTitle">
          <h2 id="shortBioTitle">Short bio</h2>
          <p>
            Jonathan Atiene is a senior AI product engineer and writer based in London. He builds and
            studies intelligent systems, and writes about AI agents, memory, evaluation, open models
            and the engineering required to make AI work in the real world.
          </p>
        </section>
        <section className="bio-block" aria-labelledby="mediumBioTitle">
          <h2 id="mediumBioTitle">Medium bio</h2>
          <p>
            Jonathan Atiene is a London-based senior AI product engineer and writer working at the
            intersection of production AI, agentic systems and applied research. He originally
            trained in human anatomy and neuroscience before moving into software engineering, and
            later completed an MSc in Artificial Intelligence. He currently builds production AI
            systems at Hive Science and writes about the engineering and research questions emerging
            as software becomes AI-native.
          </p>
        </section>
        <section className="bio-block" aria-labelledby="fullBioTitle">
          <h2 id="fullBioTitle">Full bio</h2>
          <p>
            Jonathan Atiene is a London-based senior AI product engineer and writer whose work sits
            between artificial intelligence, software engineering and applied research. He
            originally studied human anatomy and neuroscience at the University of Port Harcourt
            before moving into software engineering, where he spent several years building
            production backend, frontend, cloud and full-stack systems across companies including
            CodeRabbit, Oaks Lab and TrendMind. He later completed an MSc in Artificial Intelligence
            at De Montfort University, with thesis research on efficient brain-tumour segmentation
            using parameter sharing and pruning. Today he builds production AI systems at Hive
            Science, including LLM agent harnesses, context and memory architectures, and the
            pipelines that make them reliable, while writing and speaking publicly about production
            AI, agentic systems, evaluation and open models. He publishes essays and research at
            jonathanatiene.com.
          </p>
        </section>

        <div className="press-columns">
          <section aria-labelledby="expertiseTitle">
            <h2 id="expertiseTitle">Areas of expertise</h2>
            <ul className="plain-list">
              <li>AI agents and agentic systems</li>
              <li>Production AI engineering</li>
              <li>Agentic memory</li>
              <li>AI evaluation and reliability</li>
              <li>Open models and fine-tuning</li>
            </ul>
          </section>
          <section aria-labelledby="speakingTitle">
            <h2 id="speakingTitle">Speaking topics</h2>
            <ul className="plain-list">
              <li>Production AI Engineering</li>
              <li>AI Agents and Intelligent Systems</li>
              <li>AI Evaluation and Reliability</li>
              <li>Open Models and Fine-Tuning</li>
              <li>The Evolution of the AI Engineer</li>
              <li>Applied AI Research</li>
            </ul>
          </section>
        </div>
      </div>
    </section>
  );
}
