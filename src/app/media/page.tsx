import type { Metadata } from "next";
import { MediaGallery } from "@/components/subpages/media-gallery";

export const metadata: Metadata = {
  title: "Life through my lens",
  description: "Work, research and the things I notice along the way.",
  alternates: { canonical: "/media" },
};

export default function MediaPage() {
  return <MediaGallery />;
}
