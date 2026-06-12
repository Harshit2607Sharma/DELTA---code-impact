import { NextResponse } from 'next/server'

export async function POST(request: Request) {
  try {
    const data = await request.json()
    const { question, mode } = data

    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'

    const response = await fetch(`${backendUrl}/query`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ question, mode }),
    })

    if (!response.ok) {
      throw new Error(`Backend returned ${response.status}`)
    }

    const result = await response.json()

    return NextResponse.json({
      success: result.success,
      response: typeof result.response === 'object'
        ? JSON.stringify(result.response)
        : result.response || "No response received"
    })
  } catch (error) {
    console.error('Error processing query:', error)
    return NextResponse.json(
      { success: false, response: 'Sorry, I encountered an error processing your request.' },
      { status: 500 }
    )
  }
}
