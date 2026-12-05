import { motion } from "motion/react";

/** A hand-drawn circle around the spot the model found. */
export function Circle({ spot, ...path }) {
  return (
    <svg
      viewBox="0 0 100 100"
      className="pointer-events-none absolute w-[30%] -translate-x-1/2 -translate-y-1/2"
      style={{ left: `${spot.x * 100}%`, top: `${spot.y * 100}%` }}
      aria-hidden="true"
    >
      <motion.path
        d="M66 11 C34 2 8 24 8 52 C8 80 32 95 57 91 C84 87 96 62 91 39 C86 17 62 5 38 13"
        fill="none" stroke="#ff5a4f" strokeWidth="5" strokeLinecap="round" {...path}
      />
    </svg>
  );
}

/** One CT scan. */
export default function Film({ src, alt, children }) {
  return (
    <div className="relative aspect-square">
      <img src={src} alt={alt} draggable="false" className="size-full rounded-2xl bg-black object-cover" />
      {children}
    </div>
  );
}
