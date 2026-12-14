import { defineConfig } from "vite";

export default defineConfig({
	base: "/failfirst/",
	build: {
		rolldownOptions: {
			output: { codeSplitting: false },
			onwarn(warning, warn) {
				if (
					warning.code === "MODULE_LEVEL_DIRECTIVE" &&
					warning.message.includes("use client")
				)
					return;
				warn(warning);
			},
		},
	},
});
