import { AnimatePresence, motion } from "motion/react";
import { useRef, useState } from "react";
import Film, { Circle } from "./Film.jsx";
import examples from "./examples.json";

const ORDER = ["Stone", "Not sure", "No stone", "Checking", "Problem"];
const MARK = { Stone: "bg-stone", "Not sure": "bg-[#ffc24a]", "No stone": "bg-white", Checking: "bg-black/15", Problem: "bg-black/15" };
let nextId = 0;

async function checkScan(file) {
  const body = new FormData();
  body.append("file", file);
  let response;
  try {
    response = await fetch("/api/check", { method: "POST", body });
  } catch {
    return { answer: "Problem", reason: "The model isn't running. Start it with: python server.py" };
  }
  const result = await response.json().catch(() => ({}));
  return response.ok ? result : { answer: "Problem", reason: result.detail ?? "Something went wrong. Try this scan again." };
}

function Result({ scan }) {
  const [glow, setGlow] = useState(false);
  return (
    <motion.li layout initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.95 }} transition={{ type: "spring", stiffness: 120, damping: 20 }}>
      {scan.scan ? (
        <Film src={scan.scan} alt={`${scan.name}: ${scan.answer}`}>
          {scan.heat && <img src={scan.heat} alt="" className={`absolute inset-0 size-full rounded-2xl transition-opacity duration-300 ${glow ? "" : "opacity-0"}`} />}
          {scan.spot && <Circle spot={scan.spot} initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.8, delay: 0.5 }} />}
        </Film>
      ) : (
        <div className={`aspect-square rounded-2xl bg-ink/10 ${scan.answer === "Checking" ? "motion-safe:animate-pulse" : ""}`} />
      )}
      <h3 className="mt-3 flex items-center gap-2 text-xl font-bold">
        <span className={`size-3.5 rounded-full border-2 border-ink ${MARK[scan.answer]}`} aria-hidden="true" />
        {scan.answer}
      </h3>
      <p className="mt-1">{scan.reason}</p>
      <p className="mt-1 truncate text-sm text-black/65" title={scan.name}>{scan.name}</p>
      {scan.heat && (
        <button type="button" aria-pressed={glow} onClick={() => setGlow(!glow)} className="min-h-11 cursor-pointer font-semibold underline underline-offset-4">
          {glow ? "Hide where it looked" : "Show where it looked"}
        </button>
      )}
    </motion.li>
  );
}

export default function Checker() {
  const [scans, setScans] = useState([]);
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);

  async function add(files) {
    const added = [...files].map((file) => ({ id: nextId++, name: file.name, file, answer: "Checking" }));
    setScans((old) => [...old, ...added]);
    for (const { id, file } of added) {
      const result = await checkScan(file);
      setScans((old) => old.map((scan) => (scan.id === id ? { ...scan, ...result } : scan)));
    }
  }

  async function addExamples() {
    const files = await Promise.all(
      examples.map(async ({ src }) => new File([await (await fetch(src)).blob()], src.split("/").pop(), { type: "image/jpeg" })),
    );
    add(files);
  }

  function drop(event) {
    event.preventDefault();
    setDragging(false);
    add(event.dataTransfer.files);
  }

  const sorted = [...scans].sort((a, b) => ORDER.indexOf(a.answer) - ORDER.indexOf(b.answer));
  const waiting = scans.filter((scan) => scan.answer === "Checking").length;

  return (
    <section id="check" className="panel bg-white py-20 lg:py-28">
      <h2 className="text-4xl sm:text-5xl lg:text-6xl">Check your scans</h2>
      <p className="mt-4 max-w-[60ch] text-lg">
        Use plain CT scans only. Contrast dye makes the model see stones that aren't there. Your scans stay on this computer.
      </p>

      <div
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
        className={`mt-8 flex flex-wrap items-center gap-x-6 gap-y-4 rounded-3xl border-2 border-dashed border-ink/50 p-6 transition-colors sm:p-10 ${dragging ? "bg-mint" : ""}`}
      >
        <p className="w-full text-xl font-bold lg:mr-auto lg:w-auto">{dragging ? "Drop them here" : "Drop scans here, or choose them"}</p>
        <input
          ref={input} id="scans" type="file" accept="image/png,image/jpeg" multiple className="sr-only" tabIndex={-1} aria-label="Choose CT scans"
          onChange={(event) => { add(event.target.files); event.target.value = ""; }}
        />
        <button type="button" onClick={() => input.current.click()} className="pill bg-ink text-white hover:bg-[#1f6a99]">Choose scans</button>
        <button type="button" onClick={addExamples} className="pill border-2 border-ink hover:bg-ink hover:text-white">Use 5 examples</button>
      </div>

      {scans.length > 0 && (
        <>
          <div className="mt-10 flex flex-wrap items-center justify-between gap-x-6">
            <p className="text-lg font-semibold" aria-live="polite">
              {waiting ? `Checking ${waiting} more…` : "Read them in this order."}
            </p>
            <button type="button" disabled={waiting > 0} onClick={() => setScans([])} className="min-h-11 cursor-pointer font-semibold underline underline-offset-4 disabled:opacity-40">
              Clear all
            </button>
          </div>
          <ol className="mt-4 grid grid-cols-2 gap-x-5 gap-y-10 md:grid-cols-3 xl:grid-cols-5">
            <AnimatePresence>{sorted.map((scan) => <Result key={scan.id} scan={scan} />)}</AnimatePresence>
          </ol>
        </>
      )}
    </section>
  );
}
