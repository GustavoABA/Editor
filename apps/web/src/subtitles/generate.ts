import type { EditorCore } from "@/core";
import { extractTimelineAudio } from "@/media/mediabunny";
import { decodeAudioToFloat32, audibleTimelineEnd } from "@/media/audio";
import { DEFAULT_TRANSCRIPTION_SAMPLE_RATE } from "@/transcription/audio";
import { transcriptionService } from "@/services/transcription/service";
import { getLanToken } from "@/lan-sync/client";
import { buildCaptionChunks, groupTimedWords } from "@/transcription/caption";
import { activityLog } from "@/diagnostics/activity-log";
import { TICKS_PER_SECOND } from "@/wasm";
import type {
	TranscriptionLanguage,
	TranscriptionProgress,
	TranscriptionResult,
} from "@/transcription/types";

export class CaptionTimelineChanged extends Error {
	constructor() {
		super(
			"A timeline mudou durante a transcrição. Nenhuma legenda nova foi inserida.",
		);
		this.name = "CaptionTimelineChanged";
	}
}

export async function generateTimelineCaptions({
	editor,
	selectedLanguage,
	transcriptionEngine,
	wordsPerCaption,
	onStep,
	onProgress,
}: {
	editor: EditorCore;
	selectedLanguage: TranscriptionLanguage;
	transcriptionEngine: "parakeet" | "whisper" | "browser";
	wordsPerCaption: number;
	onStep?: (step: string) => void;
	onProgress?: (progress: TranscriptionProgress) => void;
}) {
	const tracks = editor.scenes.getActiveScene().tracks;
	const mediaAssets = editor.media.getAssets();
	const audioEnd = audibleTimelineEnd({ tracks, mediaAssets });
	if (audioEnd <= 0)
		throw new Error("Coloque um vídeo ou áudio com som na timeline.");
	const projectId = editor.project.getActive().metadata.id;
	const sceneId = editor.scenes.getActiveScene().id;
	const audioBlob = await extractTimelineAudio({
		tracks,
		mediaAssets,
		totalDuration: audioEnd,
	});

	onStep?.("Preparando áudio...");
	const warnings: string[] = [];
	let result: TranscriptionResult;
	const token = getLanToken();
	try {
		if (transcriptionEngine === "browser")
			throw new Error("Whisper no navegador selecionado.");
		if (!token)
			throw new Error(
				"Token LAN não configurado. Conecte-se ao host para usar a CPU do servidor.",
			);
		onStep?.("Transcrição CPU no host (carregando modelo, se necessário)...");
		const response = await fetch("/api/transcription/parakeet", {
			method: "POST",
			headers: {
				"Content-Type": "audio/wav",
				"x-lan-sync-token": token,
				"x-transcription-engine": transcriptionEngine,
				"x-transcription-language": selectedLanguage,
			},
			body: audioBlob,
			signal: AbortSignal.timeout(610_000),
		});
		const body: unknown = await response.json().catch(() => null);
		if (!response.ok || !body || typeof body !== "object") {
			const message =
				body &&
				typeof body === "object" &&
				"error" in body &&
				typeof body.error === "string"
					? body.error
					: "Resposta inválida do host.";
			throw new Error("HTTP " + response.status + ": " + message);
		}
		const transcript = body as Record<string, unknown>;
		if (!Array.isArray(transcript.segments))
			throw new Error("Segmentos inválidos do host.");
		const engine =
			typeof transcript.engine === "string" &&
			transcript.engine.startsWith("faster-whisper/")
				? "Whisper CPU"
				: "Parakeet Redux";
		activityLog.record({
			source: "transcription",
			message: "Transcrição concluída pelo host: " + engine,
		});
		if (transcriptionEngine === "parakeet" && engine === "Whisper CPU")
			warnings.push(
				"Parakeet indisponível nesta CPU; usado Whisper CPU no host.",
			);
		result = {
			text: typeof transcript.text === "string" ? transcript.text : "",
			segments: transcript.segments as Array<{
				text: string;
				start: number;
				end: number;
			}>,
			language:
				typeof transcript.language === "string" ? transcript.language : "auto",
		};
	} catch (hostError) {
		const reason =
			hostError instanceof Error ? hostError.message : "Host indisponível.";
		if (transcriptionEngine !== "browser") {
			warnings.push(reason);
			activityLog.record({
				source: "transcription",
				level: "warn",
				message: reason,
			});
		}
		onStep?.(
			transcriptionEngine === "browser"
				? "Whisper no navegador..."
				: "Host indisponível; tentando Whisper no navegador...",
		);
		try {
			const { samples } = await decodeAudioToFloat32({
				audioBlob,
				sampleRate: DEFAULT_TRANSCRIPTION_SAMPLE_RATE,
			});
			let timeout: ReturnType<typeof setTimeout> | undefined;
			try {
				result = await Promise.race([
					transcriptionService.transcribe({
						audioData: samples,
						language: selectedLanguage === "auto" ? "pt" : selectedLanguage,
						onProgress,
					}),
					new Promise<never>((_, reject) => {
						timeout = setTimeout(() => {
							transcriptionService.terminate();
							reject(
								new Error("Tempo limite do Whisper no navegador excedido."),
							);
						}, 600_000);
					}),
				]);
			} finally {
				clearTimeout(timeout);
			}
			warnings.push(
				"Transcrição gerada pelo Whisper no navegador." +
					(selectedLanguage === "auto"
						? " Auto no navegador utiliza português; selecione outro idioma quando necessário."
						: ""),
			);
		} catch (browserError) {
			throw new Error(
				(transcriptionEngine === "browser" ? "" : reason + " | ") +
					"Whisper navegador: " +
					(browserError instanceof Error
						? browserError.message
						: "falha desconhecida"),
			);
		}
	}

	if (
		editor.project.getActiveOrNull()?.metadata.id !== projectId ||
		editor.scenes.getActiveSceneOrNull()?.id !== sceneId ||
		editor.scenes.getActiveSceneOrNull()?.tracks !== tracks
	) {
		throw new CaptionTimelineChanged();
	}
	onStep?.("Gerando legendas...");
	const captionChunks = buildCaptionChunks({
		segments: groupTimedWords({
			segments: result.segments,
			wordsPerChunk: wordsPerCaption,
		}),
		maxEndSeconds: audioEnd / TICKS_PER_SECOND,
		wordsPerChunk: wordsPerCaption,
	});
	return { captionChunks, warnings };
}
