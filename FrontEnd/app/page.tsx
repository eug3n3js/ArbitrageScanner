import { Navbar } from "@/components/navbar"
import { AuthProvider } from "@/components/auth-provider"
import Link from "next/link"
import { Button } from "@/components/ui/button"

export default function Home() {
  return (
    <AuthProvider>
      <div className="min-h-screen flex flex-col">
        <Navbar />
        <main className="flex-1 container mx-auto p-4">
          <div className="flex flex-col justify-center items-center h-full max-w-2xl mx-auto text-center">
            <h1 className="text-4xl font-bold mb-4">Arbitrage Trading Platform</h1>
            <p className="text-xl text-muted-foreground mb-8">
              Monitor and execute arbitrage opportunities in real-time
            </p>

            <div className="grid gap-4 w-full max-w-md">
              <Link href="/arbitrage">
                <Button className="w-full" size="lg">
                  View Arbitrage Opportunities
                </Button>
              </Link>
              <Link href="/settings">
                <Button className="w-full" variant="outline" size="lg">
                  Configure Settings
                </Button>
              </Link>
            </div>
          </div>
        </main>
      </div>
    </AuthProvider>
  )
}
