import { useMemo, useState } from "react";
import { scaleLinear } from "d3-scale";
import { line, curveStepAfter } from "d3-shape";
import { motion, useReducedMotion } from "motion/react";
import data from "./data.json";
import {
	type Case,
	type Method,
	names,
	methods,
	hits,
	quarter,
	pct,
	Select,
} from "./evidence";

const dash = ["", "", "9 4", "2 3", "5 3 1 3", "12 4 2 4"];
const x = scaleLinear([0, 100], [0, 800]);
function curve(rows: Case[], method: Method) {
	const cuts = rows
		.map((c) => (100 * c.scores[method].position) / c.total)
		.sort((a, b) => a - b);
	const y = scaleLinear([0, rows.length], [260, 0]);
	return (
		line<number>()
			.x(x)
			.y((_, i) => y(Math.min(i, rows.length)))
			.curve(curveStepAfter)([0, ...cuts, 100]) ?? ""
	);
}
function Budgets({
	value,
	change,
}: {
	value: number;
	change: (p: number) => void;
}) {
	return (
		<div className="buttons">
			Test budget{" "}
			{data.budgets.map((p) => (
				<button
					type="button"
					key={p}
					aria-pressed={value === p}
					onClick={() => change(p)}
				>
					{p}%
				</button>
			))}
		</div>
	);
}
export function Curves({ rows, repo }: { rows: Case[]; repo: string }) {
	const [budget, set] = useState(quarter);
	const [focus, choose] = useState<Method>();
	const reduced = useReducedMotion();
	const paths = useMemo(() => methods.map((m) => curve(rows, m)), [rows]);
	return (
		<>
			<Budgets value={budget} change={set} />
			<div className="charts">
				<div>
					<small>Faulty changes detected</small>
					<div className="plot">
						{[0, quarter, quarter * 2, quarter * 3, quarter * 4].map((p) => (
							<span key={p} style={{ bottom: `${p}%` }}>
								{p}%
							</span>
						))}
						<svg
							aria-label="Change recall by share of tests run"
							role="img"
							viewBox="0 0 800 260"
							preserveAspectRatio="none"
							onPointerMove={(e) => {
								const box = e.currentTarget.getBoundingClientRect();
								set(
									Math.min(
										100,
										Math.max(
											0,
											Math.floor(((e.clientX - box.left) * 100) / box.width),
										),
									),
								);
							}}
						>
							<title>First failure by test budget</title>
							{methods
								.map((m, i) => (
									<motion.g
										key={m + rows[0].cohort + repo}
										className={m}
										initial={
											reduced ? false : { clipPath: "inset(0 100% 0 0)" }
										}
										animate={{ clipPath: "inset(0 0% 0 0)" }}
										transition={{ duration: reduced ? 0 : 0.8 }}
									>
										<path
											d={paths[i]}
											fill="none"
											stroke="currentColor"
											vectorEffect="non-scaling-stroke"
											strokeWidth={i === 0 || focus === m ? 3 : 1.5}
											strokeDasharray={dash[i]}
											opacity={!focus || focus === m ? 1 : 0.12}
										/>
									</motion.g>
								))
								.reverse()}
							<path
								d={`M${x(budget)} 0v260`}
								stroke="currentColor"
								strokeDasharray="3 3"
							/>
						</svg>
					</div>
					<label className="budget">
						Tests run · {budget}%
						<input
							type="range"
							min="0"
							max="100"
							value={budget}
							onChange={(e) => set(+e.target.value)}
						/>
					</label>
				</div>
				<div>
					<small>
						Hits at {budget}% · {data.confidence}% exact interval
					</small>
					{methods.map((m, i) => {
						const metric = data.metrics.find(
							(v) =>
								v.repo === repo &&
								v.cohort === rows[0].cohort &&
								v.method === m,
						);
						const saved = metric?.budget[
							String(budget) as keyof typeof metric.budget
						]?.[0][2] as number[] | undefined;
						return (
							<button
								type="button"
								key={m}
								className={`legend ${m}`}
								aria-pressed={focus === m}
								onClick={() => choose(focus === m ? undefined : m)}
							>
								<svg width="26" height="6" aria-hidden="true">
									<path
										d="M0 3h26"
										stroke="currentColor"
										strokeWidth="2"
										strokeDasharray={dash[i]}
									/>
								</svg>
								{names[m]}
								<strong>
									{hits(rows, m, budget)}/{rows.length}
								</strong>
								{saved && (
									<code title={saved.join(" – ")}>
										{saved.map(pct).join(" – ")}
									</code>
								)}
							</button>
						);
					})}
				</div>
			</div>
			<p>
				Select a method to isolate overlapping curves. Each change counts once
				at its first failure. Exact intervals appear at saved budgets only,
				truncated for display. Related cases may be dependent.
			</p>
		</>
	);
}

export function Breakdown({ rows }: { rows: Case[] }) {
	const [budget, set] = useState(quarter);
	const [method, select] = useState<Method>("original");
	const reduced = useReducedMotion();
	return (
		<>
			<div className="strip">
				<Budgets value={budget} change={set} />
				<Select
					label="Compare with FailFirst · lines"
					value={method}
					options={methods.slice(1)}
					change={(v) => select(v as Method)}
				/>
			</div>
			{Array.from(new Set(rows.map((c) => c.repo))).map((repo) => {
				const group = rows.filter((c) => c.repo === repo);
				return (
					<div key={repo} className="group">
						<strong>
							{repo} <code>n={group.length}</code>
						</strong>
						<div>
							{(["coverage_lines", method] as Method[]).map((m) => {
								const count = hits(group, m, budget);
								return (
									<div className={`bar ${m}`} key={m}>
										<span className="sr">{names[m]}</span>
										<div>
											<motion.div
												initial={reduced ? false : { width: 0 }}
												animate={{ width: `${(count / group.length) * 100}%` }}
												transition={{ duration: reduced ? 0 : 0.55 }}
											/>
										</div>
										{count}/{group.length}
									</div>
								);
							})}
						</div>
					</div>
				);
			})}
			<p>
				Hits per repository at the selected test budget. FailFirst appears above{" "}
				{names[method]} in each pair.
			</p>
		</>
	);
}
