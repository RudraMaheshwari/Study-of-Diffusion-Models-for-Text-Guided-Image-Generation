"use client";

import { useState } from "react";
import {
  EnhancedPromptPayload,
  GenerationResponse,
  enhancePrompt,
  generateImage,
  pollGeneration,
  resolveImageUrl,
} from "@/lib/api";

interface Props {
  onGenerated?: (g: GenerationResponse) => void;
}

const DEFAULTS = {
  steps: 8,
  guidance: 1.5,
  width: 512,
  height: 512,
};

export default function GenerationForm({ onGenerated }: Props) {
  const [prompt, setPrompt] = useState("");
  const [stylePreference, setStylePreference] = useState("");
  const [steps, setSteps] = useState(DEFAULTS.steps);
  const [guidance, setGuidance] = useState(DEFAULTS.guidance);
  const [width, setWidth] = useState(DEFAULTS.width);
  const [height, setHeight] = useState(DEFAULTS.height);
  const [seed, setSeed] = useState<string>("");
  const [refine, setRefine] = useState(true);

  const [enhancing, setEnhancing] = useState(false);
  const [enhanced, setEnhanced] = useState<EnhancedPromptPayload | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<GenerationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handlePreview() {
    setError(null);
    if (!prompt.trim()) return;
    setEnhancing(true);
    try {
      const r = await enhancePrompt(prompt, stylePreference || undefined);
      setEnhanced(r);
    } catch (e: any) {
      setError(e.message || "failed to refine prompt");
    } finally {
      setEnhancing(false);
    }
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!prompt.trim()) return;
    setSubmitting(true);
    setResult(null);
    try {
      const pending = await generateImage({
        prompt,
        style_preference: stylePreference || undefined,
        steps,
        guidance_scale: guidance,
        width,
        height,
        seed: seed ? Number(seed) : undefined,
        refine_prompt: refine,
      });
      setResult(pending);
      const final = await pollGeneration(pending.id, {
        intervalMs: 1500,
        onTick: (g) => setResult(g),
      });
      setResult(final);
      onGenerated?.(final);
      if (final.status === "failed") {
        setError("generation failed");
      }
    } catch (e: any) {
      setError(e.message || "generation failed");
    } finally {
      setSubmitting(false);
    }
  }

  const imageUrl = resolveImageUrl(result?.image_url);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,480px)]">
      <form onSubmit={handleGenerate} className="panel space-y-5">
        <div>
          <label className="label">Prompt</label>
          <textarea
            className="textarea"
            placeholder="a serene mountain lake at sunrise, cinematic lighting"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            required
          />
        </div>

        <div>
          <label className="label">Style preference (optional)</label>
          <input
            className="input"
            placeholder="e.g. studio ghibli, cyberpunk, oil painting"
            value={stylePreference}
            onChange={(e) => setStylePreference(e.target.value)}
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="label">Steps ({steps})</label>
            <input
              type="range"
              min={1}
              max={12}
              value={steps}
              onChange={(e) => setSteps(Number(e.target.value))}
              className="w-full accent-accent-500"
            />
          </div>
          <div>
            <label className="label">Guidance ({guidance.toFixed(1)})</label>
            <input
              type="range"
              min={0}
              max={20}
              step={0.5}
              value={guidance}
              onChange={(e) => setGuidance(Number(e.target.value))}
              className="w-full accent-accent-500"
            />
          </div>
          <div>
            <label className="label">Width</label>
            <select
              className="select"
              value={width}
              onChange={(e) => setWidth(Number(e.target.value))}
            >
              {[384, 512, 640, 768].map((w) => (
                <option key={w} value={w}>{w}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Height</label>
            <select
              className="select"
              value={height}
              onChange={(e) => setHeight(Number(e.target.value))}
            >
              {[384, 512, 640, 768].map((h) => (
                <option key={h} value={h}>{h}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Seed (optional)</label>
            <input
              className="input"
              inputMode="numeric"
              placeholder="random"
              value={seed}
              onChange={(e) => setSeed(e.target.value.replace(/[^0-9]/g, ""))}
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-sm text-gray-300">
          <input
            type="checkbox"
            checked={refine}
            onChange={(e) => setRefine(e.target.checked)}
            className="h-4 w-4 accent-accent-500"
          />
          Refine my prompt with Gemini before generating
        </label>

        <div className="flex flex-wrap gap-3 pt-2">
          <button type="submit" className="btn-primary" disabled={submitting || !prompt.trim()}>
            {submitting ? "Generating…" : "Generate image"}
          </button>
          <button
            type="button"
            className="btn-ghost"
            onClick={handlePreview}
            disabled={enhancing || !prompt.trim()}
          >
            {enhancing ? "Refining…" : "Preview refined prompt"}
          </button>
        </div>

        {error && (
          <div className="rounded-lg border border-red-800 bg-red-950/40 p-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {enhanced && (
          <div className="mt-2 space-y-2 rounded-lg border border-ink-700 bg-ink-900/60 p-4 text-sm">
            <div>
              <div className="label">Refined prompt</div>
              <div className="text-gray-200">{enhanced.refined_prompt}</div>
            </div>
            <div>
              <div className="label">Negative prompt</div>
              <div className="text-gray-400">{enhanced.negative_prompt}</div>
            </div>
            {enhanced.style_tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {enhanced.style_tags.map((t) => (
                  <span key={t} className="tag">{t}</span>
                ))}
              </div>
            )}
          </div>
        )}
      </form>

      <div className="panel flex min-h-[420px] flex-col">
        <div className="mb-3 flex items-center justify-between">
          <span className="text-sm font-medium text-gray-200">Result</span>
          {result && (
            <span className="text-xs text-gray-500">
              {result.duration_ms ? `${result.duration_ms} ms` : ""} · seed {result.seed}
            </span>
          )}
        </div>
        <div className="flex flex-1 items-center justify-center overflow-hidden rounded-xl border border-dashed border-ink-600 bg-ink-900">
          {submitting && <div className="text-sm text-gray-500 animate-pulse">Generating…</div>}
          {!submitting && imageUrl && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={imageUrl} alt={result?.refined_prompt || result?.original_prompt || ""}
                 className="max-h-[600px] w-auto object-contain" />
          )}
          {!submitting && !imageUrl && (
            <div className="px-6 text-center text-sm text-gray-500">
              Your generated image will appear here.
            </div>
          )}
        </div>
        {result && (
          <div className="mt-3 space-y-1 text-xs text-gray-400">
            <div><span className="text-gray-500">Refined:</span> {result.refined_prompt}</div>
            {result.style_tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {result.style_tags.map((t) => (
                  <span key={t} className="tag">{t}</span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
