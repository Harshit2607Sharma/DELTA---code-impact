"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import * as z from "zod"

import { Button } from "@/components/ui/button"
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Textarea } from "@/components/ui/textarea"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Progress } from "@/components/ui/progress"

const formSchema = z.object({
  repoUrl: z
    .string()
    .min(5, { message: "Repository URL must be at least 5 characters." })
    .refine(
      (value) => value.includes("github.com/") || value.startsWith("/"),
      { message: "Please enter a valid GitHub URL or local path." }
    ),
  changedFiles: z.string().optional(),
})

type Mode = "full" | "impact"

export function RepoForm() {
  const [mode, setMode] = useState<Mode>("full")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [buildStatus, setBuildStatus] = useState<{
    inProgress: boolean
    message: string
    success: boolean
  }>({ inProgress: false, message: "", success: false })

  const router = useRouter()

  const form = useForm<z.infer<typeof formSchema>>({
    resolver: zodResolver(formSchema),
    defaultValues: { repoUrl: "", changedFiles: "" },
  })

  useEffect(() => {
    let interval: NodeJS.Timeout | null = null
    if (buildStatus.inProgress) {
      interval = setInterval(async () => {
        try {
          const response = await fetch("/api/build-status")
          const data = await response.json()
          setBuildStatus({ inProgress: data.in_progress, message: data.message, success: data.success })
          if (!data.in_progress && data.success) {
            if (interval) clearInterval(interval)
            router.push(`/chat?mode=${mode}`)
          } else if (!data.in_progress && !data.success) {
            setError(data.message)
            setIsSubmitting(false)
            if (interval) clearInterval(interval)
          }
        } catch (error) {
          console.error("Error checking build status:", error)
          if (interval) clearInterval(interval)
        }
      }, 2000)
    }
    return () => { if (interval) clearInterval(interval) }
  }, [buildStatus.inProgress, router, mode])

  async function onSubmit(values: z.infer<typeof formSchema>) {
    setIsSubmitting(true)
    setError(null)

    try {
      if (mode === "full") {
        const response = await fetch("/api/submit-repo", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: values.repoUrl }),
        })
        const data = await response.json()
        if (data.success) {
          setBuildStatus({ inProgress: true, message: "Building dependency graph…", success: false })
        } else {
          setError(data.message || "Failed to submit repository")
          setIsSubmitting(false)
        }
      } else {
        if (!values.changedFiles || values.changedFiles.trim() === "") {
          setError("Please enter at least one changed file path.")
          setIsSubmitting(false)
          return
        }
        const changedFiles = values.changedFiles
          .split(/[\n,]+/)
          .map((f) => f.trim())
          .filter(Boolean)

        const response = await fetch("/api/analyze-diff", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ repo_url: values.repoUrl, changed_files: changedFiles }),
        })
        const data = await response.json()
        if (data.success) {
          setBuildStatus({ inProgress: true, message: "Tracing impact of changed files…", success: false })
        } else {
          setError(data.message || "Failed to start impact analysis")
          setIsSubmitting(false)
        }
      }
    } catch {
      setError("Network error. Please try again.")
      setIsSubmitting(false)
    }
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 p-1">

        {/* Mode toggle */}
        <div className="flex rounded-lg border border-gray-200 dark:border-gray-700 overflow-hidden shadow-sm">
          <button
            type="button"
            onClick={() => { setMode("full"); setError(null) }}
            className={`flex-1 py-2 text-sm font-medium transition-colors ${
              mode === "full"
                ? "bg-primary text-primary-foreground"
                : "bg-card text-muted-foreground hover:bg-secondary/50"
            }`}
          >
            Full Analysis
          </button>
          <button
            type="button"
            onClick={() => { setMode("impact"); setError(null) }}
            className={`flex-1 py-2 text-sm font-medium transition-colors ${
              mode === "impact"
                ? "bg-primary text-primary-foreground"
                : "bg-card text-muted-foreground hover:bg-secondary/50"
            }`}
          >
            Impact Analysis
          </button>
        </div>

        <p className="text-xs text-muted-foreground -mt-2">
          {mode === "full"
            ? "Builds the full dependency graph of the entire repository."
            : "Builds only the subgraph of affected files — finds what breaks downstream."}
        </p>

        {/* Repo URL */}
        <FormField
          control={form.control}
          name="repoUrl"
          render={({ field }) => (
            <FormItem>
              <FormLabel className="text-foreground font-medium">
                GitHub Repository URL or Local Path
              </FormLabel>
              <FormControl>
                <Textarea
                  placeholder="https://github.com/username/repository or /local/path/to/repo"
                  className="resize-none min-h-[80px] bg-white dark:bg-gray-900 border-gray-300 dark:border-gray-700 focus:border-primary focus:ring-primary shadow-sm"
                  disabled={isSubmitting || buildStatus.inProgress}
                  {...field}
                />
              </FormControl>
              <FormMessage className="font-medium" />
            </FormItem>
          )}
        />

        {/* Changed files — impact mode only */}
        {mode === "impact" && (
          <FormField
            control={form.control}
            name="changedFiles"
            render={({ field }) => (
              <FormItem>
                <FormLabel className="text-foreground font-medium">
                  Changed File Paths
                </FormLabel>
                <FormControl>
                  <Textarea
                    placeholder={"src/auth/login.py\nsrc/utils/token.py\n\nOne path per line or comma-separated."}
                    className="resize-none min-h-[120px] bg-white dark:bg-gray-900 border-gray-300 dark:border-gray-700 focus:border-primary focus:ring-primary shadow-sm font-mono text-xs"
                    disabled={isSubmitting || buildStatus.inProgress}
                    {...field}
                  />
                </FormControl>
                <p className="text-xs text-muted-foreground mt-1">
                  Paths relative to the repository root.
                </p>
                <FormMessage className="font-medium" />
              </FormItem>
            )}
          />
        )}

        {error && (
          <Alert variant="destructive" className="border-2">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {buildStatus.inProgress && (
          <div className="space-y-4 bg-secondary/50 p-3 rounded-md border border-gray-200 dark:border-gray-800">
            <Progress value={30} className="animate-pulse" />
            <p className="text-center text-sm text-gray-600 dark:text-gray-300 font-medium">
              {buildStatus.message || "Analysing…"}
            </p>
          </div>
        )}

        <Button
          type="submit"
          className="w-full font-medium shadow-md hover:shadow-lg transition-all"
          disabled={isSubmitting || buildStatus.inProgress}
        >
          {isSubmitting || buildStatus.inProgress ? (
            <span className="flex items-center">
              <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              {buildStatus.inProgress
                ? mode === "impact" ? "Tracing Impact…" : "Building Dependency Graph…"
                : "Submitting…"}
            </span>
          ) : mode === "full" ? "Run Full Analysis" : "Run Impact Analysis"}
        </Button>
      </form>
    </Form>
  )
}
