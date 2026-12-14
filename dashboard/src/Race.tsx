import { useEffect, useRef, useState } from "react";
import { useReducedMotion } from "motion/react";
import { type Case, type Method, methods, Select, format } from "./evidence";

function Track({
	total,
	run,
	position,
}: {
	total: number;
	run: number;
	position: number;
}) {
	const ref = useRef<HTMLCanvasElement>(null);
	const [width, resize] = useState(0);
	const [color, recolor] = useState("");
	useEffect(() => {
		const canvas = ref.current;
		if (!canvas) return;
		const observer = new ResizeObserver(() => resize(canvas.clientWidth));
		observer.observe(canvas);
		const system = matchMedia("(prefers-color-scheme: dark)");
		const update = () => recolor(getComputedStyle(canvas).color);
		const theme = new MutationObserver(update);
		const app = canvas.closest(".app");
		if (app)
			theme.observe(app, { attributes: true, attributeFilter: ["class"] });
		system.addEventListener("change", update);
		update();
		return () => {
			observer.disconnect();
			theme.disconnect();
			system.removeEventListener("change", update);
		};
	}, []);
	useEffect(() => {
		const canvas = ref.current;
		const ctx = canvas?.getContext("2d");
		if (!canvas || !ctx) return;
		function paint() {
			if (!canvas || !ctx) return;
			if (!width) return;
			const ratio = window.devicePixelRatio;
			canvas.width = width * ratio;
			canvas.height = 48 * ratio;
			ctx.scale(ratio, ratio);
			const bins = Math.min(total, 800, Math.max(1, Math.floor(width / 2)));
			const step = width / bins;
			ctx.fillStyle = color;
			for (let i = 0; i < bins; i++) {
				const count =
					Math.floor(((i + 1) * total) / bins) - Math.floor((i * total) / bins);
				const h = ((i % 10 === 0 ? 40 : 30) * count) / Math.ceil(total / bins);
				ctx.globalAlpha = (i * total) / bins < run ? 1 : 0.19;
				ctx.fillRect(i * step, 24 - h / 2, Math.max(1, step * 0.59), h);
			}
		}

		paint();
	}, [total, run, width, color]);
	return (
		<div className="track">
			<canvas ref={ref} />
			<i style={{ left: `${(run / total) * 100}%` }} />
			{run >= position && (
				<b style={{ left: `${(position / total) * 100}%` }} />
			)}
		</div>
	);
}

export function Race({ item }: { item: Case }) {
	const [left, setLeft] = useState<Method>("original");
	const [right, setRight] = useState<Method>("coverage_lines");
	const reduced = useReducedMotion();
	const finish = Math.max(
		item.scores[left].position,
		item.scores[right].position,
	);
	const [run, setRun] = useState(reduced ? finish : 0);
	const [playing, play] = useState(!reduced);
	const start = useRef(0);
	useEffect(() => {
		if (!playing) return;
		if (reduced) {
			setRun(finish);
			play(false);
			return;
		}
		let frame = 0;
		const then = performance.now();
		const tick = (now: number) => {
			const next = Math.min(
				finish,
				start.current + Math.floor((Math.max(0, now - then) * finish) / 3600),
			);
			setRun(next);
			if (next < finish) frame = requestAnimationFrame(tick);
			else play(false);
		};
		frame = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(frame);
	}, [playing, finish, reduced]);
	function begin(from: number) {
		start.current = from;
		setRun(from);
		play(true);
	}
	return (
		<>
			<div className="strip">
				<strong>
					{item.repo} <code>/ {item.commit}</code>
				</strong>
				<span>
					{format(item.total)} tests · {format(item.failing)} failing
				</span>
			</div>
			{[left, right].map((method, i) => {
				const score = item.scores[method];
				return (
					<section key={i ? "second" : "first"} className={`lane ${method}`}>
						<div>
							<Select
								label={i ? "Compare" : "Baseline"}
								options={methods}
								value={method}
								change={(v) => {
									const m = v as Method;
									const a = i ? left : m,
										b = i ? m : right;
									setLeft(a);
									setRight(b);
									play(false);
									setRun(
										Math.max(item.scores[a].position, item.scores[b].position),
									);
								}}
							/>
							<div className="rank">
								{run >= score.position ? format(score.position) : "—"}{" "}
								<small>first failure</small>
							</div>
						</div>
						<div className="rail">
							<Track
								key={method}
								run={run}
								position={score.position}
								total={item.total}
							/>
							<code>
								{run >= score.position
									? score.id
									: "Searching for first failure…"}
							</code>
						</div>
					</section>
				);
			})}
			<div className="controls">
				<button
					type="button"
					className="primary"
					onClick={() =>
						playing ? play(false) : begin(run >= finish ? 0 : run)
					}
				>
					{playing ? "Ⅱ  Pause" : run >= finish ? "↻  Replay" : "▶  Play"}
				</button>
				<button type="button" onClick={() => begin(0)}>
					Restart
				</button>
				<input
					aria-label="Tests run"
					type="range"
					min="0"
					max={item.total}
					value={run}
					onChange={(e) => {
						play(false);
						setRun(+e.target.value);
					}}
				/>
				<output>
					{format(run)} / {format(item.total)} tests
				</output>
			</div>
			<p>
				Both lanes advance at the same speed until both find a failure.
				Positions count tests run, not elapsed time. Dense tracks group tests
				into columns.
			</p>
		</>
	);
}
