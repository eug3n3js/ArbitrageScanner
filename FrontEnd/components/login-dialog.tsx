"use client"

import type React from "react"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAuth } from "@/components/auth-provider"
import { Loader2 } from "lucide-react"
import { Alert, AlertDescription } from "@/components/ui/alert"

interface LoginDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function LoginDialog({ open, onOpenChange }: LoginDialogProps) {
  const { login } = useAuth()
  const [isLoading, setIsLoading] = useState(false)
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [usernameError, setUsernameError] = useState("")
  const [passwordError, setPasswordError] = useState("")
  const [connectionError, setConnectionError] = useState("")
  const [generalError, setGeneralError] = useState("")

  function validateForm() {
    let isValid = true

    // Reset errors
    setUsernameError("")
    setPasswordError("")
    setConnectionError("")
    setGeneralError("")

    // Validate username
    if (!username) {
      setUsernameError("Username is required")
      isValid = false
    } else if (username.length < 1 || username.length > 20) {
      setUsernameError("Username must be between 1 and 20 characters")
      isValid = false
    }

    // Validate password
    if (!password) {
      setPasswordError("Password is required")
      isValid = false
    } else if (password.length < 6) {
      setPasswordError("Password must be at least 6 characters")
      isValid = false
    }

    return isValid
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    setIsLoading(true)
    setConnectionError("")
    setGeneralError("")

    try {
      await login(username, password)

      onOpenChange(false)
      // Reset form
      setUsername("")
      setPassword("")
    } catch (error: any) {
      console.error("Login error:", error)

      // Check if it's a connection error
      if (error.message && error.message.includes("Cannot connect to the server")) {
        setConnectionError("Cannot connect to the server. Please check your network connection and server status.")
      } else if (error.status === 401) {
        setGeneralError("Invalid username or password. Please try again.")
      } else if (error.status === 422) {
        setGeneralError("Invalid input format. Please check your username and password.")
      } else {
        setGeneralError(error.message || "Login failed. Please try again.")
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="sm:max-w-[425px]">
          <DialogHeader>
            <DialogTitle>Login</DialogTitle>
            <DialogDescription>Enter your credentials to access your account.</DialogDescription>
          </DialogHeader>

          {connectionError && (
              <Alert variant="destructive" className="mb-4">
                <AlertDescription>{connectionError}</AlertDescription>
              </Alert>
          )}

          {generalError && (
              <Alert variant="destructive" className="mb-4">
                <AlertDescription>{generalError}</AlertDescription>
              </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <Input
                  id="username"
                  placeholder="Enter your username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
              />
              {usernameError && <p className="text-sm text-red-500">{usernameError}</p>}
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                  id="password"
                  type="password"
                  placeholder="••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
              />
              {passwordError && <p className="text-sm text-red-500">{passwordError}</p>}
            </div>
            <DialogFooter>
              <Button type="submit" disabled={isLoading} className="w-full">
                {isLoading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Logging in...
                    </>
                ) : (
                    "Login"
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
  )
}
