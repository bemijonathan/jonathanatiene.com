import Image from "next/image";
import type { Metadata } from "next";
import Link from "next/link";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  title: "A little about me",
  description:
    "I am a senior AI engineer, researcher and software builder. I study how AI systems reason, remember and act, then turn that research into production software.",
  alternates: { canonical: "/about" },
};

export default function AboutPage() {
  return (
    <section className="subpage" id="page-about" aria-label="About Jonathan Atiene">
      <div className="wrap">
        <div className="about-hero">
          <div>
            <div className="page-head" style={{ marginBottom: 0 }}>
              <h1 tabIndex={-1}>A little about me</h1>
              <p className="page-intro">
                I am a senior AI engineer, researcher and software builder. I study how AI systems
                reason, remember and act, then turn that research into production software.
              </p>
            </div>
            <p className="about-question">
              What does it take to turn increasingly capable AI models into systems people can
              actually depend on?
            </p>
            <p className="page-intro">
              That is the broad question behind my work. I am interested not only in what models can
              do, but in the infrastructure around them: how we evaluate their behaviour, how they
              interact with existing software, and how humans interpret and decide with their
              outputs.
            </p>
          </div>
          <Image
            className="about-portrait"
            src="/images/me.jpg"
            alt="Portrait of Jonathan Atiene"
            width="1290"
            height="1295"
          />
        </div>

        <div className="about-block">
          <h2>How I got here</h2>
          <p>
            My path into AI has been unusually interdisciplinary. I originally studied human anatomy
            and neuroscience, BSc Human Anatomy / Neuroscience at the University of Port Harcourt,
            before moving into software engineering, where I spent several years building backend,
            frontend, cloud and production systems.
          </p>
          <p>
            That engineering foundation led me deeper into machine learning, and I later completed
            an MSc in Artificial Intelligence at De Montfort University. My thesis worked on
            efficient brain-tumour segmentation using parameter sharing and pruning in RAAGR²-Net,
            which is where the neuroscience and the AI stopped being separate chapters.
          </p>
          <p>
            Today I am based in London, building production AI systems at HiveScience AI, and
            co-founding TrendMind.
          </p>
        </div>

        <div className="about-block">
          <h2>What I work on</h2>
          <ul className="think-list">
            <li>
              <span className="think-role">Production AI systems</span>
              <p className="think-copy">
                The engineering layers required to move AI from prototypes into reliable software:
                agentic workflows, evaluation, context engineering, retrieval, memory,
                observability, structured generation, reliability and human-in-the-loop systems.
              </p>
            </li>
            <li>
              <span className="think-role">Applied AI research</span>
              <p className="think-copy">
                Practical machine learning problems where model efficiency, intelligent systems and
                real-world deployment intersect. Neuroscience and behavioural science show up as
                supporting lenses, useful when they genuinely inform how a system should be built,
                evaluated or trusted.
              </p>
            </li>
          </ul>
        </div>

        <div className="about-block">
          <h2>How I think</h2>
          <ul className="think-list">
            <li>
              <span className="think-role">Engineer</span>
              <p className="think-copy">
                Can this system be built, tested, operated and trusted in production?
              </p>
            </li>
            <li>
              <span className="think-role">Researcher</span>
              <p className="think-copy">What evidence supports the assumptions we are making?</p>
            </li>
            <li>
              <span className="think-role">Product thinker</span>
              <p className="think-copy">
                How will a human actually understand and use what the system produces?
              </p>
            </li>
          </ul>
          <p style={{ marginTop: "var(--s24)" }}>
            The interesting AI problems increasingly need all three.{" "}
            <Link className="text-link" href="/#exploring">
              See what I am currently exploring
            </Link>
          </p>
        </div>

        <div className="about-block">
          <h2>Contact</h2>
          <p>
            I am open to consulting and speaking. Email is the plainest way to reach me:{" "}
            <a className="text-link" href="mailto:bemijonathan@gmail.com">
              bemijonathan@gmail.com
            </a>
          </p>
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
            <a href="https://github.com/bemijonathan">GitHub</a>
            <a href={site.social.linkedin}>LinkedIn</a>
            <Link href="/writing">Writing</Link>
            <Link href="/projects">Projects</Link>
            <Link href="/experience">Experience</Link>
            <Link href="/research">Research</Link>
            <Link href="/press">Press &amp; contact</Link>
            <Link href="/media">Life through my lens</Link>
          </div>
        </div>
      </div>
    </section>
  );
}
