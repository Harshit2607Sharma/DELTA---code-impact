import { NextResponse } from 'next/server'

export async function GET() {
  try {
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'
    
    const response = await fetch(`${backendUrl}/build-status`, {
      cache: 'no-store' // Disable caching for this request
    })
    
    if (!response.ok) {
      throw new Error(`Backend returned ${response.status}`)
    }
    
    const result = await response.json()
    return NextResponse.json(result)
  } catch (error) {
    console.error('Error checking build status:', error)
    return NextResponse.json(
      { 
        in_progress: false, 
        success: false, 
        message: 'Failed to check build status' 
      },
      { status: 500 }
    )
  }
}