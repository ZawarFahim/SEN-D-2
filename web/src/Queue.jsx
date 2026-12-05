import { motion, useInView, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import Film, { Circle } from "./Film.jsx";
import examples from "./examples.json";

const ORDER = ["Stone", "Not sure", "No stone"];
const sortedScans = [...examples].sort((a, b) => ORDER.indexOf(a.answer) - ORDER.indexOf(b.answer));

/** Five real scans that sort themselves into reading order when you scroll to them. */
export default function Queue() {
  const still = useReducedMotion();
  const list = useRef(null);
  const seen = useInView(list, { once: true, amount: 0.6 });
  const [sorted, setSorted] = useState(false);
  useEffect(() => {
    if (sorted || !seen) return;
    const timer = setTimeout(() => setSorted(true), still ? 0 : 900);
    return () => clearTimeout(timer);
  }, [sorted, seen, still]);

  return (
    <section className="panel bg-white py-20 lg:py-28">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        <h2 className="text-4xl sm:text-5xl lg:text-6xl">Stones move to the front</h2>
        <button type="button" onClick={() => setSorted(false)} className="min-h-11 cursor-pointer font-semibold underline underline-offset-4">Sort again</button>
      </div>
      <ol ref={list} className="mt-10 flex gap-3 max-sm:-mx-5 max-sm:overflow-x-auto max-sm:px-5 max-sm:pb-2 lg:gap-5">
        {(sorted ? sortedScans : examples).map((scan, i) => (
          <motion.li key={scan.src} layout="position" transition={{ type: "spring", stiffness: 80, damping: 16, delay: i * 0.05 }} className="w-40 shrink-0 sm:w-auto sm:flex-1">
            <Film src={scan.src} alt={`CT scan: ${scan.answer}`}>
              {scan.spot && (
                <Circle
                  spot={scan.spot} initial={false} animate={{ pathLength: sorted ? 1 : 0, opacity: sorted ? 1 : 0 }}
                  transition={{ duration: sorted ? 0.8 : 0, delay: sorted ? 1 + i * 0.25 : 0 }}
                />
              )}
            </Film>
            <p className={`mt-3 text-xl font-bold transition-opacity duration-500 ${sorted ? "" : "opacity-0"}`}>{scan.answer}</p>
          </motion.li>
        ))}
      </ol>
    </section>
  );
}
