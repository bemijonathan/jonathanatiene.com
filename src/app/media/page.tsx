import { pageMetadata } from "@/lib/seo";
import { MediaGallery } from "@/components/subpages/media-gallery";

export const metadata = pageMetadata(
  "/media",
  "Life through my lens",
  "Work, research and the things I notice along the way.",
);

export default function MediaPage() {
  return <MediaGallery />;
}
