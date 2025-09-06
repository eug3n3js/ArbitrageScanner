"use client"

import { useState, useEffect, useCallback, useRef } from "react"
import { useAuth } from "@/components/auth-provider"
import { useToast } from "@/components/ui/use-toast"
import { websocketService } from "@/services/websocket-service"
import { TokenStore } from "@/components/auth-provider"

type WebSocketStatus = "connecting" | "connected" | "disconnected" | "error"

interface UseWebSocketOptions {
  onMessage?: (data: any) => void
  onOpen?: () => void
  onClose?: (event?: CloseEvent) => void
  onError?: (error: Event) => void
  autoConnect?: boolean
}

export function useWebSocketV2(options: UseWebSocketOptions = {}) {
  const [status, setStatus] = useState<WebSocketStatus>("disconnected")
  const [lastMessage, setLastMessage] = useState<any>(null)
  const [connectionError, setConnectionError] = useState<string | null>(null)
  const [isConnecting, setIsConnecting] = useState(false)
  const lastTokenUpdateRef = useRef<number>(0)
  const tokenCheckIntervalRef = useRef<NodeJS.Timeout | null>(null)

  const { tokenLastUpdated, refreshAccessToken } = useAuth()
  const { toast } = useToast()
  const [isOffline, setIsOffline] = useState(!navigator.onLine)
  const [showConnectionError, setShowConnectionError] = useState(false)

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

  // Connect function - always use the latest token from TokenStore
  const connect = useCallback(() => {
    // Always refresh the token before connecting
    refreshAccessToken()
        .then((success) => {
          const token = TokenStore.getAccessToken()
          if (!token) {
            setConnectionError("Authentication required. Please log in first.")
            return
          }

          setIsConnecting(true)
          setConnectionError(null)

          const wsUrl = getWebSocketUrl()
          console.log(`useWebSocketV2: Connecting with token: ${token.substring(0, 10)}...`)
          websocketService.connect(wsUrl, token)
        })
        .catch((error) => {
          console.error("Failed to refresh token before connecting:", error)
          setConnectionError("Failed to refresh authentication token. Please try logging in again.")
        })
  }, [getWebSocketUrl, refreshAccessToken])

  // Disconnect function
  const disconnect = useCallback(() => {
    websocketService.disconnect()
  }, [])

  // Send function
  const send = useCallback((data: any) => {
    return websocketService.send(data)
  }, [])

  // Setup token check interval
  useEffect(() => {
    // Check token validity every 30 seconds
    if (tokenCheckIntervalRef.current) {
      clearInterval(tokenCheckIntervalRef.current)
    }

    tokenCheckIntervalRef.current = setInterval(() => {
      if (status === "connected" && TokenStore.isExpiringSoon()) {
        console.log("useWebSocketV2: Token is expiring soon, refreshing...")
        refreshAccessToken()
      }
    }, 30000)

    return () => {
      if (tokenCheckIntervalRef.current) {
        clearInterval(tokenCheckIntervalRef.current)
        tokenCheckIntervalRef.current = null
      }
    }
  }, [status, refreshAccessToken])

  // Setup event handlers
  useEffect(() => {
    // Message handler
    const removeMessageHandler = websocketService.addMessageHandler((data) => {
      setLastMessage(data)
      if (options.onMessage) {
        options.onMessage(data)
      }
    })

    // Connection handler
    const removeConnectionHandler = websocketService.addConnectionHandler((newStatus, event) => {
      setIsConnecting(false)

      if (newStatus === "connected") {
        setStatus("connected")
        setConnectionError(null) // Explicitly clear connection error when successfully connected
        if (options.onOpen) {
          options.onOpen()
        }
      } else if (newStatus === "disconnected") {
        setStatus("disconnected")

        // Check if this is a policy violation (1008) or other error
        if (event && event.code === 1008) {
          setConnectionError("Policy violation: Server rejected the connection")
          setStatus("error")
        }

        if (options.onClose) {
          options.onClose(event)
        }
      } else if (newStatus === "error") {
        setStatus("error")

        // Set a more specific error message if available
        if (event && event.code) {
          if (event.code === 1008) {
            setConnectionError("Policy violation: Server rejected the connection")
          } else {
            setConnectionError(`Connection error (code ${event.code})${event.reason ? `: ${event.reason}` : ""}`)
          }
        } else {
          setConnectionError("Failed to connect to WebSocket server")
        }

        if (options.onError) {
          options.onError(event || new Event("error"))
        }
      } else if (newStatus === "connecting") {
        setStatus("connecting")
        // Don't clear error here, as we might be retrying after an error
      }
    })

    // Auto-connect if needed
    if (options.autoConnect) {
      connect()
    }

    // Cleanup
    return () => {
      removeMessageHandler()
      removeConnectionHandler()
      // Note: We're NOT disconnecting here, as we want the connection to persist
    }
  }, [options.onMessage, options.onOpen, options.onClose, options.onError, options.autoConnect, connect])

  // Listen for token changes and reconnect if needed
  useEffect(() => {
    // This effect runs when tokenLastUpdated changes
    if (tokenLastUpdated > 0 && tokenLastUpdated !== lastTokenUpdateRef.current) {
      console.log(`useWebSocketV2: Token updated (timestamp: ${tokenLastUpdated}), updating WebSocket connection`)
      lastTokenUpdateRef.current = tokenLastUpdated

      // Force the WebSocketService to update with the latest token
      const token = TokenStore.getAccessToken()
      if (token && status === "connected") {
        console.log("useWebSocketV2: Forcing token update on WebSocketService")
        websocketService.forceTokenUpdate()
      }
    }
  }, [tokenLastUpdated, status])

  // Listen for accessTokenChanged events
  useEffect(() => {
    const handleTokenChange = (event: CustomEvent) => {
      const { token, timestamp } = event.detail
      console.log(`useWebSocketV2: Token change event detected (timestamp: ${timestamp})`)

      if (status === "connected" && token) {
        console.log("useWebSocketV2: Updating WebSocket with new token from event")
        const wsUrl = getWebSocketUrl()
        websocketService.connect(wsUrl, token)
      }
    }

    window.addEventListener("accessTokenChanged", handleTokenChange as EventListener)

    return () => {
      window.removeEventListener("accessTokenChanged", handleTokenChange as EventListener)
    }
  }, [status, getWebSocketUrl])

  // Add a periodic check for WebSocket health
  useEffect(() => {
    const checkConnectionHealth = () => {
      // If we think we're connected but the WebSocket is actually closed or closing
      if (status === "connected" && !websocketService.isConnected()) {
        console.log("useWebSocketV2: Detected inconsistent connection state, reconnecting...")
        setStatus("disconnected")
        setConnectionError("Connection lost unexpectedly")

        // Try to reconnect after a short delay
        setTimeout(() => {
          connect()
        }, 1000)
      }
    }

    const intervalId = setInterval(checkConnectionHealth, 5000)

    return () => {
      clearInterval(intervalId)
    }
  }, [status, connect])

  const handleRetryConnection = useCallback(() => {
    if (isOffline) {
      console.error("You're offline. Please check your internet connection and try again.")
      return
    }

    // Just connect once without incrementing any retry counter
    connect()
    setShowConnectionError(false) // Hide connection error alert when retrying
  }, [isOffline, connect])

  return {
    status,
    lastMessage,
    connect,
    disconnect,
    send,
    isConnected: status === "connected",
    isConnecting,
    connectionError,
    refreshToken: () => {
      console.log("useWebSocketV2: Manual token refresh requested")
      return refreshAccessToken().then((success) => {
        if (success && status === "connected") {
          websocketService.forceTokenUpdate()
        }
        return success
      })
    },
  }
}
