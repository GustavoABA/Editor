export const GENERATE_CAPTIONS = "generate_captions";

const LANGUAGES = ["auto", "pt", "en", "es"] as const;
const PLACEMENTS = ["top", "middle", "bottom"] as const;
const PRESETS = ["clean", "box", "social"] as const;

function member<T extends string>(
	values: readonly T[],
	value: unknown,
): T | undefined {
	return values.find((candidate) => candidate === value);
}

export function parseCaptionPlan(payload: Record<string, unknown>) {
	const language = member(LANGUAGES, payload.language);
	const placement = member(PLACEMENTS, payload.placement);
	const preset = member(PRESETS, payload.preset);
	return language && placement && preset
		? { language, placement, preset }
		: null;
}

// Generate only after cuts and other timing changes, and never duplicate a track
// within the same plan.
export function canRunCaptionPlan(commands: readonly { type: string }[]) {
	const index = commands.findIndex(
		(command) => command.type === GENERATE_CAPTIONS,
	);
	return index === -1 || index === commands.length - 1;
}

export function firstEditCommands() {
	return [
		{ type: "auto_cut", payload: { preset: "balanced" } },
		{
			type: GENERATE_CAPTIONS,
			payload: { language: "pt", placement: "bottom", preset: "clean" },
		},
	];
}
