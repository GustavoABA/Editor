"use client";

import { firstEditCommands, GENERATE_CAPTIONS } from "@/automation/caption-plan";
import { useState } from "react";
import { Bot, CheckCircle2, Play, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { getAutomationSessionId } from "@/automation/session";
import { useEditor } from "@/editor/use-editor";
import { extractTimelineAudio } from "@/media/mediabunny";
import { decodeAudioToFloat32 } from "@/media/audio";
import { findAudioPeaks } from "@/automation/audio-peaks";


type PlannedCommand = {
	type: string;
	payload: Record<string, unknown>;
};

type EditingPlan = {
	model: string;
	provider?: string;
	summary: string;
	commands: PlannedCommand[];
};

function isRecord(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parsePlan(value: unknown): EditingPlan | null {
	if (
		!isRecord(value) ||
		typeof value.model !== "string" ||
		typeof value.summary !== "string" ||
		!Array.isArray(value.commands)
	) {
		return null;
	}
	const commands = value.commands.flatMap((command) =>
		isRecord(command) &&
		typeof command.type === "string" &&
		isRecord(command.payload)
			? [{ type: command.type, payload: command.payload }]
			: [],
	);
	return { model: value.model, provider: typeof value.provider === "string" ? value.provider : undefined, summary: value.summary, commands };
}

function commandLabel(command: PlannedCommand): string {
	switch (command.type) {
		case GENERATE_CAPTIONS:
			return "Gerar legendas da fala após os cortes";
		case "auto_cut":
			return `Auto Cut (${String(command.payload.preset)})`;
		case "set_caption_style":
			return `Legendas ${String(command.payload.placement)} · ${String(command.payload.preset)}`;
		case "split_at":
			return `Dividir em ${Number(command.payload.seconds).toFixed(2)} s`;
		case "delete_elements":
			return `Remover ${Array.isArray(command.payload.elements) ? command.payload.elements.length : 0} item(ns)`;
		case "insert_hyperframes":
			return `HyperFrames: ${String(command.payload.title).slice(0, 40)} · ${String(command.payload.mode)} · ${String(command.payload.durationSeconds)}s`;
		case "update_text":
			return `Alterar texto para “${String(command.payload.content).slice(0, 40)}”`;
		case "undo":
			return "Desfazer a última alteração";
		case "redo":
			return "Refazer a última alteração";
		default:
			return command.type;
	}
}

async function enqueueAndWait({
	sessionId,
	command,
}: {
	sessionId: string;
	command: PlannedCommand;
}): Promise<void> {
	const createResponse = await fetch("/api/automation/commands", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({ sessionId, ...command }),
	});
	const created: unknown = await createResponse.json().catch(() => null);
	if (
		!createResponse.ok ||
		!isRecord(created) ||
		!isRecord(created.command) ||
		typeof created.command.id !== "string"
	) {
		throw new Error("Não foi possível enviar a ação ao editor");
	}
	const commandId = created.command.id;
	// CPU do host e fallback Whisper podem consumir dez minutos cada.
	const deadline = Date.now() + 30 * 60_000;
	while (Date.now() < deadline) {
		await new Promise((resolve) => setTimeout(resolve, 500));
		const response = await fetch(`/api/automation/commands/${commandId}`, {
			cache: "no-store",
		});
		const body: unknown = await response.json().catch(() => null);
		if (!response.ok || !isRecord(body) || !isRecord(body.command)) continue;
		if (body.command.status === "complete") return;
		if (body.command.status === "failed" || body.command.status === "expired") {
			throw new Error(
				typeof body.command.error === "string"
					? body.command.error
					: "Uma ação do plano falhou",
			);
		}
	}
	throw new Error("Tempo limite atingido. Confira a timeline antes de tentar de novo.");
}

export function OllamaAssistant() {
	const editor = useEditor();
	const [instruction, setInstruction] = useState("");

	const [plan, setPlan] = useState<EditingPlan | null>(null);
	const [target, setTarget] = useState<{ projectId: string; sceneId: string } | null>(null);
	const [isPlanning, setIsPlanning] = useState(false);
	const [isApplying, setIsApplying] = useState(false);

	const createPlan = async ({ prompt }: { prompt: string }) => {
		if (prompt.trim().length < 3) return;
		setIsPlanning(true);
		setPlan(null);
		try {
			const projectId = editor.project.getActive().metadata.id;
			const sceneId = editor.scenes.getActiveScene().id;
			// A compact real audio feature summary lets the AI select beat-aligned
			// HyperFrames. Raw media stays in the browser; no audio is uploaded
			// to the selected external language model.
			let audioAnalysis: { peaksSeconds: number[] } = { peaksSeconds: [] };
			try {
				const blob = await extractTimelineAudio({
					tracks: editor.scenes.getActiveScene().tracks,
					mediaAssets: editor.media.getAssets(),
					totalDuration: editor.timeline.getTotalDuration(),
				});
				const { samples } = await decodeAudioToFloat32({ audioBlob: blob, sampleRate: 16_000 });
				audioAnalysis = {
					peaksSeconds: findAudioPeaks(samples, 16_000, 48).map(p => Number(p.seconds.toFixed(2))),
				};
			} catch (audioError) {
				console.warn("No audio peaks available for AI plan", audioError);
			}
			const response = await fetch("/api/automation/ollama/plan", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({
					sessionId: getAutomationSessionId(),
					instruction: prompt.trim(),
					audioAnalysis,
				}),
			});
			const body: unknown = await response.json().catch(() => null);
			if (!response.ok) {
				throw new Error(
					isRecord(body) && typeof body.error === "string"
						? body.error
						: "Nenhum provedor de IA conseguiu criar um plano",
				);
			}
			const parsed = parsePlan(body);
			if (!parsed) throw new Error("A IA devolveu um plano inválido");
			setPlan(parsed);
			setTarget({ projectId, sceneId });
		} catch (error) {
			toast.error("Falha ao planejar a edição", {
				description: error instanceof Error ? error.message : undefined,
			});
		} finally {
			setIsPlanning(false);
		}
	};

	const applyPlan = async () => {
		if (!plan || plan.commands.length === 0 || !target) return;
		if (editor.project.getActiveOrNull()?.metadata.id !== target.projectId ||
			editor.scenes.getActiveSceneOrNull()?.id !== target.sceneId) {
			setPlan(null);
			toast.error("O projeto ou a cena mudou. Monte o plano novamente.");
			return;
		}
		setIsApplying(true);
		try {
			const sessionId = getAutomationSessionId();
			await enqueueAndWait({
				sessionId,
				command: { type: "apply_plan", payload: { commands: plan.commands, ...target } },
			});
			toast.success("Plano da IA aplicado", {
				description: "Confira os cortes e as legendas na timeline editável.",
			});
			setPlan(null);
		} catch (error) {
			toast.error("Falha ao aplicar o plano", {
				description: error instanceof Error ? error.message : undefined,
			});
		} finally {
			setIsApplying(false);
		}
	};

	return (
		<section className="space-y-3 rounded-lg border border-primary/20 bg-primary/5 p-3">
			<div className="flex items-start gap-2">
				<div className="rounded-md bg-primary/10 p-2 text-primary">
					<Bot className="size-4" />
				</div>
				<div>
					<h3 className="text-sm font-medium">Assistente de IA · NVIDIA / OpenAI / Ollama</h3>
					<p className="text-muted-foreground mt-0.5 text-xs leading-relaxed">
						Descreva a edição. A IA analisa os metadados da timeline e os picos de energia do áudio (sem reconhecimento de fala) para planejar cortes e HyperFrames; revise antes de aplicar. Fallback entre provedores configurados no host.
					</p>
				</div>
			</div>
			<label className="flex items-center gap-2 text-xs">
				<span className="text-muted-foreground">IA principal</span>
				<span className="text-muted-foreground text-xs">IA principal definida em Conexões (com fallback)</span>
			</label>
			<p className="text-muted-foreground text-[10px]">Configure chaves e modelos nas variáveis de ambiente do host. Nenhuma chave é enviada pelo navegador.</p>
			<Button
				type="button"
				className="w-full"
				disabled={isPlanning || isApplying}
				onClick={() => {
					const project = editor.project.getActiveOrNull();
					const scene = editor.scenes.getActiveSceneOrNull();
					if (!project || !scene || editor.timeline.getTotalDuration() <= 0) {
						toast.error("Coloque um vídeo com fala na timeline primeiro.");
						return;
					}
					setTarget({ projectId: project.metadata.id, sceneId: scene.id });
					setPlan({
						provider: "Local",
						model: "Auto Cut + transcrição",
						summary: "Remove pausas e gera legendas em português na timeline já cortada. Não precisa de um modelo de chat configurado.",
						commands: firstEditCommands(),
					});
				}}
			>
				Montar primeira edição · cortes e legendas
			</Button>
			<Textarea
				aria-label="Pedido para a IA"
				placeholder="Ex.: remova pausas e gere legendas sociais embaixo"
				value={instruction}
				onChange={(event) => {
					setInstruction(event.target.value);
					setPlan(null);
				}}
				disabled={isPlanning || isApplying}
				maxLength={2_000}
			/>
			<Button
				type="button"
				variant="outline"
				className="w-full gap-2"
				onClick={() => void createPlan({ prompt: instruction })}
				disabled={instruction.trim().length < 3 || isPlanning || isApplying}
			>
				{isPlanning ? <Spinner /> : <Sparkles className="size-4" />}
				{isPlanning ? "A IA está planejando…" : "Criar plano de edição"}
			</Button>

			{plan && (
				<div className="space-y-3 rounded-md border bg-background p-3">
					<div className="flex items-start gap-2">
						<CheckCircle2 className="text-constructive mt-0.5 size-4 shrink-0" />
						<div>
							<p className="text-xs font-medium">Plano pronto</p>
							<p className="text-muted-foreground mt-0.5 text-[11px] leading-relaxed">
								{plan.summary}
							</p>
						</div>
					</div>
					{plan.commands.length > 0 ? (
						<ol className="space-y-1.5">
							{plan.commands.map((command, index) => (
								<li
									key={`${command.type}-${index}`}
									className="flex gap-2 rounded bg-muted/60 px-2 py-1.5 text-[11px]"
								>
									<span className="text-muted-foreground tabular-nums">
										{index + 1}.
									</span>
									<span>{commandLabel(command)}</span>
								</li>
							))}
						</ol>
					) : (
						<p className="text-muted-foreground text-xs">
							Nenhuma alteração foi necessária.
						</p>
					)}
					<Button
						type="button"
						className="w-full gap-2"
						onClick={() => void applyPlan()}
						disabled={plan.commands.length === 0 || isApplying}
					>
						{isApplying ? <Spinner /> : <Play className="size-4" />}
						{isApplying ? "Aplicando…" : "Aplicar plano"}
					</Button>
					<p className="text-muted-foreground text-center text-[10px]">
						Provedor: {plan.provider || "Ollama"} · modelo: {plan.model}
					</p>
				</div>
			)}
		</section>
	);
}
