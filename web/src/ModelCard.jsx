import { AnimatePresence, motion } from "motion/react";
import { useRef, useState } from "react";

// The same facts as MODEL_CARD.md, shortened for the page.
const tabs = [
  {
    name: "The model",
    facts: [
      ["What it does", "Looks at one kidney CT image and answers “stone”, “no stone” or “not sure”"],
      ["Network", "EfficientNet-B0, pretrained on ImageNet. 4.0M parameters, 16 MB"],
      ["Input", "Grey image, cropped to the body, 320 × 320 pixels"],
      ["Training", "10 epochs, AdamW, learning rate 0.0001, batch size 32, seed 42"],
      ["Speed", "44 ms per scan on a laptop without a GPU"],
    ],
  },
  {
    name: "Use",
    lead: "Helping a radiologist decide which plain CT scan to read first. A radiologist still reads every scan.",
    list: ["Diagnosis, or sending a patient home", "Scans taken with contrast dye", "Very blurry or noisy scans", "Cysts, tumours or any other problem", "Pictures that are not kidney CT scans"],
    listTitle: "Do not use it for",
  },
  {
    name: "Data",
    table: {
      head: ["Use", "Scans", "With stones", "From"],
      rows: [["Training", "3,504", "1,591", "Iraq and Turkey"], ["Validation", "702", "316", "Iraq and Turkey"], ["Test", "702", "317", "Iraq and Turkey"], ["Shifted test", "6,362", "1,360", "Dhaka, Bangladesh"]],
    },
    list: [
      "Split by patient. Patient numbers were estimated from file times (Turkey) and image similarity (Iraq).",
      "Some Iraqi patients may be in both training and test. The Turkish test scans are the safer estimate: stone recall 0.929, macro F1 0.952.",
      "Images with printed patient details were removed.",
      "No age, sex or health data, so fairness across groups could not be checked.",
    ],
  },
  {
    name: "Results",
    lead: "Average of 3 training runs. The test and Dhaka scans were scored once, after every choice was final.",
    table: {
      head: ["", "Target", "Test", "Dhaka"],
      rows: [["Stone recall", "≥ 0.90", "0.953 ± 0.005", "0.969 ± 0.003"], ["Macro F1", "≥ 0.75 on Dhaka", "0.972 ± 0.001", "0.633 ± 0.049 ✕"], ["Calibration error", "≤ 0.10", "0.021 ± 0.001", "0.230 ± 0.044 ✕"]],
    },
  },
  {
    name: "Safety checks",
    lead: "It says “not sure” when it is less than 90% sure, or when the picture looks unlike the training scans.",
    meters: [["Test scans", 4], ["Dhaka scans", 68], ["Ultrasound", 100]],
    after: "These checks do not catch everything. Of 317 stones in the test scans, 16 were missed and 10 of those had no warning.",
  },
  {
    name: "Known problems",
    list: [
      "Many false alarms on scans with contrast dye.",
      "Misses small stones, and many more when the scan is blurry or noisy.",
      "If part of the scan is covered, it can miss the stone without a warning. A black square over 4% of the image raised missed stones from 4 to 34 of 316.",
      "Judges one image at a time, not the patient's whole scan.",
    ],
  },
  {
    name: "Ethical risks",
    table: {
      head: ["Risk", "Who it harms", "What we did"],
      rows: [
        ["Trusting “no stone” too much", "Patient", "It only changes the order. A radiologist still reads every scan"],
        ["Confident mistakes: 10 of 16 missed stones had no warning", "Patient", "Reported openly. Not solved"],
        ["Hospitals using contrast dye are served worse (43% false alarms in Dhaka)", "Patients and radiologists there", "Plain CT only. Test on your own scans first"],
        ["Unknown fairness", "Groups we could not measure", "Stated as a limit"],
        ["Used for other problems or images", "Patient", "“Not sure” flags 81% of tumour, 65% of cyst and all ultrasound images, but not all"],
        ["Privacy of health data", "Patient", "Runs on your computer. Scans are not saved or sent"],
        ["ImageNet weights are for research", "Hospital", "Research and teaching only"],
      ],
    },
  },
];

