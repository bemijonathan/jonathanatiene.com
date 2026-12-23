import type { TocHeading } from "@/lib/toc";

export function TableOfContents({
  headings,
  mobile = false,
}: {
  headings: TocHeading[];
  mobile?: boolean;
}) {
  const list = (
    <ol className="contents-list">
      <li>
        <a href="#sec-introduction">Introduction</a>
      </li>
      {headings.map((heading) => (
        <li key={heading.id}>
          <a href={`#${heading.id}`}>{heading.text}</a>
        </li>
      ))}
    </ol>
  );
  return mobile ? (
    <details className="contents-mobile">
      <summary>Contents</summary>
      {list}
    </details>
  ) : (
    <aside className="contents-rail">
      <nav aria-label="Contents">
        <p className="contents-label">Contents</p>
        {list}
      </nav>
    </aside>
  );
}
