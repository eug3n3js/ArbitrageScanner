"use client"

import { useEffect } from "react"
import { useRouter, useParams } from "next/navigation"
import { Navbar } from "@/components/navbar"
import { useAuth } from "@/components/auth-provider"
import { AuthProvider } from "@/components/auth-provider"
import { ArbitrageDetail } from "@/components/arbitrage-detail"

export default function ArbitrageDetailPage() {
  return (
    <AuthProvider>
      <ArbitrageDetailPageContent />
    </AuthProvider>
  )
}

function ArbitrageDetailPageContent() {
  const { user, isLoading } = useAuth()
  const router = useRouter()
  const params = useParams()
  const id = params.id as string

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/")
    }
  }, [user, isLoading, router])

  if (isLoading) {
    return (
      <div className="min-h-screen flex flex-col">
        <Navbar />
        <main className="flex-1 container mx-auto p-4">
          <div className="flex justify-center items-center h-full">
            <p>Loading...</p>
          </div>
        </main>
      </div>
    )
  }

  if (!user) {
    return null
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1 container mx-auto p-4">
        <div className="max-w-4xl mx-auto">
          <ArbitrageDetail id={id} />
        </div>
      </main>
    </div>
  )
}
