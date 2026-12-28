import Link from "next/link";
import { site } from "@/lib/site";

const pages = [
  "Writing",
  "Projects",
  "Media",
  "Experience",
  "Research",
  "About",
  "Press",
  "Talks",
];

export function SiteFooter() {
  return (
    <footer>
      <div className="wrap">
        <div className="foot-in">
          <span className="f-name">{site.name}</span>
          <p>Reliability is the interface. 🦥 The swarm clocks off never.</p>
          <nav className="foot-links" aria-label="Footer">
            {pages.map((name) => (
              <Link key={name} href={`/${name.toLowerCase()}`}>
                {name}
              </Link>
            ))}
            <a href={`mailto:${site.email}`}>Email</a>
            <a href="/resume.pdf">CV</a>
            <a href={site.social.github}>GitHub</a>
            <a href={site.social.linkedin}>LinkedIn</a>
            <a href={site.social.x}>X</a>
            <a href="/rss.xml">RSS</a>
          </nav>
        </div>
      </div>
    </footer>
  );
}
