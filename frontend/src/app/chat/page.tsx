"use client"

import { useState, useRef, useEffect, Suspense } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"

type Message = {
  role: "user" | "assistant"
  content: string
}

// Starter questions shown on empty state — different per mode
const FULL_STARTERS = [
  "Which functions call authenticate()?",
  "Show all classes that inherit from BaseModel.",
  "What does the process_request function do?",
  "List every file that imports utils.py.",
]

const IMPACT_STARTERS = [
  "What functions are affected by the changed files?",
  "Show the blast radius of these changes.",
  "Which classes break if I modify this file?",
  "Trace all downstream dependencies of the modified functions.",
]

function ChatContent() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const router = useRouter()
  const searchParams = useSearchParams()

  // Read mode from URL: /chat?mode=impact or /chat?mode=full
  const mode = searchParams.get("mode") === "impact" ? "impact" : "full"
  const starters = mode === "impact" ? IMPACT_STARTERS : FULL_STARTERS

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  async function handleSendMessage(e: React.FormEvent, overrideInput?: string) {
    e.preventDefault()

    const question = overrideInput ?? input
    if (!question.trim() || isLoading) return

    const userMessage: Message = { role: "user", content: question }
    setMessages(prev => [...prev, userMessage])
    setInput("")
    setIsLoading(true)

    try {
      const response = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // Pass mode so the backend can pick the right system prompt
        body: JSON.stringify({ question, mode }),
      })

      const data = await response.json()

      if (response.ok) {
        let content = data.response
        if (typeof content === "object") {
          content = JSON.stringify(content, null, 2)
        }
        setMessages(prev => [...prev, { role: "assistant", content: String(content) }])
      } else {
        setMessages(prev => [...prev, { role: "assistant", content: "Sorry, I encountered an error processing your request." }])
      }
    } catch {
      setMessages(prev => [...prev, { role: "assistant", content: "Network error. Please try again." }])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-screen bg-background">

      {/* Header */}
      <header className="bg-secondary/30 border-b py-4 px-6 shadow-sm">
        <div className="max-w-5xl mx-auto flex justify-between items-center">
          <div className="flex items-center gap-3">
            <div className="bg-primary/10 p-1.5 rounded-md">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                className="w-5 h-5 text-primary"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="3" />
                <path d="M12 3v3M12 18v3M3 12h3M18 12h3" />
                <path d="m5.6 5.6 2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
              </svg>
            </div>
            <div>
              <h1 className="text-xl font-semibold text-foreground leading-none">DELTA</h1>
              {/* Mode badge */}
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full mt-1 inline-block ${
                mode === "impact"
                  ? "bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-300"
                  : "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300"
              }`}>
                {mode === "impact" ? "Impact Analysis" : "Full Analysis"}
              </span>
            </div>
          </div>

          <Button
            variant="default"
            onClick={() => router.push("/")}
            className="bg-primary hover:bg-primary/90 text-primary-foreground font-medium shadow"
          >
            <svg
              className="mr-2 h-4 w-4"
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M3 3h18v18H3z" />
              <path d="M8 13h8M8 9h8M8 17h5" />
            </svg>
            New Repository
          </Button>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 pb-36 bg-secondary/30 relative">
        <div className="max-w-3xl mx-auto">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center text-center px-4 py-12">
              <div className="bg-primary/10 p-4 rounded-full mb-4">
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="w-10 h-10 text-primary"
                >
                  {mode === "impact" ? (
                    <>
                      <path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" />
                    </>
                  ) : (
                    <>
                      <circle cx="12" cy="12" r="10" />
                      <path d="M12 16v-4M12 8h.01" />
                    </>
                  )}
                </svg>
              </div>

              <h2 className="text-2xl font-semibold text-foreground">
                {mode === "impact"
                  ? "Ask about code impact"
                  : "Ask about your codebase"}
              </h2>
              <p className="mt-2 text-muted-foreground max-w-md">
                {mode === "impact"
                  ? "I can surface affected functions, trace dependency chains, and predict what breaks downstream when your code changes."
                  : "I can help you understand code structure, trace call paths, resolve class hierarchies, and find cross-file dependencies."}
              </p>

              {/* Starter question chips */}
              <div className="mt-6 flex flex-col gap-2 w-full max-w-md">
                {starters.map((q, i) => (
                  <button
                    key={i}
                    onClick={(e) => handleSendMessage(e as unknown as React.FormEvent, q)}
                    className="text-left text-sm px-4 py-2.5 rounded-lg border border-gray-200 dark:border-gray-700 bg-card hover:bg-secondary/50 text-muted-foreground hover:text-foreground transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((message, i) => (
                <div
                  key={i}
                  className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-lg px-4 py-3 shadow ${
                      message.role === "user"
                        ? "bg-primary text-primary-foreground rounded-tr-none"
                        : "bg-card text-card-foreground border rounded-tl-none"
                    }`}
                  >
                    <pre className="whitespace-pre-wrap font-sans">{message.content}</pre>
                  </div>
                </div>
              ))}

              {isLoading && (
                <div className="flex justify-start">
                  <div className="bg-card border rounded-lg px-4 py-3 rounded-tl-none shadow">
                    <div className="flex space-x-2">
                      <div className="w-2 h-2 rounded-full bg-primary/40 animate-bounce" style={{ animationDelay: "0ms" }}></div>
                      <div className="w-2 h-2 rounded-full bg-primary/60 animate-bounce" style={{ animationDelay: "150ms" }}></div>
                      <div className="w-2 h-2 rounded-full bg-primary/80 animate-bounce" style={{ animationDelay: "300ms" }}></div>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Floating input */}
        <div className="fixed bottom-6 left-0 right-0 px-4 max-w-3xl mx-auto">
          <form onSubmit={handleSendMessage} className="flex items-end gap-2">
            <div className="flex-1 bg-card border rounded-2xl shadow-lg overflow-hidden">
              <Textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  mode === "impact"
                    ? "Ask about impact, blast radius, or downstream breakage…"
                    : "Ask about functions, classes, call paths, dependencies…"
                }
                className="flex-1 resize-none min-h-[60px] max-h-[200px] w-full border-0 rounded-2xl bg-transparent px-4 py-3 focus-visible:ring-0 focus-visible:ring-offset-0 overflow-hidden whitespace-normal break-words"
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault()
                    if (input.trim()) handleSendMessage(e)
                  }
                }}
              />
            </div>
            <Button
              type="submit"
              disabled={isLoading || !input.trim()}
              size="icon"
              className="rounded-full w-12 h-12 flex-shrink-0 flex items-center justify-center shadow-lg"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-5 w-5"
              >
                <path d="m22 2-7 20-4-9-9-4Z" />
                <path d="M22 2 11 13" />
              </svg>
            </Button>
          </form>
        </div>
      </div>
    </div>
  )
}

// Wrap in Suspense because useSearchParams requires it in Next.js App Router
export default function ChatPage() {
  return (
    <Suspense>
      <ChatContent />
    </Suspense>
  )
}
