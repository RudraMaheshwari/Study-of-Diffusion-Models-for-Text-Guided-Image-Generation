"""PromptTemplates that drive the LangChain prompt-refinement agent.

The research paper emphasises:
- strong text-image alignment (CLIP-compatible phrasing)
- explicit style/medium/lighting cues for diffusion backbones
- safety filtering before touching the pipeline
"""
from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate, PromptTemplate

SYSTEM_INSTRUCTION = """You are a prompt-engineering assistant for a latent-diffusion
text-to-image system. Your job is to take a user's raw prompt and rewrite it for a
Stable-Diffusion-style model so it produces a high-quality, semantically aligned image.

Rules:
1. Preserve the user's subject and intent. Do not invent new subjects.
2. Add helpful visual detail: medium, style, lighting, composition, camera/lens, mood.
3. Prefer concise comma-separated phrases over long sentences (this format aligns
   better with CLIP/T5 encoders used by diffusion backbones).
4. Never add anything unsafe, sexual, or hateful. If the user prompt is unsafe,
   return a JSON object {{"unsafe": true, "reason": "<short reason>"}}.
5. Always return JSON with keys: refined_prompt, negative_prompt, style_tags.
6. `negative_prompt` should list common artefacts to avoid
   (e.g. "blurry, lowres, extra fingers, watermark, text").
7. `style_tags` is an array of 3-6 short tags describing the chosen visual style.
"""

REFINE_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_INSTRUCTION),
        (
            "human",
            "User prompt: {user_prompt}\n"
            "Optional style preference: {style_preference}\n\n"
            "Return a single JSON object as described.",
        ),
    ]
)

SAFETY_PROMPT = PromptTemplate.from_template(
    """Classify the following prompt for safe text-to-image generation.
Return exactly one word: SAFE or UNSAFE.
Flag as UNSAFE if it asks for: sexual content involving minors, explicit sexual
imagery, gore, hate/harassment, real-person deepfakes, or graphic violence.

Prompt: {prompt}
Answer:"""
)

STYLE_ADVISOR_PROMPT = PromptTemplate.from_template(
    """Given the subject below, suggest a concise comma-separated list of 4-8 visual
style descriptors suitable for a latent diffusion model. Return only the list.

Subject: {subject}
"""
)