function Table({ head, rows }) {
  const bad = (cell) => (cell.endsWith("✕") ? "font-bold text-[#ff8a80]" : "");
  return (
    <>
    {/* Phones: one card per row */}
    <div className="grid gap-3 sm:hidden">
      {rows.map((row) => (
        <dl key={row[0]} className="rounded-2xl bg-white/8 p-4">
          <dt className="sr-only">{head[0] || "Measure"}</dt>
          <dd className="text-lg font-bold">{row[0]}</dd>
          {row.slice(1).map((cell, i) => (
            <div key={i} className="mt-2 grid grid-cols-[7rem_1fr] gap-2">
              <dt className="text-white/70">{head[i + 1]}</dt>
              <dd className={bad(cell)}>{cell}</dd>
            </div>
          ))}
        </dl>
      ))}
    </div>
    <div className="max-sm:hidden">
      <table className="w-full text-left">
        <thead>
          <tr className="border-b border-white/40 text-white/70">
            {head.map((cell) => <th key={cell} scope="col" className="py-3 pr-6 font-semibold">{cell}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row[0]} className="border-b border-white/15 align-top">
              {row.map((cell, i) => (
                i === 0
                  ? <th key={i} scope="row" className="py-3 pr-6 font-bold">{cell}</th>
                  : <td key={i} className={`py-3 pr-6 ${bad(cell)}`}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
    </>
  );
}

function Tab({ tab }) {
  return (
    <div className="grid gap-8">
      {tab.lead && <p className="max-w-[60ch] text-xl">{tab.lead}</p>}
      {tab.facts && (
        <dl className="grid gap-x-10 border-t border-white/40 sm:grid-cols-[12rem_1fr]">
          {tab.facts.map(([label, value]) => (
            <div key={label} className="contents">
              <dt className="border-white/15 pt-4 font-bold text-white/70 sm:border-b sm:pb-4">{label}</dt>
              <dd className="border-b border-white/15 pb-4 text-xl sm:pt-4">{value}</dd>
            </div>
          ))}
        </dl>
      )}
      {tab.table && <Table {...tab.table} />}
      {tab.meters && (
        <dl className="grid gap-5">
          {tab.meters.map(([label, value]) => (
            <div key={label}>
              <dt>{label}: marked “not sure”</dt>
              <dd className="mt-1 grid grid-cols-[1fr_4.5rem] items-center gap-3">
                <span className="h-5 rounded-r border-l-2 border-white bg-white/10">
                  <motion.span className="block h-full origin-left rounded-r bg-mint" style={{ width: `${value}%` }}
                    initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ duration: 0.8, ease: [0.2, 0.8, 0.2, 1] }} />
                </span>
                <span className="text-3xl font-extrabold">{value}%</span>
              </dd>
            </div>
          ))}
        </dl>
      )}
      {tab.list && (
        <div>
          {tab.listTitle && <h4 className="mb-3 text-xl font-bold">{tab.listTitle}</h4>}
          <ul className="grid max-w-[70ch] gap-3 text-lg">
            {tab.list.map((item) => <li key={item} className="border-l-2 border-mint pl-4">{item}</li>)}
          </ul>
        </div>
      )}
      {tab.after && <p className="max-w-[60ch] text-lg text-white/80">{tab.after}</p>}
    </div>
  );
}

/** The model card: what the model is, what it is for, and where it goes wrong. */
export default function ModelCard() {
  const [open, setOpen] = useState(0);
  const buttons = useRef([]);
  const move = (event) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = (open + step + tabs.length) % tabs.length;
    setOpen(next);
    buttons.current[next].focus();
  };

  return (
    <section id="card" className="panel bg-deep py-20 text-white lg:py-28">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <div>
          <h2 className="text-4xl sm:text-5xl lg:text-6xl">Model card</h2>
          <p className="mt-5 max-w-[56ch] text-lg text-white/80">What the model is, what it is for, and where it goes wrong.</p>
        </div>
        <a className="pill bg-white text-ink hover:bg-mint" href="https://github.com/ZawarFahim/SEN-D-2/blob/main/docs/MODEL_CARD.md">
          Full model card <span aria-hidden="true">↗</span>
        </a>
      </div>

      <div className="mt-12 grid gap-10 lg:grid-cols-[14rem_minmax(0,1fr)] lg:gap-16">
        <div role="tablist" aria-label="Model card sections" aria-orientation="vertical" onKeyDown={move}
          className="flex flex-wrap gap-1 lg:flex-col">
          {tabs.map((tab, i) => (
            <button key={tab.name} ref={(el) => (buttons.current[i] = el)} role="tab" id={`card-tab-${i}`} aria-controls="card-panel"
              aria-selected={open === i} tabIndex={open === i ? 0 : -1} onClick={() => setOpen(i)}
              className={`relative min-h-11 shrink-0 cursor-pointer rounded-full px-4 text-left font-semibold whitespace-nowrap transition-colors ${open === i ? "text-ink" : "text-white/75 hover:text-white"}`}>
              {open === i && <motion.span layoutId="card-tab" className="absolute inset-0 rounded-full bg-mint" transition={{ type: "spring", stiffness: 300, damping: 30 }} />}
              <span className="relative">{tab.name}</span>
            </button>
          ))}
        </div>

        <div id="card-panel" role="tabpanel" aria-labelledby={`card-tab-${open}`} tabIndex={0} className="min-h-[24rem]">
          <AnimatePresence mode="wait">
            <motion.div key={open} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25 }}>
              <h3 className="mb-6 text-2xl font-bold">{tabs[open].name}</h3>
              <Tab tab={tabs[open]} />
            </motion.div>
          </AnimatePresence>
        </div>
      </div>
    </section>
  );
}
