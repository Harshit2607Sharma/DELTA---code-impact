import { RepoForm } from "@/components/repo-form";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function Home() {
  return (
    <div className="flex min-h-screen flex-col animated-bg">
      <div className="floating-element float-1"></div>
      <div className="floating-element float-2"></div>
      <div className="floating-element float-3"></div>

      <div className="code-symbol symbol-1">{"{"}</div>
      <div className="code-symbol symbol-2">{"</>"}</div>
      <div className="code-symbol symbol-3">{"()"}</div>
      <div className="code-symbol symbol-4">{";"}</div>

      <main className="flex-grow flex flex-col items-center justify-center p-6 relative z-10">
        <div className="w-full max-w-lg">
          <div className="text-center mb-8">
            <div className="inline-block p-3 rounded-full bg-primary/10 mb-4">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                className="w-10 h-10 text-primary"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="3" />
                <path d="M12 3v3M12 18v3M3 12h3M18 12h3" />
                <path d="m5.6 5.6 2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
              </svg>
            </div>
            <h1 className="text-5xl font-bold tracking-tight text-foreground">
              DELTA
            </h1>
            <p className="mt-3 text-lg text-muted-foreground">
              Graph-driven impact analysis for evolving codebases
            </p>
          </div>

          <Card className="border shadow-lg backdrop-blur-sm bg-card/95">
            <CardHeader className="space-y-1">
              <CardTitle className="text-2xl">Analyze a repository</CardTitle>
            </CardHeader>
            <CardContent>
              <RepoForm />
            </CardContent>
          </Card>
        </div>
      </main>

      <footer className="p-4 text-center text-sm text-muted-foreground relative z-10">
        © {new Date().getFullYear()} DELTA
      </footer>
    </div>
  );
}
