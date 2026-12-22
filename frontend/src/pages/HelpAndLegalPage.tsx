export function HelpAndLegalPage() {
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-3xl font-bold">Help, Support & Legal</h1>
      <section className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-2 text-sm text-zinc-300">
        <h2 className="text-lg font-semibold text-white">Privacy Policy (Template)</h2>
        <p>Jobora collects only the data required to provide your account, job tracker, documents, and AI requests. Optional analytics remain disabled until you consent. You can delete your account anytime from Settings.</p>
      </section>
      <section className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-2 text-sm text-zinc-300">
        <h2 className="text-lg font-semibold text-white">Terms of Service (Template)</h2>
        <p>Jobora is provided as a portfolio/MVP platform. External AI features require your own configured API keys. Legal review is required before commercial launch.</p>
      </section>
      <section className="p-5 rounded-xl bg-[#191922] border border-zinc-800 space-y-2 text-sm text-zinc-300">
        <h2 className="text-lg font-semibold text-white">Cookie & Refund Policy (Template)</h2>
        <p>Essential storage preserves your session and theme. The MVP is free with no subscriptions or hidden fees.</p>
      </section>
    </div>
  );
}
