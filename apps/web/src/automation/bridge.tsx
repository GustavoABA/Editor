"use client";

import { canRunCaptionPlan, GENERATE_CAPTIONS, parseCaptionPlan } from "@/automation/caption-plan";
import { CaptionTimelineChanged, generateTimelineCaptions } from "@/subtitles/generate";
import { insertCaptionChunksAsTextTrack } from "@/subtitles/insert";
import { useEffect } from "react";
import {
	analyzeTimelineForAutoCut,
	applyAutoCutAnalysis,
} from "@/auto-cut/service";
import type { AutoCutPresetId } from "@/auto-cut/types";
import type { EditorCore } from "@/core";
import type { ExportQuality } from "@/export";
import { createServerRenderJob } from "@/server-render/client";
import {
	CAPTION_PLACEMENT_VALUES,
	applyCaptionPresentation,
	CAPTION_PRESET_VALUES,
	type CaptionPlacement,
	type CaptionPreset,
	updateExistingCaptionPresentation,
} from "@/subtitles/presets";
import { getElementsAtTime } from "@/timeline";
import { mediaTimeFromSeconds, mediaTimeToSeconds } from "@/wasm";
import { useEditor } from "@/editor/use-editor";
import { buildTextElement } from "@/timeline/element-utils";
import { extractTimelineAudio } from "@/media/mediabunny";
import { decodeAudioToFloat32 } from "@/media/audio";
import { findAudioPeaks } from "@/automation/audio-peaks";
import { getAutomationSessionId } from "@/automation/session";
import { activityLog } from "@/diagnostics/activity-log";

type AutomationCommand = {
	id: string;
	type: string;
	payload: Record<string, unknown>;
};

const TRANSACTION_COMMAND_TYPES = new Set([
	GENERATE_CAPTIONS,
	"auto_cut",
	"set_caption_style",
	"split_at",
	"delete_elements",
	"update_text",
	"insert_hyperframes",
]);

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isAutomationCommand(value: unknown): value is AutomationCommand {
	return (
		isRecord(value) &&
		typeof value.id === "string" &&
		typeof value.type === "string" &&
		isRecord(value.payload)
	);
}

function buildSnapshot({ editor }: { editor: EditorCore }) {
	const project = editor.project.getActive();
	const scene = editor.scenes.getActiveScene();
	const tracks = [
		scene.tracks.main,
		...scene.tracks.overlay,
		...scene.tracks.audio,
	];
	return {
		project: {
			id: project.metadata.id,
			name: project.metadata.name,
			canvasSize: project.settings.canvasSize,
			fps: project.settings.fps,
		},
		scene: { id: scene.id, name: scene.name },
		durationSeconds: mediaTimeToSeconds({
			time: editor.timeline.getTotalDuration(),
		}),
		tracks: tracks.map((track) => ({
			id: track.id,
			name: track.name,
			type: track.type,
			elements: track.elements.map((element) => ({
				id: element.id,
				name: element.name,
				type: element.type,
				startSeconds: mediaTimeToSeconds({ time: element.startTime }),
				durationSeconds: mediaTimeToSeconds({ time: element.duration }),
				...(element.type === "text"
					? { content: String(element.params.content ?? "") }
					: {}),
			})),
		})),
		media: editor.media.getAssets().map((asset) => ({
			id: asset.id,
			name: asset.name,
			type: asset.type,
			durationSeconds: asset.duration,
		})),
	};
}

async function updateCommand({
	commandId,
	status,
	result,
	error,
}: {
	commandId: string;
	status: "running" | "complete" | "failed";
	result?: Record<string, unknown>;
	error?: string;
}): Promise<void> {
	await fetch(`/api/automation/commands/${commandId}`, {
		method: "PATCH",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ status, result, error }),
	});
}

function requireString({
	payload,
	key,
}: {
	payload: Record<string, unknown>;
	key: string;
}): string {
	const value = payload[key];
	if (typeof value !== "string" || value.length === 0) {
		throw new Error(`Missing ${key}`);
	}
	return value;
}

