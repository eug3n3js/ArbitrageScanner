"use client"

import { useState, useEffect, useCallback, useRef } from "react"
import { useAuth } from "@/components/auth-provider"
import { useToast } from "@/components/ui/use-toast"

type WebSocketStatus = "connecting" | "connected" | "disconnected" | "error"

interface UseWebSocketOptions {
  onMessage?: (data: any) => void
  onOpen?: () => void
  onClose?: () => void
  onError?: (error: Event) => void
  autoConnect?: boolean
  reconnectAttempts?: number
  reconnectInterval?: number
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  // Use refs for values that shouldn't trigger re-renders
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectAttemptsRef = useRef(0)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const optionsRef = useRef(options)
  const isConnectingRef = useRef(false)
  const isRefreshingTokenRef = useRef(false)
  const manualDisconnectRef = useRef(false)
  const tokenRefreshTimeoutRef = useRef<NodeJS.Timeout | null>(null)

  // State that should trigger re-renders
  const [status, setStatus] = useState<WebSocketStatus>("disconnected")
  const [lastMessage, setLastMessage] = useState<any>(null)
  const [connectionError, setConnectionError] = useState<string | null>(null)

  // Hooks
  const { getAccessToken } = useAuth()
  const { toast } = useToast()

  // Update options ref when options change
  useEffect(() => {
    optionsRef.current = options
  }, [options])

  // Get WebSocket URL from environment variables with fallback
  const getWebSocketUrl = useCallback(() => {
    // Try to get the URL from environment variables
    const envUrl = process.env.NEXT_PUBLIC_WS_URL

    if (envUrl) {
      console.log(`Using WebSocket URL from environment: ${envUrl}`)
      return envUrl
    }

    // Fallback to localhost with warning
    console.warn("NEXT_PUBLIC_WS_URL not found in environment variables, using fallback URL")
    return "ws://localhost:7999/ws"
  }, [])

