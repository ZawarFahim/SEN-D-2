import { motion } from "motion/react";

// From results/final_test.csv and final_test.npz: average of 3 training runs.
const charts = [
  { title: "Stones it found", note: "Higher is better", rows: [["Hospitals it learned from", 95], ["New hospital (Dhaka)", 97]] },
  { title: "Healthy scans it called a stone", note: "Lower is better", rows: [["Hospitals it learned from", 1], ["New hospital (Dhaka)", 43]] },
];
const limits = ["Scans taken with contrast dye", "Very blurry or grainy scans", "Cysts, tumours or other problems", "Deciding to send a patient home"];

export default function Results() {
  return (
    <section id="results" className="panel bg-[#dcefe6] py-20 lg:py-28">
      <h2 className="max-w-[18ch] text-4xl sm:text-5xl lg:text-6xl">It finds the stones, but contrast dye fools it.</h2>
      <p className="mt-5 max-w-[62ch] text-lg">
        We tested it once on scans it had never seen. Most healthy scans from the new hospital seem to use contrast dye, which makes kidneys glow like stones.
      </p>

      <div className="mt-12 grid gap-12 lg:grid-cols-2 lg:gap-16">
        {charts.map((chart) => (
          <figure key={chart.title}>
            <figcaption className="flex flex-wrap items-baseline justify-between gap-x-4">
              <span className="text-2xl font-bold">{chart.title}</span>
              <span>{chart.note}</span>
            </figcaption>
            <dl className="mt-5 grid gap-5">
              {chart.rows.map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd className="mt-1 grid grid-cols-[1fr_4.5rem] items-center gap-3">
                    <span className="h-5 border-l-2 border-ink">
                      <motion.span
                        className={`block h-full origin-left rounded-r ${value === 43 ? "bg-stone" : "bg-[#1f6a99]"}`} style={{ width: `${value}%` }}
                        initial={{ scaleX: 0 }} whileInView={{ scaleX: 1 }} viewport={{ once: true, amount: 1 }} transition={{ duration: 0.9, ease: [0.2, 0.8, 0.2, 1] }}
                      />
                    </span>
                    <span className="text-3xl font-extrabold">{value}%</span>
                  </dd>
                </div>
              ))}
            </dl>
          </figure>
        ))}
      </div>

      <div className="mt-20 grid gap-6 border-t border-ink/40 pt-8 lg:grid-cols-[1fr_2fr]">
        <h3 className="text-2xl font-bold">Don't use it for</h3>
        <ul className="grid gap-x-10 gap-y-3 text-xl sm:grid-cols-2">
          {limits.map((limit) => <li key={limit}>{limit}</li>)}
        </ul>
      </div>
    </section>
  );
}
