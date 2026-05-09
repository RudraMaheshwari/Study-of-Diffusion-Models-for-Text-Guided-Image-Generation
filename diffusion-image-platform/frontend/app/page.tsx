import GenerationForm from "@/components/GenerationForm";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h1 className="text-3xl font-semibold tracking-tight">Text → Image</h1>
        <p className="max-w-2xl text-sm text-gray-400">
          Type a prompt. Gemini rewrites it for a latent-diffusion backbone, then
          Stable Diffusion generates your image. Tune steps, guidance, and resolution
          on the right.
        </p>
      </section>
      <GenerationForm />
    </div>
  );
}
