import { motion, useScroll, useTransform } from "motion/react";
import { useRef } from "react";
import Film, { Circle } from "./Film.jsx";
import examples from "./examples.json";

const scan = examples.find((s) => s.src.includes("scan-c"));
const steps = [
  ["It trims the scan to the body", "Every scan gets the same size and framing, so the model has to look at the body and not the edges of the picture."],
  ["It looks for a stone", "The glow shows which part of the scan pushed the model towards “stone”."],
  ["It answers, or says “not sure”", "If it is less than 90% sure, or the picture looks unfamiliar, it leaves the decision to a person."],
];

// Each step is bright while its part of the scroll is playing: [scroll positions, brightness].
const BRIGHT = [
  [[0, 0.28, 0.36], [1, 1, 0.55]],
  [[0.28, 0.36, 0.62, 0.7], [0.55, 1, 1, 0.55]],
  [[0.62, 0.7], [0.55, 1]],
];

function Step({ progress, index, title, text }) {
  const opacity = useTransform(progress, ...BRIGHT[index]);
  return (
    <motion.li style={{ opacity }}>
      <h3 className="text-xl font-bold sm:text-2xl lg:text-3xl">{title}</h3>
      <p className="mt-1 max-w-[48ch] text-[15px] leading-snug sm:text-lg lg:mt-2">{text}</p>
    </motion.li>
  );
}

export default function HowItWorks() {
  const section = useRef(null);
  const { scrollYProgress } = useScroll({ target: section, offset: ["start start", "end end"] });
  const scale = useTransform(scrollYProgress, [0, 0.25], [0.82, 1]);
  const glow = useTransform(scrollYProgress, [0.3, 0.45, 0.66, 0.74], [0, 1, 1, 0.35]);
  const circle = useTransform(scrollYProgress, [0.68, 0.86], [0, 1]);
  const answer = useTransform(scrollYProgress, [0.84, 0.92], [0, 1]);

  return (
    <section id="how" ref={section} className="relative h-[320svh] overflow-clip rounded-[1.75rem] bg-deep text-white">
      <div className="sticky top-0 grid h-svh content-center px-[max(1.25rem,5vw)] pb-20 md:pt-20 md:pb-6 items-center gap-6 lg:grid-cols-2 lg:gap-16">
        <motion.div style={{ scale }} className="mx-auto w-[min(100%,38svh)] lg:w-[min(100%,72svh)]">
          <Film src={scan.src} alt="CT scan with a kidney stone">
            <motion.img src="/scans/scan-c-heat.png" alt="" style={{ opacity: glow }} className="absolute inset-0 size-full rounded-2xl" />
            <Circle spot={scan.spot} style={{ pathLength: circle, opacity: circle }} />
            <motion.p style={{ opacity: answer }} className="absolute bottom-3 left-3 rounded-full bg-stone px-4 py-1 text-lg font-bold">Stone</motion.p>
          </Film>
        </motion.div>
        <div>
          <h2 className="text-3xl sm:text-4xl lg:text-5xl">How it reads a scan</h2>
          <ol className="mt-5 grid gap-4 lg:mt-10 lg:gap-8">
            {steps.map(([title, text], i) => (
              <Step key={title} progress={scrollYProgress} index={i} title={title} text={text} />
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}
