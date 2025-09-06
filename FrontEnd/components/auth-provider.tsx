"use client"

import type React from "react"
import { createContext, useContext, useState, useEffect, useCallback, useRef } from "react"
import { authApi } from "@/lib/api"

type User = {
  id: string
  username: string
} | null

type AuthTokens = {
  access_token: string
  refresh_token: string
  token_type: string
  expiresAt?: number // We'll calculate this locally since it's not in the API response
}

type AuthContextType = {
  user: User
  login: (username: string, password: string) => Promise<void>
  signup: (username: string, password: string) => Promise<void>
  logout: () => void
  isLoading: boolean
  getAccessToken: () => string | null
  refreshAccessToken: () => Promise<boolean>
  accessToken: string | null // Expose the token directly
  tokenLastUpdated: number // Add a timestamp for when the token was last updated
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

// Token expiration time in seconds (2 minutes as per user's comment)
const TOKEN_EXPIRATION = 2 * 60
// Refresh token 1 minute before expiration as per user's comment
const REFRESH_MARGIN = 1 * 60

// Create a global token store that can be accessed outside of React components
export const TokenStore = {
  accessToken: null as string | null,
  refreshToken: null as string | null,
  expiresAt: 0,
  lastUpdated: 0,
  updateCount: 0, // Add a counter to track updates

  setTokens(accessToken: string | null, refreshToken: string | null, expiresAt = 0) {
    // Only update if the token has actually changed
    if (this.accessToken !== accessToken || this.refreshToken !== refreshToken) {
      console.log(`TokenStore: Updating tokens (${this.updateCount + 1})`)
      this.accessToken = accessToken
      this.refreshToken = refreshToken
      this.expiresAt = expiresAt
      this.lastUpdated = Date.now()
      this.updateCount++

      // Save to localStorage immediately
      this.saveToStorage()

      // Dispatch a custom event when the token changes
      if (typeof window !== "undefined") {
        try {
          const event = new CustomEvent("accessTokenChanged", {
            detail: {
              token: accessToken,
              refreshToken: refreshToken,
              expiresAt: expiresAt,
              timestamp: this.lastUpdated,
              updateCount: this.updateCount,
            },
            bubbles: true,
            cancelable: true,
          })
          window.dispatchEvent(event)
          console.log(`TokenStore: Event dispatched (update #${this.updateCount})`)
        } catch (error) {
          console.error("Error dispatching accessTokenChanged event:", error)
        }
      }
    } else {
      console.log("TokenStore: Access token unchanged, not updating")
    }
  },

  getAccessToken() {
    return this.accessToken
  },

  getRefreshToken() {
    return this.refreshToken
  },

  getExpiresAt() {
    return this.expiresAt
  },

  isExpired() {
    return this.expiresAt > 0 && Date.now() >= this.expiresAt
  },

  isExpiringSoon() {
    return this.expiresAt > 0 && Date.now() >= this.expiresAt - REFRESH_MARGIN * 1000
  },

  clear() {
    this.accessToken = null
    this.refreshToken = null
    this.expiresAt = 0
    this.lastUpdated = Date.now()
    this.updateCount++

    // Clear localStorage
    if (typeof window !== "undefined") {
      localStorage.removeItem("auth_access_token")
      localStorage.removeItem("auth_refresh_token")
      localStorage.removeItem("auth_expires_at")
      console.log("TokenStore: Cleared tokens from localStorage")
    }

    // Dispatch event for token cleared
    if (typeof window !== "undefined") {
      try {
        const event = new CustomEvent("accessTokenChanged", {
          detail: {
            token: null,
            refreshToken: null,
            expiresAt: 0,
            timestamp: this.lastUpdated,
            updateCount: this.updateCount,
          },
          bubbles: true,
          cancelable: true,
        })
        window.dispatchEvent(event)
        console.log(`TokenStore: Token cleared event dispatched (update #${this.updateCount})`)
      } catch (error) {
        console.error("Error dispatching token cleared event:", error)
      }
    }
  },

  // Save tokens to localStorage for persistence across page reloads
  saveToStorage() {
    if (typeof window !== "undefined") {
      try {
        localStorage.setItem("auth_access_token", this.accessToken || "")
        localStorage.setItem("auth_refresh_token", this.refreshToken || "")
        localStorage.setItem("auth_expires_at", this.expiresAt.toString())
        console.log("TokenStore: Saved tokens to localStorage")
      } catch (error) {
        console.error("Failed to save tokens to localStorage:", error)
      }
    }
  },

  // Load tokens from localStorage
  loadFromStorage() {
    if (typeof window !== "undefined") {
      try {
        this.accessToken = localStorage.getItem("auth_access_token")
        this.refreshToken = localStorage.getItem("auth_refresh_token")
        const expiresAt = localStorage.getItem("auth_expires_at")
        this.expiresAt = expiresAt ? Number.parseInt(expiresAt, 10) : 0

        if (this.accessToken || this.refreshToken) {
          console.log("TokenStore: Loaded tokens from localStorage")
          this.lastUpdated = Date.now()
          return true
        }
      } catch (error) {
        console.error("Failed to load tokens from localStorage:", error)
      }
    }
    return false
  },
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User>(null)
  const [tokens, setTokens] = useState<AuthTokens | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [tokenLastUpdated, setTokenLastUpdated] = useState(0)
  const accessTokenRef = useRef<string | null>(null)
  const refreshInProgressRef = useRef<boolean>(false)
  const refreshTimerRef = useRef<NodeJS.Timeout | null>(null)
  const initCompletedRef = useRef<boolean>(false)

  // Function to get stored tokens from localStorage
  const getStoredTokens = useCallback((): AuthTokens | null => {
    if (typeof window === "undefined") return null

    const storedTokens = localStorage.getItem("auth_tokens")
    if (storedTokens) {
      try {
        return JSON.parse(storedTokens)
      } catch (e) {
        console.error("Failed to parse stored tokens:", e)
        localStorage.removeItem("auth_tokens")
        return null
      }
    }
    return null
  }, [])

  // Function to store tokens in localStorage
  const storeTokens = useCallback((tokens: AuthTokens) => {
    try {
      localStorage.setItem("auth_tokens", JSON.stringify(tokens))
    } catch (e) {
      console.error("Failed to store tokens:", e)
    }
  }, [])

  // Function to remove tokens from localStorage
  const removeTokens = useCallback(() => {
    try {
      localStorage.removeItem("auth_tokens")
    } catch (e) {
      console.error("Failed to remove tokens:", e)
    }
  }, [])

  // Function to decode JWT token and extract user info
  const decodeToken = useCallback((token: string): User => {
    try {
      // For JWT tokens, we need to decode the base64 payload
      const payload = token.split(".")[1]
      const decodedPayload = JSON.parse(atob(payload))
      return {
        id: decodedPayload.sub || decodedPayload.id,
        username: decodedPayload.username,
      }
    } catch (error) {
      console.error("Failed to decode token:", error)
      return null
    }
  }, [])

  // Update the global token store and local state
  const updateAccessToken = useCallback((accessToken: string | null, refreshToken: string | null, expiresAt = 0) => {
    if (accessTokenRef.current !== accessToken) {
      // console.log(
      //   `Auth provider: Updating access token from ${accessTokenRef.current ? accessTokenRef.current.substring(0, 10) + "..." : "null"} to ${accessToken ? accessToken.substring(0, 10) + "..." : "null"}`,
      // )
      accessTokenRef.current = accessToken
      TokenStore.setTokens(accessToken, refreshToken, expiresAt)
      setTokenLastUpdated(Date.now())
    } else {
      console.log("Auth provider: Token unchanged, not updating")
    }
  }, [])

  // Update the logout function to use DELETE method
  const logout = useCallback(async () => {
    if (tokens?.refresh_token) {
      try {
        await authApi.logout(tokens.refresh_token)
      } catch (error) {
        console.error("Logout API call failed:", error)
        // Continue with local logout even if API call fails
      }
    }

    // Clear refresh timer if it exists
    if (refreshTimerRef.current != null) {
      clearTimeout(refreshTimerRef.current)
      refreshTimerRef.current = null
    }

    setUser(null)
    setTokens(null)
    updateAccessToken(null, null, 0)
    TokenStore.clear()
    removeTokens()
    console.log("User logged out successfully")
  }, [tokens, removeTokens, updateAccessToken])

  // Function to refresh the access token
  const refreshAccessToken = useCallback(async (): Promise<boolean> => {
    // Use TokenStore's refresh token if available, otherwise fall back to tokens state
    const refreshToken = TokenStore.getRefreshToken() || tokens?.refresh_token

    if (!refreshToken) {
      console.error("No refresh token available", {
        fromTokenStore: TokenStore.getRefreshToken(),
        fromLocalStorage: localStorage.getItem("auth_refresh_token"),
        fromTokensState: tokens?.refresh_token,
      })
      return false
    }

    // Prevent multiple simultaneous refresh attempts
    if (refreshInProgressRef.current) {
      console.log("Token refresh already in progress, waiting...")
      // Wait for the current refresh to complete
      let retries = 0
      while (refreshInProgressRef.current && retries < 10) {
        await new Promise((resolve) => setTimeout(resolve, 200))
        retries++
      }

      // If we still have a refresh in progress after waiting, return the current token state
      if (refreshInProgressRef.current) {
        console.log("Token refresh still in progress after waiting, using current token")
        return !!TokenStore.getAccessToken()
      }

      // If refresh completed while we were waiting, check if we have a valid token
      if (TokenStore.getAccessToken() && !TokenStore.isExpired()) {
        console.log("Token was refreshed while waiting")
        return true
      }
    }

    refreshInProgressRef.current = true
    console.log("Starting token refresh process with token:", refreshToken.substring(0, 10) + "...")

    try {
      console.log("Refreshing access token with refresh token:", refreshToken.substring(0, 10) + "...")
      const data = await authApi.refreshToken(refreshToken)

      // Only update state if the token actually changed
      const newAccessToken = data.access_token

      console.log(`New token received: ${newAccessToken.substring(0, 10)}...`)
      // console.log(`Current token: ${accessTokenRef.current ? accessTokenRef.current.substring(0, 10) + "..." : "null"}`)

      const expiresAt = Date.now() + TOKEN_EXPIRATION * 1000
      const newTokens: AuthTokens = {
        ...data,
        expiresAt: expiresAt,
      }

      setTokens(newTokens)
      storeTokens(newTokens)
      updateAccessToken(newAccessToken, refreshToken, expiresAt)

      // Double-check token storage
      setTimeout(() => {
        console.log("TokenStore state after refresh:", {
          accessToken: !!TokenStore.getAccessToken(),
          refreshToken: !!TokenStore.getRefreshToken(),
          expiresAt: new Date(TokenStore.getExpiresAt()).toLocaleTimeString(),
        })
      }, 100)

      // Notify any WebSocket connections about the new access token
      if (window.dispatchEvent) {
        console.log("Dispatching tokenRefreshed event with new access token")
        try {
          // Create a custom event with the new access token
          const event = new CustomEvent("tokenRefreshed", {
            detail: newAccessToken,
            bubbles: true,
            cancelable: true,
          })

          // Dispatch the event
          const dispatched = window.dispatchEvent(event)
          console.log("Token refresh event dispatched successfully:", dispatched)
        } catch (error) {
          console.error("Error dispatching token refresh event:", error)
        }
      }

      console.log("Token refreshed successfully")
      return true
    } catch (error) {
      console.error("Token refresh failed:", error)
      // Only logout if it's an authentication error
      if (error.status === 401) {
        console.log("Authentication error during token refresh, logging out")
        logout()
      } else {
        console.log("Non-authentication error during token refresh, not logging out")
        // For other errors, we might want to retry or show a warning
        console.warn("Failed to refresh authentication token. You may need to log in again if you experience issues.")
      }
      return false
    } finally {
      // Set a timeout before clearing the refresh in progress flag
      // This prevents multiple rapid refresh attempts
      setTimeout(() => {
        refreshInProgressRef.current = false
        console.log("Token refresh process completed, refresh flag cleared")
      }, 1000)
    }
  }, [tokens, storeTokens, logout, updateAccessToken])

  // Setup token refresh timer - more aggressive approach
  useEffect(() => {
    // Clear any existing timer
    if (refreshTimerRef.current) {
      clearTimeout(refreshTimerRef.current)
      refreshTimerRef.current = null
    }

    // If we have tokens, set up the refresh timer
    if (tokens?.access_token && tokens?.expiresAt) {
      const timeUntilExpiry = tokens.expiresAt - Date.now()

      // Refresh 1 minute before expiration or immediately if less than 1 minute left
      const refreshTime = Math.max(timeUntilExpiry - REFRESH_MARGIN * 1000, 0)

      console.log(
        `Token will refresh in ${refreshTime / 1000} seconds (${new Date(Date.now() + refreshTime).toLocaleTimeString()})`,
      )

      refreshTimerRef.current = setTimeout(() => {
        console.log("Token refresh timer triggered")
        refreshAccessToken()
      }, refreshTime)
    }

    return () => {
      if (refreshTimerRef.current) {
        clearTimeout(refreshTimerRef.current)
      }
    }
  }, [tokens, refreshAccessToken])

  // Check token validity periodically (every 30 seconds)
  useEffect(() => {
    const checkTokenInterval = setInterval(() => {
      // Check if token is expired or about to expire
      if (TokenStore.isExpiringSoon() && !refreshInProgressRef.current) {
        console.log("Token is expiring soon, refreshing...")
        refreshAccessToken()
      }
    }, 30000) // Check every 30 seconds

    return () => clearInterval(checkTokenInterval)
  }, [refreshAccessToken])

  // Check for stored tokens on initial load - THIS IS THE PROBLEMATIC EFFECT
  useEffect(() => {
    // Only run this effect once
    if (initCompletedRef.current) {
      return
    }

    const initAuth = async () => {
      setIsLoading(true)

      // First try to load tokens from TokenStore's localStorage
      const tokensLoaded = TokenStore.loadFromStorage()

      if (tokensLoaded) {
        console.log("Loaded tokens from localStorage via TokenStore")
        const accessToken = TokenStore.getAccessToken()
        const refreshToken = TokenStore.getRefreshToken()
        const expiresAt = TokenStore.getExpiresAt()

        // Check if token is expired or about to expire
        const isExpired = expiresAt && expiresAt <= Date.now()
        const isAboutToExpire = expiresAt && expiresAt <= Date.now() + REFRESH_MARGIN * 1000

        if (isExpired || isAboutToExpire) {
          // Token is expired or about to expire, try to refresh
          console.log("Stored token is expired or about to expire, refreshing...")
          if (refreshToken) {
            const refreshed = await refreshAccessToken()
            if (!refreshed) {
              setIsLoading(false)
              return
            }
          } else {
            console.log("No refresh token available from localStorage")
            setIsLoading(false)
            return
          }
        } else if (accessToken) {
          // Token is still valid
          const storedTokens = {
            access_token: accessToken,
            refresh_token: refreshToken,
            token_type: "Bearer",
            expiresAt: expiresAt,
          }

          setTokens(storedTokens)
          setUser(decodeToken(accessToken))
        }
      } else {
        // Fallback to the old method
        const storedTokens = getStoredTokens()

        if (storedTokens) {
          // Check if token is expired or about to expire
          const isExpired = storedTokens.expiresAt && storedTokens.expiresAt <= Date.now()
          const isAboutToExpire = storedTokens.expiresAt && storedTokens.expiresAt <= Date.now() + REFRESH_MARGIN * 1000

          if (isExpired) {
            // Token is expired, try to refresh
            console.log("Stored token is expired, refreshing...")
            const refreshed = await refreshAccessToken()
            if (!refreshed) {
              setIsLoading(false)
              return
            }
          } else {
            // Token is still valid
            setTokens(storedTokens)
            updateAccessToken(storedTokens.access_token, storedTokens.refresh_token, storedTokens.expiresAt)
            setUser(decodeToken(storedTokens.access_token))

            if (isAboutToExpire) {
              // Token is about to expire, refresh it
              console.log("Stored token is about to expire, refreshing...")
              refreshAccessToken()
            }
          }
        }
      }

      setIsLoading(false)
    }

    // Run the initialization and mark it as completed
    initAuth().then(() => {
      initCompletedRef.current = true
    })

    // Empty dependency array to ensure this only runs once
  }, []) // Removed dependencies to prevent infinite loops

  const login = async (username: string, password: string) => {
    setIsLoading(true)
    try {
      console.log("Attempting to login with:", username)
      const data = await authApi.login(username, password)
      console.log("Login successful, received data:", data)

      const expiresAt = Date.now() + TOKEN_EXPIRATION * 1000
      const newTokens: AuthTokens = {
        ...data,
        expiresAt: expiresAt,
      }

      // Update both TokenStore and state
      setTokens(newTokens)
      storeTokens(newTokens)
      updateAccessToken(data.access_token, data.refresh_token, expiresAt)

      const userData = decodeToken(data.access_token)
      setUser(userData)

      // Double-check that refresh token was properly stored
      setTimeout(() => {
        const storedRefreshToken = TokenStore.getRefreshToken()
        console.log(`Refresh token check after login: ${storedRefreshToken ? "Available" : "Missing"}`)
      }, 500)

      console.log("Login successful")
    } catch (error: any) {
      console.error("Login failed:", error)
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const signup = async (username: string, password: string) => {
    setIsLoading(true)
    try {
      const data = await authApi.register(username, password)

      const expiresAt = Date.now() + TOKEN_EXPIRATION * 1000
      const newTokens: AuthTokens = {
        ...data,
        expiresAt: expiresAt,
      }

      setTokens(newTokens)
      storeTokens(newTokens)
      updateAccessToken(data.access_token, data.refresh_token, expiresAt)

      const userData = decodeToken(data.access_token)
      setUser(userData)

      console.log("Signup successful")
    } catch (error: any) {
      console.error("Signup failed:", error)
      let errorMessage = "Please try again with different credentials."

      if (error.status === 400) {
        errorMessage = "User already exists."
      } else if (error.status === 422) {
        errorMessage = "Invalid input format."
      } else if (error.status === 500) {
        errorMessage = "Server error. Please try again later."
      }

      // Pass the error up to be handled by the component
      throw error
    } finally {
      setIsLoading(false)
    }
  }

  const getAccessToken = useCallback(() => {
    return TokenStore.getAccessToken()
  }, [])

  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        signup,
        logout,
        isLoading,
        getAccessToken,
        refreshAccessToken,
        accessToken: TokenStore.getAccessToken(),
        tokenLastUpdated,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider")
  }
  return context
}
