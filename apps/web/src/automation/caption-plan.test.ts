import { describe, expect, test } from "bun:test";
import {
	canRunCaptionPlan,
	firstEditCommands,
	GENERATE_CAPTIONS,
	parseCaptionPlan,
} from "./caption-plan";

describe("reviewable first edit", () => {
	test("cuts before generating one editable caption track", () => {
		const commands = firstEditCommands();
		expect(commands.map((command) => command.type)).toEqual([
			"auto_cut",
			GENERATE_CAPTIONS,
		]);
		expect(canRunCaptionPlan(commands)).toBe(true);
		expect(parseCaptionPlan(commands[1].payload)).toEqual({
			language: "pt",
			placement: "bottom",
			preset: "clean",
		});
	});
	test("rejects early or repeated transcription", () => {
		const caption = { type: GENERATE_CAPTIONS };
		expect(canRunCaptionPlan([caption, { type: "auto_cut" }])).toBe(false);
		expect(canRunCaptionPlan([caption, caption])).toBe(false);
		expect(canRunCaptionPlan([{ type: "auto_cut" }])).toBe(true);
	});
	test("accepts only supported language, position and presentation", () => {
		expect(
			parseCaptionPlan({
				language: "de",
				placement: "bottom",
				preset: "clean",
			}),
		).toBeNull();
		expect(
			parseCaptionPlan({
				language: "pt",
				placement: ["bottom"],
				preset: "clean",
			}),
		).toBeNull();
		expect(
			parseCaptionPlan({
				language: "pt",
				placement: "bottom",
				preset: "random",
			}),
		).toBeNull();
		expect(
			parseCaptionPlan({ language: "es", placement: "top", preset: "social" }),
		).not.toBeNull();
	});
});
