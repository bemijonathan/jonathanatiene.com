"use client";

import { useEffect } from "react";
import Lenis from "lenis";

export function SmoothScroll() {
  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let scroller: Lenis | undefined;

    function syncMotion() {
      scroller?.destroy();
      scroller = undefined;
      if (motion.matches) return;

      // Keep native anchor navigation, touch gestures and nested scroll panels.
      scroller = new Lenis({
        autoRaf: true,
        lerp: 0.16,
        allowNestedScroll: true,
        stopInertiaOnNavigate: true,
      });
    }

    syncMotion();
    motion.addEventListener("change", syncMotion);
    return () => {
      motion.removeEventListener("change", syncMotion);
      scroller?.destroy();
    };
  }, []);

  return null;
}
