import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Benchmarks, Illustration } from "./More";
import { animate, motion, useReducedMotion } from "motion/react";
import data from "./data.json";
import { Select, cohorts, hits, quarter, type Case } from "./evidence";
import { Race } from "./Race";
import { Curves, Breakdown } from "./Charts";
import "./style.css";

const scenes = [
	"The race",
	"Budget curve",
	"Repositories",
	"Benchmarks",
	"How it works",
];
const pooled = "All repositories";
const linked = () =>
	data.cases.find((c) => c.commit === location.hash.slice(1));
function Count({ value }: { value: number }) {
	const reduced = useReducedMotion();
	const [count, set] = useState(reduced ? value : 0);
	useEffect(() => {
		if (reduced) {
			set(value);
			return;
		}
		const control = animate(0, value, {
			duration: 0.65,
			onUpdate: (v) => set(Math.floor(v)),
		});
		return () => control.stop();
	}, [value, reduced]);
	return <span>{count}</span>;
}
function App() {
	const initial = linked() ?? data.cases[0];
	const [scene, show] = useState(0);
	const [cohort, setCohort] = useState(initial.cohort);
	const [repo, setRepo] = useState(pooled);
	const [commit, setCommit] = useState(initial.commit);
	const [theme, toggle] = useState("");
	const reduced = useReducedMotion();
	const group = data.cases.filter((c) => c.cohort === cohort);
	const repos = [pooled, ...new Set(group.map((c) => c.repo))];
	const rows =
		scene === 2 || repo === pooled
			? group
			: group.filter((c) => c.repo === repo);
	const selected = rows.find((c) => c.commit === commit) ?? rows[0];
	function pick(item?: Case) {
		setCommit(item?.commit ?? "");
		history.replaceState(
			null,
			"",
			item ? `#${item.commit}` : location.pathname,
		);
	}
	useEffect(() => {
		const sync = () => {
			const c = linked();
			if (c) {
				show(0);
				setCohort(c.cohort);
				setRepo(pooled);
				setCommit(c.commit);
			}
		};
		window.addEventListener("hashchange", sync);
		return () => window.removeEventListener("hashchange", sync);
	}, []);
	return (
		<div className={`app ${theme}`}>
			<header>
				<div className="wrap">
					<strong className="brand">
						<svg width="36" height="32" viewBox="0 0 36 32" aria-hidden="true">
							<path
								fill="currentColor"
								d="M0 30 10 2h26l-2 6H15l-2 5h16l-2 6H11L7 30zm12 0 3-8h7l-3 8z"
							/>
						</svg>
						FailFirst
					</strong>
					<span>Evidence Explorer</span>
					<button
						type="button"
						aria-label="Toggle color theme"
						onClick={(e) =>
							toggle(
								getComputedStyle(e.currentTarget).colorScheme === "dark"
									? "light"
									: "dark",
							)
						}
					>
						◐
					</button>
				</div>
			</header>
			<main className="wrap">
				<div className="intro">
					<div>
						<small>Round {data.round} / pytest ordering</small>
						<h1>
							Find failures earlier<span>.</span>
						</h1>
						<p>
							FailFirst moves tests that covered changed lines on the parent
							commit to the front of the suite. Every test still runs.
						</p>
					</div>
					{scene >= 3 ? (
						<div className="summary">
							<small>
								{scene === 3 ? "Laptop benchmark" : "Method · illustration"}
							</small>
							<h2>
								{scene === 3
									? "Service latency"
									: "From coverage to test order"}
							</h2>
							<p>
								{scene === 3
									? "These measurements describe service requests. CI time savings remain unmeasured."
									: "The ranking uses coverage collected before the change."}
							</p>
						</div>
					) : (
						<div className="summary">
							<small>
								{cohort} · n={rows.length} / detected by {quarter}% of tests
							</small>
							{rows.length ? (
								<div>
									{(["coverage_lines", "original"] as const).map((m) => (
										<div className={m} key={m}>
											<strong>
												<Count
													key={hits(rows, m, quarter)}
													value={hits(rows, m, quarter)}
												/>
												<em>/{rows.length}</em>
											</strong>
											{m === "original"
												? "Ordinary pytest"
												: "FailFirst · lines"}
										</div>
									))}
								</div>
							) : (
								<p>No surviving cases</p>
							)}
							{rows.length > 0 && (
								<p className="definition">
									{cohort === cohorts[0]
										? "Mutants are faults injected into code the tests cover."
										: "A undoes past fixes and keeps their tests."}
								</p>
							)}
						</div>
					)}
				</div>
				<nav>
					{scenes.map((s, i) => (
						<button
							type="button"
							key={s}
							aria-current={scene === i ? "page" : undefined}
							onClick={() => show(i)}
						>
							{s}
						</button>
					))}
				</nav>
				<motion.div
					key={scene}
					initial={reduced ? false : { opacity: 0, y: 6 }}
					animate={{ opacity: 1, y: 0 }}
				>
					{scene === 3 ? (
						<Benchmarks />
					) : scene === 4 ? (
						<Illustration />
					) : (
						<>
							<div className="filters">
								<Select
									label="Cohort"
									value={cohort}
									options={cohorts}
									change={(v) => {
										setCohort(v);
										setRepo(pooled);
										pick(data.cases.find((c) => c.cohort === v));
									}}
								/>
								{selected && scene !== 2 && (
									<Select
										label="Repository"
										value={repo}
										options={repos}
										change={(v) => {
											setRepo(v);
											pick(group.find((c) => v === pooled || c.repo === v));
										}}
									/>
								)}
								{selected && scene === 0 && (
									<>
										<Select
											label="Case · commit"
											value={selected.commit}
											options={rows.map((c) => c.commit)}
											change={(v) => pick(rows.find((c) => c.commit === v))}
										/>
										<button
											type="button"
											disabled={rows.length < 2}
											onClick={() => {
												const others = rows.filter((c) => c !== selected);
												pick(others[Math.floor(Math.random() * others.length)]);
											}}
										>
											Random case
										</button>
									</>
								)}
							</div>
							{!selected ? (
								<section className="empty">
									<h2>Reconstructed B · n={rows.length}</h2>Removing tests added
									or changed with each fix left no reproducible failures. Recall
									is undefined.
								</section>
							) : scene === 0 ? (
								<Race key={selected.commit} item={selected} />
							) : scene === 1 ? (
								<Curves rows={rows} repo={repo === pooled ? "pooled" : repo} />
							) : (
								<Breakdown rows={rows} />
							)}
						</>
					)}
				</motion.div>
			</main>
			<footer>
				<div className="wrap">
					<strong>Limits</strong>
					<span>
						No naturally occurring faults. Mutants are easier than real bugs. A
						keeps the fix’s tests. B is empty. Benchmarks are laptop only.
					</span>
				</div>
			</footer>
		</div>
	);
}
const root = document.getElementById("root");
if (root) createRoot(root).render(<App />);
