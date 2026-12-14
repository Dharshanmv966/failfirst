import data from "./data.json";

export const names = {
	coverage_lines: "FailFirst · lines",
	original: "Ordinary pytest",
	coverage_overlap: "File overlap",
	fastest_first: "Fastest first",
	last_failed_first: "Last failed first",
	seeded_random: "Seeded random",
};
export type Method = keyof typeof names;
export const methods = Object.keys(names) as Method[];
export type Case = (typeof data.cases)[number];
export const cohorts = ["mutants", "reconstructed A", "reconstructed B"];
export const format = (n: number) => n.toLocaleString("en-US");
export const hits = (rows: Case[], m: Method, p: number) =>
	rows.filter((c) => c.scores[m].position * 100 <= c.total * p).length;
export const [low, quarter, half] = data.budgets;
export const pct = (x: number) => `${Math.floor(x * 1000) / 10}%`;
export function Select({
	label,
	value,
	options,
	change,
}: {
	label: string;
	value: string;
	options: string[];
	change: (v: string) => void;
}) {
	return (
		<label>
			{label}
			<select value={value} onChange={(e) => change(e.target.value)}>
				{options.map((v) => (
					<option key={v} value={v}>
						{names[v as Method] ??
							(cohorts.includes(v)
								? v.charAt(0).toUpperCase() + v.slice(1)
								: v)}
					</option>
				))}
			</select>
		</label>
	);
}