function requireNumber({
	payload,
	key,
}: {
	payload: Record<string, unknown>;
	key: string;
}): number {
	const value = payload[key];
	if (typeof value !== "number" || !Number.isFinite(value)) {
		throw new Error(`Missing ${key}`);
	}
	return value;
}

function isAutoCutPresetId(value: string): value is AutoCutPresetId {
	return value === "gentle" || value === "balanced" || value === "dynamic";
}

function isCaptionPlacement(value: string): value is CaptionPlacement {
	return CAPTION_PLACEMENT_VALUES.some((placement) => placement === value);
}

function isCaptionPreset(value: string): value is CaptionPreset {
	return CAPTION_PRESET_VALUES.some((preset) => preset === value);
}

function isExportQuality(value: unknown): value is ExportQuality {
	return (
		value === "low" ||
		value === "medium" ||
		value === "high" ||
		value === "very_high"
	);
}

async function executeCommand({
	editor,
	command,
}: {
	editor: EditorCore;
	command: AutomationCommand;
}): Promise<Record<string, unknown>> {
	switch (command.type) {
		case "apply_plan": {
			const rawCommands = command.payload.commands;
			if (!Array.isArray(rawCommands) || rawCommands.length === 0 || rawCommands.length > 12) {
				throw new Error("Invalid automation plan");
			}
			const commands = rawCommands.flatMap((value) =>
				isRecord(value) && typeof value.type === "string" &&
				TRANSACTION_COMMAND_TYPES.has(value.type) && isRecord(value.payload)
					? [{ id: command.id, type: value.type, payload: value.payload }]
					: [],
			);
			if (commands.length !== rawCommands.length || !canRunCaptionPlan(commands)) throw new Error("Invalid automation plan command");
			const originalProjectId = editor.project.getActive().metadata.id;
			const originalSceneId = editor.scenes.getActiveScene().id;
			if ((command.payload.projectId !== undefined && command.payload.projectId !== originalProjectId) ||
				(command.payload.sceneId !== undefined && command.payload.sceneId !== originalSceneId)) {
				throw new Error("O projeto ou a cena mudou. Monte o plano novamente.");
			}
			const checkpoint = editor.command.createCheckpoint();
			try {
				const results: Record<string, unknown>[] = [];
				for (const nested of commands) {
					results.push(await executeCommand({ editor, command: nested }));
				}
				return { applied: results.length, results };
			} catch (error) {
				if (editor.project.getActiveOrNull()?.metadata.id === originalProjectId &&
					editor.scenes.getActiveSceneOrNull()?.id === originalSceneId &&
					!(error instanceof CaptionTimelineChanged)) {
					editor.command.rollbackTo({ checkpoint });
				}
				if (error instanceof CaptionTimelineChanged) {
					throw new Error(error.message + " Confira na timeline as etapas já concluídas.");
				}
				throw error;
			}
		}
		case "auto_cut": {
			const preset = requireString({ payload: command.payload, key: "preset" });
			if (!isAutoCutPresetId(preset)) {
				throw new Error("Invalid auto-cut preset");
			}
			const analysis = await analyzeTimelineForAutoCut({
				editor,
				preset,
			});
			applyAutoCutAnalysis({ editor, analysis });
			return {
				cuts: analysis.cutRanges.length,
				removedDurationSeconds: analysis.removedDurationSeconds,
			};
		}
		case GENERATE_CAPTIONS: {
			const settings = parseCaptionPlan(command.payload);
			if (!settings) throw new Error("Configuração de legendas inválida.");
			const tracks = editor.scenes.getActiveScene().tracks;
			const { captionChunks, warnings } = await generateTimelineCaptions({
				editor,
				selectedLanguage: settings.language,
				transcriptionEngine: "parakeet",
				wordsPerCaption: 5,
			}).catch((error: unknown) => {
				if (editor.scenes.getActiveSceneOrNull()?.tracks !== tracks) throw new CaptionTimelineChanged();
				throw error;
			});
			const captions = captionChunks.map((caption) => applyCaptionPresentation({
				caption, placement: settings.placement, preset: settings.preset,
			}));
			const trackId = insertCaptionChunksAsTextTrack({ editor, captions });
			if (!trackId) throw new Error("Nenhuma legenda gerada. Confira se há fala audível na timeline.");
			return { trackId, captions: captions.length, warnings };
		}
		case "set_caption_style": {
			const placement = requireString({
				payload: command.payload,
				key: "placement",
			});
			const preset = requireString({ payload: command.payload, key: "preset" });
			if (!isCaptionPlacement(placement)) {
				throw new Error("Invalid caption placement");
			}
			if (!isCaptionPreset(preset)) {
				throw new Error("Invalid caption preset");
			}
			const updated = updateExistingCaptionPresentation({
				editor,
				placement,
				preset,
			});
			return { updated };
		}
		case "split_at": {
			const seconds = requireNumber({
				payload: command.payload,
				key: "seconds",
			});
			const splitTime = mediaTimeFromSeconds({ seconds });
			const elements = getElementsAtTime({
				tracks: editor.scenes.getActiveScene().tracks,
				time: splitTime,
			});
			editor.timeline.splitElements({ elements, splitTime });
			return { splitElements: elements.length };
		}
		case "delete_elements": {
			const rawElements = command.payload.elements;
			if (!Array.isArray(rawElements)) throw new Error("Missing elements");
			const elements = rawElements.flatMap((value) =>
				isRecord(value) &&
				typeof value.trackId === "string" &&
				typeof value.elementId === "string"
					? [{ trackId: value.trackId, elementId: value.elementId }]
					: [],
			);
			if (elements.length !== rawElements.length) {
				throw new Error("Invalid element references");
			}
			editor.timeline.deleteElements({ elements });
			return { deleted: elements.length };
		}
		case "insert_hyperframes": {
			const title = requireString({ payload: command.payload, key: "title" });
			const mode = requireString({ payload: command.payload, key: "mode" });
			const durationSeconds = requireNumber({ payload: command.payload, key: "durationSeconds" });
			if (title.length > 100 || durationSeconds < 0.3 || durationSeconds > 8 ||
				!["beats", "time"].includes(mode)) throw new Error("HyperFrames command out of bounds");
			const limitSeconds = mediaTimeToSeconds({ time: editor.timeline.getTotalDuration() });
			let timestamps: number[];
			if (mode === "beats") {
				const blob = await extractTimelineAudio({
					tracks: editor.scenes.getActiveScene().tracks,
					mediaAssets: editor.media.getAssets(),
					totalDuration: editor.timeline.getTotalDuration(),
				});
				const { samples } = await decodeAudioToFloat32({ audioBlob: blob, sampleRate: 16_000 });
				timestamps = findAudioPeaks(samples, 16_000, 16).map((point) => point.seconds);
			} else {
				timestamps = [requireNumber({ payload: command.payload, key: "startSeconds" })];
			}
			let inserted = 0;
			let endOfLast = -1;
			for (const seconds of timestamps) {
				if (seconds < 0 || seconds >= limitSeconds || seconds < endOfLast) continue;
				const effectiveDuration = Math.min(durationSeconds, limitSeconds - seconds);
				if (effectiveDuration < 0.3) continue;
				const element = buildTextElement({
					startTime: mediaTimeFromSeconds({ seconds }),
					raw: {
						name: "HyperFrames · " + title.slice(0, 36),
						duration: mediaTimeFromSeconds({ seconds: effectiveDuration }),
						params: { content: title, "subtitle.isCaption": false },
					},
				});
				editor.timeline.insertElement({ element, placement: { mode: "auto" } });
				endOfLast = seconds + effectiveDuration;
				inserted++;
				if (inserted >= 16) break;
			}
			if (!inserted) throw new Error("Não há trecho ou batidas de áudio válidas para inserir HyperFrames.");
			return { inserted, mode, title };
		}
		case "update_text": {
			const trackId = requireString({
				payload: command.payload,
				key: "trackId",
			});
			const elementId = requireString({
				payload: command.payload,
				key: "elementId",
			});
			const content = requireString({
				payload: command.payload,
				key: "content",
			});
			const target = editor.timeline.getElementsWithTracks({
				elements: [{ trackId, elementId }],
			})[0];
			if (!target || target.element.type !== "text") {
				throw new Error("Text element not found");
			}
			editor.timeline.updateElements({
				updates: [
					{
						trackId,
						elementId,
						patch: {
							params: { ...target.element.params, content },
						},
					},
				],
			});
			return { updated: 1 };
		}
		case "undo":
			editor.command.undo();
			return { undone: true };
		case "redo":
			editor.command.redo();
			return { redone: true };
		case "export": {
			const format = command.payload.format === "webm" ? "webm" : "mp4";
			const requestedQuality = command.payload.quality;
			const quality = isExportQuality(requestedQuality)
				? requestedQuality
				: "high";
			const job = await createServerRenderJob({
				editor,
				format,
				quality,
				includeAudio: command.payload.includeAudio !== false,
				n8nWebhookPath:
					typeof command.payload.n8nWebhookPath === "string"
						? command.payload.n8nWebhookPath
						: undefined,
			});
			return job;
		}
		default:
			throw new Error(`Unsupported automation command: ${command.type}`);
	}
}

