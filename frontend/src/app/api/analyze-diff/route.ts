import { NextResponse } from 'next/server'

export async function POST(request: Request) {
  try {
    const data = await request.json()
    const { repo_url, changed_files } = data

    // Validate that changed_files is a non-empty array
    if (!repo_url || !changed_files || !Array.isArray(changed_files) || changed_files.length === 0) {
      return NextResponse.json(
        { success: false, message: 'repo_url and at least one changed_files path are required.' },
        { status: 400 }
      )
    }

    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'

    const response = await fetch(`${backendUrl}/analyze-diff`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repo_url, changed_files }),
    })

    if (!response.ok) {
      throw new Error(`Backend returned ${response.status}`)
    }

    const result = await response.json()

    return NextResponse.json({
      success: result.success,
      message: result.message || 'Impact analysis started.',
    })
  } catch (error) {
    console.error('Error starting impact analysis:', error)
    return NextResponse.json(
      { success: false, message: 'Failed to start impact analysis. Please try again.' },
      { status: 500 }
    )
  }
}
