import { MotionConfig } from "motion/react";
import Checker from "./Checker.jsx";
import Hero from "./Hero.jsx";
import HowItWorks from "./HowItWorks.jsx";
import Nav from "./Nav.jsx";
import Queue from "./Queue.jsx";
import ModelCard from "./ModelCard.jsx";
import Results from "./Results.jsx";

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <Nav />
      <main className="grid grid-cols-[minmax(0,1fr)] gap-3 p-3">
        <Hero />
        <Queue />
        <HowItWorks />
        <Checker />
        <Results />
        <ModelCard />
      </main>
      <footer className="px-[max(2rem,5vw)] pt-10 pb-28 md:pb-14">
        <p className="text-2xl font-bold">A radiologist still reads every scan.</p>
        <p className="mt-2 max-w-prose">
          This is a student project, not a medical device. The example scans come from the public{" "}
          <a className="underline underline-offset-4" href="https://www.kaggle.com/datasets/orvile/axial-ct-imaging-dataset-kidney-stone-detection">Iraq</a> and{" "}
          <a className="underline underline-offset-4" href="https://github.com/yildirimozal/Kidney_stone_detection">Turkey</a> datasets.
        </p>
      </footer>
    </MotionConfig>
  );
}