export function AutomationBridge() {
	const editor = useEditor();

	useEffect(() => {
		const sessionId = getAutomationSessionId();
		let cancelled = false;
		let isPolling = false;
		let isHeartbeating = false;
		let sessionReady = false;
		let retryAfter = 0;
		const markFailure = (status: number) => {
			sessionReady = false;
			retryAfter = Date.now() + (status === 401 || status === 403 ? 60_000 : 15_000);
			activityLog.record({ source: "automation", level: "warn", message: `Automação indisponível (HTTP ${status}); nova tentativa com intervalo maior.` });
		};

		const heartbeat = async () => {
			const project = editor.project.getActiveOrNull();
			if (!project || cancelled || isHeartbeating || Date.now() < retryAfter) return;
			isHeartbeating = true;
			try {
			const response = await fetch("/api/automation/sessions", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({
					id: sessionId,
					projectId: project.metadata.id,
					projectName: project.metadata.name,
					url: window.location.href,
					snapshot: buildSnapshot({ editor }),
				}),
			});
			if (response.ok) { sessionReady = true; retryAfter = 0; }
			else markFailure(response.status);
			} catch { markFailure(0); } finally { isHeartbeating = false; }
		};

		const poll = async () => {
			if (cancelled || isPolling || !sessionReady || Date.now() < retryAfter || !editor.project.getActiveOrNull()) return;
			isPolling = true;
			try {
				const response = await fetch(
					`/api/automation/commands?sessionId=${encodeURIComponent(sessionId)}`,
					{ cache: "no-store" },
				);
				if (!response.ok) { markFailure(response.status); return; }
				const payload: unknown = await response.json();
				if (
					!response.ok ||
					!isRecord(payload) ||
					!Array.isArray(payload.commands)
				) {
					return;
				}
				for (const rawCommand of payload.commands) {
					if (!isAutomationCommand(rawCommand) || cancelled) continue;
					await updateCommand({ commandId: rawCommand.id, status: "running" });
					try {
						const result = await executeCommand({
							editor,
							command: rawCommand,
						});
						await updateCommand({
							commandId: rawCommand.id,
							status: "complete",
							result,
						});
						await heartbeat();
					} catch (error) {
						await updateCommand({
							commandId: rawCommand.id,
							status: "failed",
							error: error instanceof Error ? error.message : "Command failed",
						});
					}
				}
			} catch { markFailure(0); } finally {
				isPolling = false;
			}
		};

		void heartbeat();
		void poll();
		const heartbeatTimer = window.setInterval(() => void heartbeat(), 3_000);
		const pollTimer = window.setInterval(() => void poll(), 1_000);
		return () => {
			cancelled = true;
			window.clearInterval(heartbeatTimer);
			window.clearInterval(pollTimer);
		};
	}, [editor]);

	return null;
}
