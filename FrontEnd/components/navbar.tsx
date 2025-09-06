"use client"

import { useState } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { Button } from "@/components/ui/button"
import { useAuth } from "@/components/auth-provider"
import { LoginDialog } from "@/components/login-dialog"
import { SignupDialog } from "@/components/signup-dialog"
import { TrendingUp, LogOut } from "lucide-react"

export function Navbar() {
    const pathname = usePathname()
    const { user, logout } = useAuth()
    // In the useState declarations, ensure we're not setting state in a way that causes loops
    const [loginOpen, setLoginOpen] = useState(false)
    const [signupOpen, setSignupOpen] = useState(false)

    return (
        <header className="border-b">
            <div className="container mx-auto flex h-16 items-center justify-between px-4">
                <div className="flex items-center gap-6">
                    <Link href="/" className="flex items-center gap-2">
                        <TrendingUp className="h-6 w-6" />
                        <span className="font-bold text-xl">ArbitrageX</span>
                    </Link>
                    {user && (
                        <nav className="flex items-center gap-4">
                            <Link
                                href="/arbitrage"
                                className={`text-sm font-medium transition-colors hover:text-primary ${
                                    pathname === "/arbitrage" ? "text-primary" : "text-muted-foreground"
                                }`}
                            >
                                Arbitrage
                            </Link>
                            <Link
                                href="/settings"
                                className={`text-sm font-medium transition-colors hover:text-primary ${
                                    pathname === "/settings" ? "text-primary" : "text-muted-foreground"
                                }`}
                            >
                                Settings
                            </Link>
                        </nav>
                    )}
                </div>
                <div className="flex items-center gap-4">
                    {user ? (
                        <div className="flex items-center gap-4">
                            <span className="text-sm text-muted-foreground">{user.username}</span>
                            <Button variant="outline" size="sm" onClick={logout}>
                                <LogOut className="h-4 w-4 mr-2" />
                                Logout
                            </Button>
                        </div>
                    ) : (
                        <>
                            <Button variant="outline" size="sm" onClick={() => setLoginOpen(true)}>
                                Login
                            </Button>
                            <Button size="sm" onClick={() => setSignupOpen(true)}>
                                Sign Up
                            </Button>
                        </>
                    )}
                </div>
            </div>
            {/* Update the LoginDialog and SignupDialog components to use proper onOpenChange handlers */}
            <LoginDialog open={loginOpen} onOpenChange={(open) => setLoginOpen(open)} />
            <SignupDialog open={signupOpen} onOpenChange={(open) => setSignupOpen(open)} />
        </header>
    )
}
