import { AnimatePresence, motion } from "motion/react";
import { Component, Suspense, lazy, useState } from "react";
import Film, { Circle } from "./Film.jsx";
import examples from "./examples.json";

const Kidneys = lazy(() => import("./Kidneys.jsx")); // loads after the text, because 3D is heavy

const scan = (name) => examples.find(({ src }) => src.includes(name));
const spots = [
  { answer: "Stone", text: "This scan moves to the front of the queue.", scan: scan("scan-c"), colour: "#ff5a4f", place: [-1.02, -0.3, 0.1], rough: true },
  { answer: "Not sure", text: "A person looks at this scan next.", scan: scan("scan-b"), colour: "#ffc24a", place: [1.08, 0.42, 0.1] },
  { answer: "No stone", text: "This scan is read in its normal turn.", scan: scan("scan-a"), colour: "#ffffff", place: [1.02, -0.45, 0.1] },
];

/** If the browser can't show 3D, the rest of the page still works. */
class Only3D extends Component {
  state = { failed: false };
  static getDerivedStateFromError = () => ({ failed: true });
  render = () => (this.state.failed ? null : this.props.children);
}

export default function Hero() {
  const [chosen, setChosen] = useState(0);
  const spot = spots[chosen];

  return (
    <section id="top" className="misty panel relative grid grid-cols-[minmax(0,1fr)] gap-x-6 overflow-hidden pt-6 lg:min-h-[calc(100svh-1.5rem)] lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_12rem] lg:grid-rows-[auto_minmax(0,1fr)]">
      <header className="flex items-center justify-between lg:col-span-3">
        <a href="#top" className="flex items-center gap-2 text-xl font-bold">
          <svg viewBox="0 0 24 24" className="size-7" aria-hidden="true">
            <path d="M15 2C9 2 4 6.5 4 12s5 10 11 10c4 0 6-2.500 6-5 0-3-3-3-3-5s3-2 3-5c0-2.500-2-5-6-5Z" fill="currentColor" />
            <circle cx="11" cy="12" r="2.600" fill="#9be0b8" />
          </svg>
          Kidney triage
        </a>
        <a href="#check" className="pill bg-white hover:bg-ink hover:text-white max-md:hidden">Check scans</a>
      </header>

      <div className="relative pt-10 lg:self-center lg:pb-10">
        <h1 className="text-[clamp(3.2rem,6.2vw,6.5rem)] text-white">
          <span className="font-light">Read the</span>
          <em className="block pl-[0.9em] font-bold">urgent</em>
          <span className="block whitespace-nowrap">scan first</span>
        </h1>
        <p className="mt-6 max-w-[36ch] text-lg leading-snug">Upload kidney CT scans. The ones that look like a kidney stone move to the front.</p>
        <a href="#check" className="pill group mt-6 bg-white pr-1.5 hover:bg-ink hover:text-white">
          Check your scans
          <span className="grid size-9 place-items-center rounded-full bg-ink text-white transition-transform duration-300 group-hover:rotate-45 group-hover:bg-white group-hover:text-ink">
            <svg viewBox="0 0 16 16" className="size-4" fill="none" stroke="currentColor" strokeWidth="1.800" aria-hidden="true"><path d="M4 12 12 4M5.500 4H12v6.500" /></svg>
          </span>
        </a>
        <dl className="mt-10 flex gap-10">
          <div className="flex flex-col-reverse"><dt>of stones found<br />in our test</dt><dd className="text-4xl font-bold">95%</dd></div>
          <div className="flex flex-col-reverse"><dt>scans leave<br />your computer</dt><dd className="text-4xl font-bold">0</dd></div>
        </dl>
      </div>

      <div className="relative -mx-5 h-[24rem] lg:mx-0 lg:-ml-8 lg:h-auto lg:min-h-[26rem]">
        <div className="absolute inset-[8%] rounded-full bg-white/45 blur-3xl" />
        <Only3D><Suspense><Kidneys spots={spots} chosen={chosen} onChoose={setChosen} /></Suspense></Only3D>
      </div>

      <div className="mx-auto w-full max-w-[21rem] self-center pb-8 lg:pb-0">
        <div className="overflow-hidden rounded-3xl bg-white p-3 max-lg:min-h-36">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={spot.answer} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }} transition={{ duration: 0.2 }} className="grid grid-cols-[7rem_1fr] items-center gap-4 lg:block" aria-live="polite">
              <Film src={spot.scan.src} alt="">{spot.scan.spot && <Circle spot={spot.scan.spot} initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.7, delay: 0.2 }} />}</Film>
              <div className="lg:px-1 lg:pt-3 lg:pb-2">
                <p className="text-xl font-bold italic uppercase">{spot.answer}</p>
                <p className="mt-1 text-base leading-snug">{spot.text}</p>
              </div>
            </motion.div>
          </AnimatePresence>
        </div>
        <div className="mt-1 flex justify-center">
          {spots.map(({ answer }, i) => (
            <button key={answer} type="button" aria-label={`Show: ${answer}`} aria-pressed={i === chosen} onClick={() => setChosen(i)} className="grid size-10 cursor-pointer place-items-center">
              <span className={`size-2.5 rounded-full border-2 border-ink transition-colors ${i === chosen ? "bg-ink" : ""}`} />
            </button>
          ))}
        </div>
        <p className="text-center text-[15px] leading-snug">Drag the kidneys to turn them, or click a glowing spot.</p>
      </div>
    </section>
  );
}
