import type { Metadata } from "next";
import { Space_Grotesk } from "next/font/google";
import { Analytics } from "@vercel/analytics/next";
import { ThemeProvider } from "next-themes";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { SmoothScroll } from "@/components/smooth-scroll";
import { personJsonLd, jsonLdString } from "@/lib/seo";
import { site } from "@/lib/site";
import "lenis/dist/lenis.css";
import "./globals.css";

const sans = Space_Grotesk({
  variable: "--space-grotesk",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: {
    default: `${site.name}, Senior AI Engineer and Researcher`,
    template: `%s — ${site.name}`,
  },
  description: site.metaDescription,
  applicationName: site.name,
  authors: [{ name: site.name, url: site.url }],
  creator: site.name,
  publisher: site.name,
  alternates: {
    canonical: "/",
    types: {
      "application/rss+xml": [
        { url: "/rss.xml", title: `${site.name} — Writing` },
      ],
    },
  },
  openGraph: {
    type: "website",
    locale: site.locale,
    url: site.url,
    siteName: site.name,
    images: [{ url: "/images/me.jpg", alt: "Portrait of Jonathan Atiene" }],
    title: `${site.name}, Senior AI Engineer and Researcher`,
    description: site.metaDescription,
  },
  twitter: {
    card: "summary_large_image",
    title: `${site.name}, Senior AI Engineer and Researcher`,
    description: site.metaDescription,
    creator: "@bemijonathan",
    images: ["/images/me.jpg"],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
  verification: {
    google: process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION,
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-GB" className={sans.variable} data-scroll-behavior="smooth" suppressHydrationWarning>
      <body>
        <ThemeProvider defaultTheme="system" disableTransitionOnChange>
          <SmoothScroll />
          <a className="skip-link" href="#mainContent">
            Skip to content
          </a>
          <SiteHeader />
          <main id="mainContent">{children}</main>
          <SiteFooter />
        </ThemeProvider>
        <Analytics />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: jsonLdString(personJsonLd()) }}
        />
      </body>
    </html>
  );
}
