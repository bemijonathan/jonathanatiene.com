import type { ReactNode } from "react";

export function SectionPage({
  title,
  intro,
  children,
}: {
  title: string;
  intro: string;
  children?: ReactNode;
}) {
  return (
    <section className="subpage">
      <div className="wrap">
        <header className="page-head">
          <h1 tabIndex={-1}>{title}</h1>
          <p className="page-intro">{intro}</p>
        </header>
        {children}
      </div>
    </section>
  );
}

export function Label({ children }: { children: ReactNode }) {
  return <h2>{children}</h2>;
}