  // Connect function - doesn't depend on any state
  const connect = useCallback(() => {
    // Prevent multiple connection attempts
    if (
      isConnectingRef.current ||
      wsRef.current?.readyState === WebSocket.CONNECTING ||
      wsRef.current?.readyState === WebSocket.OPEN
    ) {
      return
    }

    const token = getAccessToken()
    if (!token) {
      setConnectionError("Authentication required. Please log in first.")
      return
    }

    // Reset manual disconnect flag
    manualDisconnectRef.current = false

    // Set connecting state
    isConnectingRef.current = true
    setStatus("connecting")
    setConnectionError(null)

    try {
      // Close existing connection
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }

      const wsUrl = getWebSocketUrl()
      console.log(`Connecting to WebSocket at ${wsUrl}`)

      // Create new connection
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      // Add timeout for connection
      const connectionTimeout = setTimeout(() => {
        if (ws.readyState !== WebSocket.OPEN) {
          console.error("WebSocket connection timeout")
          ws.close()
          setStatus("error")
          isConnectingRef.current = false
          setConnectionError("Connection timeout. The server might be down or unreachable.")
          if (optionsRef.current.onError) {
            optionsRef.current.onError(new Event("timeout"))
          }
        }
      }, 10000) // 10 seconds timeout

      // Setup event handlers
      ws.onopen = () => {
        console.log("WebSocket connection established")
        clearTimeout(connectionTimeout)

        try {
          // Send authentication token
          ws.send(`Bearer ${token}`)
          setStatus("connected")
          isConnectingRef.current = false
          setConnectionError(null)
          reconnectAttemptsRef.current = 0
          if (optionsRef.current.onOpen) optionsRef.current.onOpen()
        } catch (error) {
          console.error("Error sending authentication token:", error)
          setConnectionError("Failed to authenticate WebSocket connection")
          ws.close()
        }
      }

      ws.onmessage = (event) => {
        try {
          // Log the raw message for debugging
          console.log("WebSocket message received:", event.data.substring(0, 100) + "...")

          // Try to parse as JSON
          const data = JSON.parse(event.data)
          setLastMessage(data)
          if (optionsRef.current.onMessage) optionsRef.current.onMessage(data)
        } catch (error) {
          console.error("Failed to parse WebSocket message:", error)
          console.log("Raw message:", event.data)
        }
      }

      ws.onclose = (event) => {
        clearTimeout(connectionTimeout)
        console.log(
          `WebSocket connection closed with code ${event.code}${event.reason ? ` and reason: ${event.reason}` : ""}`,
        )

        // Don't change state if we're in the process of reconnecting due to token refresh
        if (isRefreshingTokenRef.current) {
          console.log("Ignoring close event as we're handling a token refresh")

          // If the connection was closed during token refresh, attempt to reconnect
          // after a short delay to allow the server to process the token
          setTimeout(() => {
            if (!manualDisconnectRef.current && isRefreshingTokenRef.current) {
              console.log("Connection closed during token refresh, attempting to reconnect")
              connect()
            }
          }, 1000)

          return
        }

        // If this was a manual disconnect, don't attempt to reconnect
        if (manualDisconnectRef.current) {
          console.log("Manual disconnect detected, not attempting to reconnect")
          setStatus("disconnected")
          isConnectingRef.current = false
          if (optionsRef.current.onClose) optionsRef.current.onClose()
          return
        }

        setStatus("disconnected")
        isConnectingRef.current = false
        if (optionsRef.current.onClose) optionsRef.current.onClose()

        // Only attempt reconnect for abnormal closures
        if (event.code !== 1000) {
          let errorMessage = "Connection closed"

          // Provide more specific error messages based on close code
          if (event.code === 1001) {
            errorMessage = "Server is going away or page is unloading"
          } else if (event.code === 1002) {
            errorMessage = "Protocol error"
          } else if (event.code === 1003) {
            errorMessage = "Received invalid data"
          } else if (event.code === 1005) {
            errorMessage = "Connection closed without status code"
          } else if (event.code === 1006) {
            errorMessage = "Connection closed abnormally"
          } else if (event.code === 1007) {
            errorMessage = "Received data not consistent with message type"
          } else if (event.code === 1008) {
            errorMessage = "Policy violation"
          } else if (event.code === 1009) {
            errorMessage = "Message too large"
          } else if (event.code === 1010) {
            errorMessage = "Expected extension not received"
          } else if (event.code === 1011) {
            errorMessage = "Server error"
          } else if (event.code === 1015) {
            errorMessage = "TLS handshake failure"
          } else {
            errorMessage = `Connection closed (code: ${event.code}${event.reason ? `, reason: ${event.reason}` : ""})`
          }

          setConnectionError(errorMessage)

          const maxReconnectAttempts = optionsRef.current.reconnectAttempts || 3
          const reconnectInterval = optionsRef.current.reconnectInterval || 3000

          // Attempt reconnection if under max attempts
          if (reconnectAttemptsRef.current < maxReconnectAttempts) {
            console.log(`Attempting to reconnect (${reconnectAttemptsRef.current + 1}/${maxReconnectAttempts})...`)

            // Clear any existing timeout
            if (reconnectTimeoutRef.current) {
              clearTimeout(reconnectTimeoutRef.current)
            }

            // Schedule reconnection
            reconnectTimeoutRef.current = setTimeout(() => {
              reconnectAttemptsRef.current += 1
              if (wsRef.current?.readyState !== WebSocket.OPEN && wsRef.current?.readyState !== WebSocket.CONNECTING) {
                connect()
              }
            }, reconnectInterval)
          } else if (reconnectAttemptsRef.current === maxReconnectAttempts) {
            toast({
              title: "WebSocket Connection Failed",
              description: `Failed to connect after ${maxReconnectAttempts} attempts. Please check if the server is running and accessible.`,
              variant: "destructive",
            })
          }
        } else if (event.reason && event.reason !== "User initiated disconnect") {
          // Handle server-side disconnects with code 1000 but not user initiated
          console.log("Server closed the connection with a normal close code but with reason:", event.reason)

          // Show a toast notification
          toast({
            title: "Connection Closed",
            description: `The server closed the connection: ${event.reason}`,
            variant: "warning",
          })
        }
      }

      ws.onerror = (error) => {
        clearTimeout(connectionTimeout)
        console.error("WebSocket error:", error)

        // Check if we can access navigator.onLine to determine if it's a network issue
        const isOffline = typeof navigator !== "undefined" && navigator.onLine === false

        setStatus("error")
        setConnectionError(
          isOffline
            ? "You appear to be offline. Please check your internet connection."
            : "Failed to connect to the WebSocket server. The server might be down or the connection blocked.",
        )

        if (optionsRef.current.onError) optionsRef.current.onError(error)
      }
    } catch (error) {
      console.error("Failed to create WebSocket connection:", error)
      setStatus("error")
      isConnectingRef.current = false
      setConnectionError(
        "Failed to establish WebSocket connection. Please check the server URL and your network settings.",
      )
      if (optionsRef.current.onError) optionsRef.current.onError(error as Event)
    }
  }, [getAccessToken, getWebSocketUrl, toast])

  // Disconnect function
  const disconnect = useCallback(() => {
    console.log("Disconnect function called. Stack trace:", new Error().stack)

    // Set manual disconnect flag to prevent auto-reconnect
    manualDisconnectRef.current = true

    // Clear any pending reconnect attempts
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
      reconnectTimeoutRef.current = null
    }

    // Clear any token refresh timeout
    if (tokenRefreshTimeoutRef.current) {
      clearTimeout(tokenRefreshTimeoutRef.current)
      tokenRefreshTimeoutRef.current = null
    }

    reconnectAttemptsRef.current = 0

    if (wsRef.current) {
      try {
        wsRef.current.close(1000, "User initiated disconnect")
        wsRef.current = null
      } catch (error) {
        console.error("Error closing WebSocket:", error)
      }
    }

    setStatus("disconnected")
    isConnectingRef.current = false
  }, [])

  // Send function
  const send = useCallback((data: any) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      console.error("Cannot send message: WebSocket is not connected")
      return false
    }

    try {
      wsRef.current.send(typeof data === "string" ? data : JSON.stringify(data))
      return true
    } catch (error) {
      console.error("Error sending WebSocket message:", error)
      return false
    }
  }, [])

  // Auto-connect effect
  useEffect(() => {
    let mounted = true

    if (options.autoConnect && mounted) {
      connect()
    }

    return () => {
      mounted = false
      console.log("Component unmounting, cleaning up WebSocket")
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (tokenRefreshTimeoutRef.current) {
        clearTimeout(tokenRefreshTimeoutRef.current)
      }
      disconnect()
    }
  }, [connect, disconnect, options.autoConnect])

  // Token refresh listener
  useEffect(() => {
    const handleTokenRefresh = (event: CustomEvent) => {
      const newAccessToken = event.detail
      console.log("Token refresh detected in WebSocket hook")

      if (!newAccessToken) {
        console.error("Token refresh event received but no token provided")
        return
      }

      // Set the refreshing token flag to prevent disconnect handling
      isRefreshingTokenRef.current = true

      try {
        if (wsRef.current) {
          if (wsRef.current.readyState === WebSocket.OPEN) {
            console.log("Sending new access token to open WebSocket connection")
            try {
              // Make sure we're sending ONLY the token with Bearer prefix, exactly as in the initial connection
              wsRef.current.send(`Bearer ${newAccessToken}`)
              console.log("Successfully sent new access token to WebSocket")
            } catch (error) {
              console.error("Error sending new access token to WebSocket:", error)
              toast({
                title: "Token Refresh Warning",
                description: "Failed to update WebSocket with new token. Connection may become unstable.",
                variant: "warning",
              })
            }
          } else if (wsRef.current.readyState === WebSocket.CONNECTING) {
            console.log("WebSocket is connecting during token refresh, will send token when connected")

            // Add a one-time event listener to send the token when the connection opens
            const onOpenHandler = () => {
              try {
                wsRef.current?.send(`Bearer ${newAccessToken}`)
                console.log("Sent new token after connection was established")
              } catch (e) {
                console.error("Failed to send token after connection was established:", e)
              }
              wsRef.current?.removeEventListener("open", onOpenHandler)
            }

            wsRef.current.addEventListener("open", onOpenHandler)
          } else {
            // Connection is closed or closing, attempt to reconnect
            console.log("WebSocket is closed or closing during token refresh, attempting to reconnect")

            // Wait a moment before reconnecting to ensure any closing operations complete
            setTimeout(() => {
              if (!manualDisconnectRef.current) {
                console.log("Reconnecting WebSocket after token refresh")
                connect()
              } else {
                console.log("Not reconnecting WebSocket after token refresh due to manual disconnect")
              }
            }, 500)
          }
        } else {
          // No WebSocket reference, check if we should reconnect
          if (status === "connected" && !manualDisconnectRef.current) {
            console.log("WebSocket reference lost during token refresh, attempting to reconnect")
            connect()
          } else {
            console.log("No WebSocket to update with new token")
          }
        }
      } finally {
        // Clear the refreshing token flag after a longer delay to ensure
        // we don't process any close events that might happen after sending the token
        if (tokenRefreshTimeoutRef.current) {
          clearTimeout(tokenRefreshTimeoutRef.current)
        }

        tokenRefreshTimeoutRef.current = setTimeout(() => {
          isRefreshingTokenRef.current = false
          console.log("Token refresh handling completed")
        }, 5000) // Increased from 1000ms to 5000ms
      }
    }

    window.addEventListener("tokenRefreshed", handleTokenRefresh as EventListener)

    return () => {
      window.removeEventListener("tokenRefreshed", handleTokenRefresh as EventListener)
      if (tokenRefreshTimeoutRef.current) {
        clearTimeout(tokenRefreshTimeoutRef.current)
      }
    }
  }, [connect, toast, status])

  return {
    status,
    lastMessage,
    connect,
    disconnect,
    send,
    isConnected: status === "connected",
    isConnecting: isConnectingRef.current,
    connectionError,
  }
}
