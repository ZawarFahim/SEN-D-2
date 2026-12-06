import { motion } from "motion/react";
import { useEffect, useState } from "react";

const links = [["top", "Home"], ["how", "How it works", "How"], ["check", "Check"], ["results", "Results"], ["card", "Model card", "Card"]];

/** The floating menu. A white pill slides to the section you are reading. */
export default function Nav() {
  const [current, setCurrent] = useState("top");
  useEffect(() => {
    const watcher = new IntersectionObserver(
      (entries) => entries.forEach((entry) => entry.isIntersecting && setCurrent(entry.target.id)),
      { rootMargin: "-45% 0px -50% 0px" },
    );
    links.forEach(([id]) => watcher.observe(document.getElementById(id)));
    return () => watcher.disconnect();
  }, []);

  return (
    <nav className="fixed left-1/2 z-30 flex -translate-x-1/2 rounded-full bg-[#dfe8e7]/90 p-1 text-[15px] font-semibold whitespace-nowrap shadow-sm backdrop-blur max-md:bottom-4 md:top-8">
      {links.map(([id, name, short]) => (
        <a key={id} href={`#${id}`} aria-current={current === id ? "true" : undefined} className="relative flex min-h-10 items-center px-3 sm:px-4">
          {current === id && <motion.span layoutId="current" className="absolute inset-0 rounded-full bg-white" transition={{ type: "spring", stiffness: 300, damping: 30 }} />}
          <span className="relative">{short ? <><span className="max-sm:hidden">{name}</span><span className="sm:hidden">{short}</span></> : name}</span>
        </a>
      ))}
    </nav>
  );
}
