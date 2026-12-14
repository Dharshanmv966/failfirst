import { useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import data from "./data.json";
import { format } from "./evidence";

const scenarios = {
	ingest: "Ingest ramp",
	duplicate: "Duplicate submissions",
	download: "Snapshot download",
	stats: "Repository stats",
	large: "Large ingest",
};
export function Benchmarks() {
	const [stat, set] = useState<"median" | "p95" | "p99">("p95");
	const reduced = useReducedMotion();
	const max = Math.max(...data.runs.map((r) => r[stat]));
	return (
		<section>
			<div className="strip">
				<strong>Laptop · HTTP latency in milliseconds</strong>
				<div className="buttons">
					{(["median", "p95", "p99"] as const).map((v) => (
						<button
							type="button"
							key={v}
							aria-pressed={stat === v}
							onClick={() => set(v)}
						>
							{v}
						</button>
					))}
				</div>
			</div>
			<p>
				The ingest ramp offered up to {data.peak} requests per second. This
				short run does not establish a capacity limit. Client and service shared
				a laptop.
			</p>
			{Object.entries(scenarios).map(([id, label]) => (
				<div className="benchmark" key={id}>
					<strong>{label}</strong>
					{data.runs
						.filter((r) => r.scenario === id)
						.map((r) => (
							<div key={r.workers}>
								<small>
									{r.workers} {r.workers === 1 ? "worker" : "workers"}
								</small>
								<div className="bar coverage_lines">
									<div>
										<motion.div
											initial={reduced ? false : { width: 0 }}
											animate={{ width: `${(r[stat] / max) * 100}%` }}
											transition={{ duration: reduced ? 0 : 0.45 }}
										/>
									</div>
								</div>
								<b title={String(r[stat])}>
									{Math.floor(r[stat] * 100) / 100} ms
								</b>{" "}
								<code>n={format(r.n)}</code>
							</div>
						))}
				</div>
			))}
			<p>
				n counts requests. Each configuration ran once against a growing
				database. Displayed latencies are truncated to hundredths of a
				millisecond.
			</p>
		</section>
	);
}

const tests = ["test_parse", "test_load", "test_save", "test_empty"];
const steps = ["Parent coverage", "Diff overlap", "Reorder"];
const descriptions = [
	"On the parent commit, record which lines each test executes. Each filled cell links a test to a line.",
	"Compare the patch with parent coverage. The highlighted column changed. Only test_save and test_empty exercised that line.",
	"Move the overlapping tests first. The rest of the suite still runs. No outcome from this run is used to choose the order.",
];
export function Illustration() {
	const [step, set] = useState(0);
	const reduced = useReducedMotion();
	return (
		<section className="illustration">
			<div>
				<small>Illustration · fictional tests</small>
				<h2>{steps[step]}</h2>
				<p>{descriptions[step]}</p>
				<div className="buttons">
					{steps.map((s, i) => (
						<button
							type="button"
							key={s}
							aria-pressed={step === i}
							onClick={() => set(i)}
						>
							{s}
						</button>
					))}
				</div>
			</div>
			<div>
				<small>Test order / source lines →</small>
				{tests.map((test, i) => {
					const hit = i >= 2 && step > 0;
					return (
						<motion.div
							className={`matrix ${hit ? "coverage_lines" : ""}`}
							key={test}
							animate={{ y: step === 2 ? (hit ? -100 : 100) : 0 }}
							transition={{ duration: reduced ? 0 : 0.5 }}
						>
							<code>{test}</code>
							{["a", "b", "c", "d", "e", "f"].map((letter) => (
								<span
									key={letter}
									className={`${["ab", "bc", "cde", "def"][i].includes(letter) ? "filled" : ""} ${letter === "d" && step ? "changed" : ""}`}
								/>
							))}
						</motion.div>
					);
				})}
			</div>
		</section>
	);
}
