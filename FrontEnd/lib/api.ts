"use client"

import { TokenStore } from "@/components/auth-provider"

// Use environment variables with fallbacks
// const API_URL = process.env.NEXT_PUBLIC_API_URL
const API_URL = "http://localhost:7998"


// Generic fetch function with authentication
// Replace the fetchWithAuth function with this more aggressive version
export async function fetchWithAuth(
  endpoint: string,
  token: string | null,
  options: RequestInit = {},
  isRefreshToken = false,
) {
  // Always try to get the latest token from the TokenStore
  const latestToken = TokenStore.getAccessToken() || token

  if (!latestToken) {
    throw new Error("No token available")
  }

  // ALWAYS refresh the token before making a request, unless this is a refresh token request
  if (!isRefreshToken && endpoint !== "/auth/refreshAccess") {
    console.log("API: ALWAYS refreshing token before request")
    try {
      // Always try to refresh the token before making a request
      const refreshToken = TokenStore.getRefreshToken()
      if (refreshToken) {
        console.log(
          "API: Forcing token refresh before request with refresh token:",
          refreshToken.substring(0, 10) + "...",
        )
        const response = await fetch(`${API_URL}/auth/refreshAccess`, {
          method: "GET",
          headers: {
            Authorization: `Bearer ${refreshToken}`,
          },
        })

        if (response.ok) {
          const data = await response.json()
          console.log("API: Token refreshed successfully before request")

          // Update the TokenStore with the new token
          const expiresAt = Date.now() + 2 * 60 * 1000 // 2 minutes
          TokenStore.setTokens(data.access_token, refreshToken, expiresAt)

          // Use the new token for this request
          return fetchWithAuth(endpoint, data.access_token, options, true)
        } else {
          const errorText = await response.text()
          console.error("API: Failed to refresh token before request:", errorText)
          throw new Error(`Failed to refresh token: ${errorText}`)
        }
      } else {
        console.error("API: No refresh token available for refresh attempt", {
          fromTokenStore: TokenStore.getRefreshToken(),
          fromLocalStorage: localStorage.getItem("auth_refresh_token"),
        })
        throw new Error("No refresh token available")
      }
    } catch (error) {
      console.error("API: Error refreshing token before request:", error)
      // Don't continue with the original request if token refresh fails
      throw error
    }
  }

  const headers = {
    ...options.headers,
    Authorization: `Bearer ${latestToken}`,
    "Content-Type": "application/json",
  }

  try {
    console.log(`Fetching from ${API_URL}${endpoint} with token: ${latestToken.substring(0, 10)}...`)
    const response = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers,
    })

    // Handle common error responses
    if (!response.ok) {
      // Clone the response before reading it, so we can read it multiple times if needed
      const clonedResponse = response.clone()

      let errorData = {}
      let errorText = ""

      try {
        errorData = await response.json()
      } catch (e) {
        // If JSON parsing fails, try to get the text
        try {
          errorText = await clonedResponse.text()
          errorData = { detail: errorText }
        } catch (textError) {
          console.error("Failed to read error response as text:", textError)
        }
      }

      const error = new Error(errorData.detail || errorText || `API error: ${response.status}`)

      // Add status code to the error for handling specific cases
      Object.assign(error, { status: response.status, data: errorData })

      // Log detailed information about 401 errors
      if (response.status === 401) {
        console.error("API: Authentication error (401 Unauthorized)")
        console.error("API: Request URL:", `${API_URL}${endpoint}`)
        console.error("API: Request method:", options.method || "GET")
        console.error("API: Token used:", latestToken.substring(0, 10) + "...")
        console.error("API: Error data:", errorData)
        console.error("API: Error text:", errorText)
      }

      throw error
    }

    // Some endpoints might not return JSON
    const contentType = response.headers.get("content-type")
    if (contentType && contentType.includes("application/json")) {
      return response.json()
    }

    return response
  } catch (error) {
    console.error("Fetch error:", error)
    throw error
  }
}

