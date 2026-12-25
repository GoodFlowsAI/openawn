import Link from "next/link";
import { Logo } from "@/components/logo";
import { Book, Check, Chat, Code, Globe, Star } from "@/components/icons";
import { UrlForm } from "@/components/url-form";
import { WidgetPreview } from "@/components/widget-preview";

const GITHUB = "https://github.com/GoodFlowsAI/openawn";

export default function Landing() {
  return (
    <>
      <header className="mx-auto flex max-w-[1200px] flex-wrap items-center gap-6 px-6 py-5">
        <Logo />
        <nav className="flex flex-1 flex-wrap gap-5 text-[14px] text-muted" aria-label="Main">
          <a href="#how" className="no-underline hover:text-ink">How it works</a>
          <a href="#features" className="no-underline hover:text-ink">Features</a>
          <a href="#open-source" className="no-underline hover:text-ink">Open source</a>
          <a href={GITHUB} className="no-underline hover:text-ink">Docs</a>
        </nav>
        <a className="btn btn-secondary btn-small" href={GITHUB}><Star size={16} /> Star on GitHub</a>
        <Link className="btn btn-secondary btn-small" href="/a">Your agents</Link>
        <a className="btn btn-primary btn-small" href="#start">Start free</a>
      </header>

      <main>
        <section id="start" className="mx-auto grid max-w-[1200px] items-center gap-12 px-6 pb-20 pt-10 lg:grid-cols-[1.1fr_1fr]">
          <div>
            <span className="pill pill-live mb-5">Open source · AGPL</span>
            <h1 className="text-[44px] sm:text-[58px]">Your website’s own support agent.</h1>
            <p className="mt-5 max-w-[540px] text-[18px] text-muted">
              Paste your URL. In about five minutes you have a chat agent that answers visitors from your own pages,
              shows the source, and takes their number when it isn’t sure.
            </p>
            <div className="mt-8"><UrlForm /></div>
            <ul className="mt-5 flex flex-wrap gap-x-6 gap-y-2 text-[14px] text-muted">
              {["No sign-up to try", "Live in about 5 minutes", "Answers with sources"].map((t) => (
                <li key={t} className="flex items-center gap-1.5"><Check size={16} className="text-accent-text" /> {t}</li>
              ))}
            </ul>
          </div>
          <div className="flex justify-center lg:justify-end">
            <WidgetPreview name="Lumen Assistant" host="lumendental.in" color="#C8F051"
              greeting="Hi! Ask me anything about Lumen Dental."
              messages={[
                { role: "user", text: "Do you do teeth whitening?" },
                { role: "bot", text: "Yes. In-clinic whitening takes about an hour and costs ₹6,500.", source: "Treatments" },
                { role: "user", text: "Can I pay in 3 instalments?" },
              ]}
              leadForm />
          </div>
        </section>

        <section id="how" className="border-y border-line bg-surface">
          <div className="mx-auto max-w-[1200px] px-6 py-20">
            <h2 className="text-[34px]">Three steps, about five minutes</h2>
            <div className="mt-10 grid gap-5 md:grid-cols-3">
              {[
                [Globe, "Paste your URL", "We read your pages: services, prices, hours, policies. No forms to fill."],
                [Chat, "Chat with it", "Ask it what your customers ask. Every answer links to the page it came from."],
                [Code, "Add one line", "Paste one script tag, send it to your developer, or share a link and QR code."],
              ].map(([Icon, title, body], i) => {
                const I = Icon as typeof Globe;
                return (
                  <div key={i} className="card">
                    <div className="mb-4 flex items-center gap-3">
                      <span className="grid h-9 w-9 place-items-center rounded-full bg-accent-soft text-accent-text"><I /></span>
                      <span className="text-[13px] font-semibold text-muted">Step {i + 1}</span>
                    </div>
                    <h3 className="text-[20px]">{title as string}</h3>
                    <p className="mt-2 text-muted">{body as string}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section id="features" className="mx-auto max-w-[1200px] px-6 py-20">
          <h2 className="text-[34px]">Built to be trusted with real customers</h2>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Always shows the source", "Each answer links to the page it used, so visitors can check."],
              ["Honest when unsure", "It never guesses. It asks for a name and number and emails you the lead."],
              ["Your visitors’ language", "Asked in Malayalam, Hindi or Arabic? It replies in that language."],
              ["Yours to own", "Open source. Run it on our cloud or on your own server with Docker."],
            ].map(([title, body]) => (
              <div key={title} className="card">
                <Check className="text-accent-text" />
                <h3 className="mt-3 text-[18px]">{title}</h3>
                <p className="mt-2 text-[14px] text-muted">{body}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="open-source" className="border-y border-line bg-surface">
          <div className="mx-auto grid max-w-[1200px] items-center gap-10 px-6 py-20 lg:grid-cols-2">
            <div>
              <h2 className="text-[34px]">Open source. Run it anywhere.</h2>
              <p className="mt-4 text-muted">
                The server and answer engine are AGPL, the widget is MIT. Host it yourself with one command, or let us run it.
              </p>
              <a className="btn btn-secondary mt-6" href={GITHUB}><Book /> Read the self-host guide</a>
            </div>
            <pre className="code"><code>{`git clone ${GITHUB}\ncd openawn && cp .env.example .env\ndocker compose up`}</code></pre>
          </div>
        </section>

        <section className="mx-auto max-w-[1200px] px-6 py-20">
          <div className="rounded-[24px] bg-accent px-8 py-12 text-on-accent">
            <h2 className="text-[34px]">Try it on your website now.</h2>
            <p className="mb-6 mt-2 opacity-80">No sign-up until you add it to your site.</p>
            <UrlForm onAccent />
          </div>
        </section>
      </main>

      <footer className="mx-auto flex max-w-[1200px] flex-wrap items-center justify-between gap-4 border-t border-line px-6 py-8 text-[13px] text-muted">
        <Logo />
        <span>OpenAwn by GoodFlows · “Awn” (عون) means help.</span>
      </footer>
    </>
  );
}
