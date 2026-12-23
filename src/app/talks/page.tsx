import type { Metadata } from "next";
import Image from "next/image";
import { talks, speakingTopics } from "@/data/talks";
import { site } from "@/lib/site";

export const metadata: Metadata = {
  title: "Talks",
  description:
    "I speak about AI engineering, agentic systems, open models and the engineering questions emerging as software becomes AI-native.",
  alternates: { canonical: "/talks" },
};

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export default function TalksPage() {
  return (
    <section className="subpage" id="page-talks" aria-label="Talks">
      <div className="wrap">
        <div className="page-head">
          <h1 tabIndex={-1}>Talks</h1>
          <p className="page-intro">
            I speak about the engineering and research questions emerging as software becomes
            AI-native — drawing from production AI, agentic systems and open-model research, with an
            emphasis on practical ideas engineers can apply.
          </p>
        </div>
        <div className="about-block">
          <h2>Topics I speak about</h2>
          <ul className="plain-list">
            {speakingTopics.map((topic) => (
              <li key={topic}>{topic}</li>
            ))}
          </ul>
        </div>
        <div className="project-group">
          <h2>Selected appearances</h2>
          <div className="project-list">
            {talks.map((talk, index) => (
              <article
                key={talk.id}
                id={talk.id}
                className={`project-row${index % 2 ? " flip" : ""}`}
              >
                <div className="project-copy">
                  <p className="project-meta">
                    {formatDate(talk.date)} · {talk.location}
                  </p>
                  <h3 className="project-title">{talk.title}</h3>
                  <p className="project-outcome">{talk.event}</p>
                  <p className="project-claim">{talk.description}</p>
                  {(talk.slidesUrl || talk.recordingUrl) && (
                    <div className="project-links">
                      {talk.slidesUrl && (
                        <a href={talk.slidesUrl} target="_blank" rel="noreferrer">
                          Slides →
                        </a>
                      )}
                      {talk.recordingUrl && (
                        <a href={talk.recordingUrl} target="_blank" rel="noreferrer">
                          Watch recording →
                        </a>
                      )}
                    </div>
                  )}
                </div>
                {talk.image && (
                  <div className="project-visual contain">
                    <Image
                      src={talk.image}
                      alt={talk.title}
                      width={800}
                      height={600}
                      sizes="(min-width: 640px) 50vw, 100vw"
                    />
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
        <div className="about-block">
          <h2>Invite me to speak</h2>
          <p>Interested in having me speak at your event?</p>
          <div className="cta-row-static">
            <a className="btn btn-dark" href={`mailto:${site.email}`}>
              Get in touch
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