// Auth API functions
export const authApi = {
  login: async (username: string, password: string) => {
    try {
      console.log(`Attempting to login to ${API_URL}/auth/login`)
      const response = await fetch(`${API_URL}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        const error = new Error(errorData.detail || `Login failed: ${response.status}`)
        Object.assign(error, { status: response.status, data: errorData })
        throw error
      }

      return response.json()
    } catch (error) {
      console.error("Login fetch error:", error)
      // Enhance error message for network issues
      if (error instanceof TypeError && error.message.includes("Failed to fetch")) {
        throw new Error(
          "Login failed: Cannot connect to the server. Please check your network connection and server status.",
        )
      }
      throw error
    }
  },

  register: async (username: string, password: string) => {
    try {
      const response = await fetch(`${API_URL}/auth/register`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
        
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        const error = new Error(errorData.detail || `Registration failed: ${response.status}`)
        Object.assign(error, { status: response.status, data: errorData })
        throw error
      }

      return response.json()
    } catch (error) {
      console.error("Registration fetch error:", error)
      if (error instanceof TypeError && error.message.includes("Failed to fetch")) {
        throw new Error(
          "Registration failed: Cannot connect to the server. Please check your network connection and server status.",
        )
      }
      throw error
    }
  },

  refreshToken: async (refreshToken: string) => {
    try {
      console.log(`Refreshing token with refresh token: ${refreshToken.substring(0, 10)}...`)
      const response = await fetch(`${API_URL}/auth/refreshAccess`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${refreshToken}`,
        },
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        const error = new Error(errorData.detail || `Token refresh failed: ${response.status}`)
        Object.assign(error, { status: response.status, data: errorData })
        throw error
      }

      const data = await response.json()
      console.log(`Token refresh successful, new token: ${data.access_token.substring(0, 10)}...`)
      return data
    } catch (error) {
      console.error("Token refresh fetch error:", error)
      if (error instanceof TypeError && error.message.includes("Failed to fetch")) {
        throw new Error("Token refresh failed: Cannot connect to the server.")
      }
      throw error
    }
  },

  logout: async (refreshToken: string) => {
    try {
      const response = await fetch(`${API_URL}/auth/logout`, {
        method: "DELETE",
        headers: {
          Authorization: `Bearer ${refreshToken}`,
        },
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        const error = new Error(errorData.detail || `Logout failed: ${response.status}`)
        Object.assign(error, { status: response.status, data: errorData })
        throw error
      }

      return response
    } catch (error) {
      console.error("Logout fetch error:", error)
      // Even if logout fails due to network issues, we should still clear local state
      return { ok: true }
    }
  },
}

// User API functions
export async function get(endpoint: string, token: string | null) {
  try {
    return await fetchWithAuth(endpoint, token, { method: "GET" })
  } catch (error) {
    console.error(`GET ${endpoint} error:`, error)
    throw error
  }
}

export async function post(endpoint: string, data: any, token: string | null) {
  try {
    return await fetchWithAuth(endpoint, token, {
      method: "POST",
      body: JSON.stringify(data),
    })
  } catch (error) {
    console.error(`POST ${endpoint} error:`, error)
    throw error
  }
}

export async function put(endpoint: string, data: any, token: string | null) {
  try {
    // Filter out null and undefined values from the data
    const cleanData = Object.fromEntries(Object.entries(data).filter(([_, v]) => v !== null && v !== undefined))

    return await fetchWithAuth(endpoint, token, {
      method: "PUT",
      body: JSON.stringify(cleanData),
    })
  } catch (error) {
    console.error(`PUT ${endpoint} error:`, error)
    throw error
  }
}

export async function del(endpoint: string, token: string | null) {
  try {
    return await fetchWithAuth(endpoint, token, {
      method: "DELETE",
    })
  } catch (error) {
    console.error(`DELETE ${endpoint} error:`, error)
    throw error
  }
}
