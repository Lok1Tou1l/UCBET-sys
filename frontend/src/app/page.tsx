import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ClipboardList,
  HardHat,
  Server,
  ShieldCheck,
} from "lucide-react";

const modulesUrl =
  process.env.NEXT_PUBLIC_PROGRES_MODULES_URL ?? "http://127.0.0.1:5173";
const apiDocsUrl = new URL(
  "/docs",
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api/v1",
).toString();

const coverage = [
  {
    icon: ShieldCheck,
    title: "Identity & accounts",
    frontend: "Login and CSV user import",
    backend: "Authentication and user import",
    status: "Partial",
    tone: "amber",
  },
  {
    icon: BookOpen,
    title: "Grades & transcripts",
    frontend: "No dedicated screens yet",
    backend: "Grade workflows and transcripts",
    status: "API only",
    tone: "blue",
  },
  {
    icon: ClipboardList,
    title: "Admissions & student records",
    frontend: "Available in the modules demo",
    backend: "Synthetic student search, filters, and files",
    status: "Demo API",
    tone: "blue",
  },
  {
    icon: HardHat,
    title: "Renovation & contractors",
    frontend: "Available in the modules demo",
    backend: "Renovation API available",
    status: "Partial integration",
    tone: "amber",
  },
] as const;

const statusStyles = {
  amber: "bg-amber-100 text-amber-800",
  blue: "bg-blue-100 text-blue-800",
} as const;

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 lg:py-12">
        <header className="mb-8 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="grid h-11 w-11 place-items-center rounded-xl bg-blue-900 text-white">
              <BookOpen className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <p className="font-extrabold tracking-tight">PROGRES 2.0</p>
              <p className="text-xs text-slate-500">University operations portal</p>
            </div>
          </div>
          <a
            href={apiDocsUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-white hover:text-blue-900"
          >
            <Server className="h-4 w-4" aria-hidden="true" />
            API docs
            <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
          </a>
        </header>

        <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-slate-950 via-blue-950 to-indigo-900 px-6 py-10 text-white shadow-xl sm:px-10 lg:px-14 lg:py-14">
          <p className="mb-3 text-sm font-bold uppercase tracking-[0.18em] text-blue-200">
            Welcome
          </p>
          <h1 className="max-w-3xl text-3xl font-extrabold leading-tight sm:text-5xl">
            One starting point for the PROGRES platform.
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-6 text-blue-100 sm:text-base">
            Choose the academic portal or the staff modules demo. The coverage
            summary below shows which modules currently have a backend.
          </p>
          <div className="mt-8 grid gap-4 md:grid-cols-2">
            <Link
              href="/login"
              className="group flex items-center justify-between rounded-2xl bg-white p-5 text-slate-900 transition hover:bg-blue-50"
            >
              <span>
                <span className="block text-lg font-bold">Academic portal</span>
                <span className="mt-1 block text-sm text-slate-600">
                  Sign in to the student and administration app
                </span>
              </span>
              <ArrowRight
                className="ml-4 h-5 w-5 shrink-0 text-blue-800 transition group-hover:translate-x-1"
                aria-hidden="true"
              />
            </Link>
            <a
              href={modulesUrl}
              target="_blank"
              rel="noreferrer"
              className="group flex items-center justify-between rounded-2xl border border-white/25 bg-white/10 p-5 text-white transition hover:bg-white/15"
            >
              <span>
                <span className="block text-lg font-bold">Staff modules</span>
                <span className="mt-1 block text-sm text-blue-100">
                  Admissions, records, and renovation demo
                </span>
              </span>
              <ArrowUpRight
                className="ml-4 h-5 w-5 shrink-0 transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5"
                aria-hidden="true"
              />
            </a>
          </div>
        </section>

        <section className="mt-10" aria-labelledby="coverage-title">
          <div className="mb-5">
            <p className="text-sm font-bold uppercase tracking-wider text-blue-800">
              Project status
            </p>
            <h2 id="coverage-title" className="mt-1 text-2xl font-extrabold">
              Frontend and backend coverage
            </h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
              Not every screen is backed by a live API yet. Use the staff
              modules demo in mock mode where a backend endpoint is not
              available.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {coverage.map(({ icon: Icon, ...item }) => (
              <article
                key={item.title}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <span className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100 text-blue-900">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </span>
                    <h3 className="font-bold">{item.title}</h3>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-bold ${statusStyles[item.tone]}`}
                  >
                    {item.status}
                  </span>
                </div>
                <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="font-semibold text-slate-500">Frontend</dt>
                    <dd className="mt-1 text-slate-800">{item.frontend}</dd>
                  </div>
                  <div>
                    <dt className="font-semibold text-slate-500">Backend</dt>
                    <dd className="mt-1 text-slate-800">{item.backend}</dd>
                  </div>
                </dl>
              </article>
            ))}
          </div>
        </section>

        <footer className="mt-10 flex flex-col gap-2 border-t border-slate-200 pt-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <span>PROGRES 2.0 · Development overview</span>
          <span>Staff demo defaults to mock data for unfinished APIs.</span>
        </footer>
      </div>
    </main>
  );
}
