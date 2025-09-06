"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { Navbar } from "@/components/navbar"
import { ArbitrageList } from "@/components/arbitrage-list"
import { useAuth } from "@/components/auth-provider"
import { AuthProvider } from "@/components/auth-provider"

export default function ArbitragePage() {
  return (
    <AuthProvider>
      <ArbitragePageContent />
    </AuthProvider>
  )
}

function ArbitragePageContent() {
  const { user, isLoading } = useAuth()
  const router = useRouter()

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
          <h1 className="text-3xl font-bold mb-6">Arbitrage Opportunities</h1>
          <ArbitrageList />
        </div>
      </main>
    </div>
  )
}
