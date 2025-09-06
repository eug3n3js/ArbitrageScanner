// Singleton WebSocket service that persists across component unmounts/remounts
import { TokenStore } from "@/components/auth-provider"
import { authApi } from "@/lib/api"

class WebSocketService {
  private static instance: WebSocketService | null = null
  private ws: WebSocket | null = null
  private token: string | null = null
  private url: string | null = null
  private isConnecting = false
  private messageHandlers: Array<(data: any) => void> = []
  private connectionHandlers: Array<
      (status: "connected" | "disconnected" | "error" | "connecting", event?: any) => void
  > = []
  private isRefreshingToken = false
  private lastTokenUpdateCount = 0
  private tokenCheckInterval: NodeJS.Timeout | null = null
  private tokenRefreshInProgress = false
  private lastCloseEvent: CloseEvent | null = null

  private constructor() {
    // Listen for token refresh events
    if (typeof window !== "undefined") {
      // Listen for the tokenRefreshed event
      window.addEventListener("tokenRefreshed", ((event: CustomEvent) => {
        const newToken = event.detail
        console.log("WebSocketService: Token refresh detected via tokenRefreshed event")
        this.handleTokenRefresh(newToken)
      }) as EventListener)

      // Listen for the accessTokenChanged event
      window.addEventListener("accessTokenChanged", ((event: CustomEvent) => {
        const { token, updateCount } = event.detail

        // Only process if this is a new update we haven't seen before
        if (updateCount > this.lastTokenUpdateCount) {
          console.log(`WebSocketService: Access token change detected (update #${updateCount})`)
          this.lastTokenUpdateCount = updateCount
          this.handleTokenRefresh(token)
        } else {
          console.log(`WebSocketService: Ignoring duplicate token update (already processed #${updateCount})`)
        }
      }) as EventListener)

      // Set up periodic token check
      this.setupTokenCheck()
    }
  }

  private setupTokenCheck() {
    // Clear any existing interval
    if (this.tokenCheckInterval) {
      clearInterval(this.tokenCheckInterval)
    }

    // Check token validity every 30 seconds
    this.tokenCheckInterval = setInterval(() => {
      this.checkAndRefreshToken()
    }, 30000)
  }

  private async checkAndRefreshToken() {
    // Skip if we're already refreshing
    if (this.tokenRefreshInProgress) {
      return
    }

    // Check if token is expired or about to expire
    if (TokenStore.isExpiringSoon()) {
      console.log("WebSocketService: Token is expiring soon, refreshing...")

      this.tokenRefreshInProgress = true
      try {
        const refreshToken = TokenStore.getRefreshToken()
        if (!refreshToken) {
          console.error("WebSocketService: No refresh token available")
          return
        }

        const data = await authApi.refreshToken(refreshToken)
        console.log("WebSocketService: Token refreshed successfully")

        // The TokenStore will be updated via the accessTokenChanged event
        // and handleTokenRefresh will be called
      } catch (error) {
        console.error("WebSocketService: Failed to refresh token:", error)
      } finally {
        this.tokenRefreshInProgress = false

        // Check if we had a close event during token refresh
        if (this.lastCloseEvent) {
          console.log("WebSocketService: Processing delayed close event after token refresh")
          this.handleDelayedCloseEvent()
        }
      }
    }
  }

  private handleDelayedCloseEvent() {
    if (!this.lastCloseEvent) return

    const event = this.lastCloseEvent
    this.lastCloseEvent = null

    // Process the close event now
    console.log(
        `WebSocketService: Processing delayed close event with code ${event.code}${event.reason ? ` and reason: ${event.reason}` : ""}`,
    )

    this.isConnecting = false
    this.ws = null

    // Always notify handlers of disconnection for non-normal closures
    if (event.code !== 1000) {
      this.notifyConnectionHandlers("disconnected", event)
    }
  }

  public static getInstance(): WebSocketService {
    if (!WebSocketService.instance) {
      WebSocketService.instance = new WebSocketService()
    }
    return WebSocketService.instance
  }

  // Update the connect method to always use the latest token
  public connect(url: string, token: string): void {
    // Always try to get the latest token from the TokenStore
    const latestToken = TokenStore.getAccessToken() || token

    console.log(`WebSocketService: Connect called with token: ${token.substring(0, 10)}...`)
    console.log(
        `WebSocketService: Using latest token from store: ${latestToken ? latestToken.substring(0, 10) + "..." : "null"}`,
    )

    // Clear any stored close event
    this.lastCloseEvent = null

    // Notify handlers that we're attempting to connect (to clear any previous error state)
    if (!this.isConnected()) {
      this.notifyConnectionHandlers("connecting")
    }

    // Check if token is expired or about to expire
    if (TokenStore.isExpiringSoon() && !this.tokenRefreshInProgress) {
      console.log("WebSocketService: Token is expiring soon, refreshing before connecting...")
      this.checkAndRefreshToken()
      // Continue with connect using the current token - the connection will be updated when the refresh completes
    }

    // Check if we already have an active connection with the same URL
    if (this.ws) {
      const currentState = this.ws.readyState

      // If we're already connected or connecting to the same URL
      if (currentState === WebSocket.CONNECTING || currentState === WebSocket.OPEN) {
        console.log("WebSocketService: Already connected or connecting")

        // If we have an open connection and the token has changed, send the new token
        if (currentState === WebSocket.OPEN && latestToken !== this.token) {
          console.log(`WebSocketService: Connection already open but token has changed, sending new token`)
          console.log(`WebSocketService: Old token: ${this.token ? this.token.substring(0, 10) + "..." : "null"}`)
          console.log(`WebSocketService: New token: ${latestToken ? latestToken.substring(0, 10) + "..." : "null"}`)

          this.token = latestToken
          try {
            this.ws.send(`Bearer ${latestToken}`)
            console.log("WebSocketService: Sent updated token to existing connection")
          } catch (error) {
            console.error("WebSocketService: Error sending updated token:", error)

            // If sending fails, force reconnect
            this.forceReconnect(url, latestToken)
          }
        }
        return
      }

      // If the socket is closing or closed, clean it up before creating a new one
      if (currentState === WebSocket.CLOSING || currentState === WebSocket.CLOSED) {
        console.log("WebSocketService: Cleaning up previous WebSocket before reconnecting")
        this.ws = null
      }
    }

    // Don't try to connect if we're already in the process of connecting
    if (this.isConnecting) {
      console.log("WebSocketService: Connection already in progress")

      // Update the token even if connection is in progress
      if (latestToken !== this.token) {
        console.log("WebSocketService: Updating token for in-progress connection")
        this.token = latestToken
      }
      return
    }

    this.url = url
    this.token = latestToken
    this.isConnecting = true

    console.log(
        `WebSocketService: Connecting to ${url} with token: ${latestToken ? latestToken.substring(0, 10) + "..." : "null"}`,
    )

    try {
      this.ws = new WebSocket(url)

      // Set a connection timeout
      const connectionTimeout = setTimeout(() => {
        if (this.ws && this.ws.readyState !== WebSocket.OPEN) {
          console.log("WebSocketService: Connection timeout, closing socket")
          this.ws.close()
          this.ws = null
          this.isConnecting = false
          this.notifyConnectionHandlers("error")
        }
      }, 10000) // 10 second timeout

      this.ws.onopen = () => {
        clearTimeout(connectionTimeout)
        console.log("WebSocketService: Connection established")

        try {
          // Send authentication token
          if (this.ws && this.token) {
            console.log(`WebSocketService: Sending authentication token: ${this.token.substring(0, 10)}...`)
            this.ws.send(`Bearer ${this.token}`)
            this.isConnecting = false
            this.notifyConnectionHandlers("connected")
          }
        } catch (error) {
          console.error("WebSocketService: Error sending authentication token:", error)
          this.notifyConnectionHandlers("error")
          if (this.ws) {
            this.ws.close()
            this.ws = null
          }
          this.isConnecting = false
        }
      }

      this.ws.onmessage = (event) => {
        try {
          console.log("WebSocketService: Message received:", event.data.substring(0, 100) + "...")

          // Check for authentication errors in the message
          if (typeof event.data === "string" && event.data.includes("authentication failed")) {
            console.error("WebSocketService: Authentication error detected in message")
            this.handleAuthError()
            return
          }

          const data = JSON.parse(event.data)

          // Check for error messages that might indicate token issues
          if (
              data &&
              data.error &&
              (data.error.includes("authentication") ||
                  data.error.includes("token") ||
                  data.error.includes("unauthorized"))
          ) {
            console.error("WebSocketService: Authentication error in message:", data.error)
            this.handleAuthError()
            return
          }

          this.notifyMessageHandlers(data)
        } catch (error) {
          console.error("WebSocketService: Failed to parse message:", error)
          console.log("WebSocketService: Raw message:", event.data)
        }
      }

      this.ws.onclose = (event) => {
        clearTimeout(connectionTimeout)
        console.log(
            `WebSocketService: Connection closed with code ${event.code}${event.reason ? ` and reason: ${event.reason}` : ""}`,
        )

        // Check for authentication errors in close reason
        if (
            event.reason &&
            (event.reason.includes("authentication") ||
                event.reason.includes("token") ||
                event.reason.includes("unauthorized"))
        ) {
          console.error("WebSocketService: Authentication error in close reason:", event.reason)
          this.handleAuthError()
          return
        }

        // Special handling for policy violation (1008)
        if (event.code === 1008) {
          console.error("WebSocketService: Policy violation (1008) - Server rejected the connection")
          this.isConnecting = false
          this.ws = null
          // Always notify of disconnection for policy violations
          this.notifyConnectionHandlers("error", event)
          return
        }

        // If we're refreshing the token, store the close event to process after refresh
        if (this.isRefreshingToken) {
          console.log("WebSocketService: Storing close event during token refresh")
          this.lastCloseEvent = event
          return
        }

        this.isConnecting = false
        this.ws = null
        this.notifyConnectionHandlers("disconnected", event)
      }

      this.ws.onerror = (error) => {
        clearTimeout(connectionTimeout)
        console.error("WebSocketService: WebSocket error:", error)
        this.isConnecting = false
        this.ws = null // Ensure we clear the WebSocket reference on error
        this.notifyConnectionHandlers("error", error)
      }
    } catch (error) {
      console.error("WebSocketService: Failed to create WebSocket connection:", error)
      this.isConnecting = false
      this.ws = null // Ensure we clear the WebSocket reference on error
      this.notifyConnectionHandlers("error")
    }
  }

  private handleAuthError() {
    console.log("WebSocketService: Handling authentication error")

    // Refresh the token immediately
    this.checkAndRefreshToken()

    // Force reconnect after a short delay
    setTimeout(() => {
      if (this.url) {
        const latestToken = TokenStore.getAccessToken()
        if (latestToken) {
          console.log("WebSocketService: Reconnecting after auth error with fresh token")
          this.forceReconnect(this.url, latestToken)
        }
      }
    }, 1000)
  }

  private forceReconnect(url: string, token: string) {
    console.log("WebSocketService: Force reconnecting")

    // Close existing connection if any
    if (this.ws) {
      try {
        if (this.ws.readyState !== WebSocket.CLOSED && this.ws.readyState !== WebSocket.CLOSING) {
          this.ws.close()
        }
      } catch (e) {
        console.error("WebSocketService: Error closing socket during force reconnect:", e)
      }
      this.ws = null
    }

    // Reset connection state
    this.isConnecting = false

    // Connect with fresh token
    setTimeout(() => {
      this.connect(url, token)
    }, 500)
  }

  // Update the disconnect method to properly clean up
  public disconnect(): void {
    console.log("WebSocketService: Disconnecting")

    // Clear any stored close event
    this.lastCloseEvent = null

    // No reconnection logic needed

    if (this.ws) {
      try {
        // Only try to close if the socket is not already closed
        if (this.ws.readyState !== WebSocket.CLOSED && this.ws.readyState !== WebSocket.CLOSING) {
          this.ws.close(1000, "User initiated disconnect")
        }
        this.ws = null
      } catch (error) {
        console.error("WebSocketService: Error closing WebSocket:", error)
        this.ws = null // Force null even if there was an error
      }
    }

    this.isConnecting = false
    this.notifyConnectionHandlers("disconnected")
  }

  public send(data: any): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.error("WebSocketService: Cannot send message: WebSocket is not connected")
      return false
    }

    try {
      this.ws.send(typeof data === "string" ? data : JSON.stringify(data))
      return true
    } catch (error) {
      console.error("WebSocketService: Error sending message:", error)
      return false
    }
  }

  public addMessageHandler(handler: (data: any) => void): () => void {
    this.messageHandlers.push(handler)
    return () => {
      this.messageHandlers = this.messageHandlers.filter((h) => h !== handler)
    }
  }

  public addConnectionHandler(
      handler: (status: "connected" | "disconnected" | "error" | "connecting", event?: any) => void,
  ): () => void {
    this.connectionHandlers.push(handler)
    return () => {
      this.connectionHandlers = this.connectionHandlers.filter((h) => h !== handler)
    }
  }

  private notifyMessageHandlers(data: any): void {
    this.messageHandlers.forEach((handler) => {
      try {
        handler(data)
      } catch (error) {
        console.error("WebSocketService: Error in message handler:", error)
      }
    })
  }

  private notifyConnectionHandlers(status: "connected" | "disconnected" | "error" | "connecting", event?: any): void {
    this.connectionHandlers.forEach((handler) => {
      try {
        handler(status, event)
      } catch (error) {
        console.error("WebSocketService: Error in connection handler:", error)
      }
    })
  }

  private handleTokenRefresh(newToken: string): void {
    if (!newToken) {
      console.error("WebSocketService: Token refresh event received but no token provided")
      return
    }

    console.log(`WebSocketService: Handling token refresh with token: ${newToken.substring(0, 10)}...`)
    console.log(`WebSocketService: Current token: ${this.token ? this.token.substring(0, 10) + "..." : "null"}`)

    // Only update if the token has actually changed
    if (newToken === this.token) {
      console.log("WebSocketService: New token is identical to current token, no update needed")
      return
    }

    this.token = newToken
    this.isRefreshingToken = true

    try {
      if (this.ws) {
        if (this.ws.readyState === WebSocket.OPEN) {
          console.log("WebSocketService: Sending new access token to open WebSocket connection")
          try {
            this.ws.send(`Bearer ${newToken}`)
            console.log("WebSocketService: Successfully sent new access token to WebSocket")
          } catch (error) {
            console.error("WebSocketService: Error sending new access token to WebSocket:", error)

            // If we can't send the token, try to reconnect
            console.log("WebSocketService: Attempting to reconnect after token send failure")
            if (this.url) {
              this.forceReconnect(this.url, newToken)
            }
          }
        } else if (this.ws.readyState === WebSocket.CONNECTING) {
          console.log("WebSocketService: WebSocket is connecting during token refresh, will send token when connected")

          const originalOnOpen = this.ws.onopen
          this.ws.onopen = (event) => {
            if (originalOnOpen) {
              originalOnOpen.call(this.ws, event)
            }

            try {
              if (this.ws) {
                this.ws.send(`Bearer ${newToken}`)
                console.log("WebSocketService: Sent new token after connection was established")
              }
            } catch (e) {
              console.error("WebSocketService: Failed to send token after connection was established:", e)

              // If we can't send the token, try to reconnect
              console.log("WebSocketService: Attempting to reconnect after token send failure")
              if (this.url) {
                this.forceReconnect(this.url, newToken)
              }
            }
          }
        } else {
          // Connection is closed or closing, attempt to reconnect
          console.log("WebSocketService: WebSocket is closed or closing during token refresh, attempting to reconnect")

          if (this.url) {
            this.forceReconnect(this.url, newToken)
          }
        }
      } else if (this.url) {
        // No WebSocket reference, attempt to connect
        console.log("WebSocketService: No WebSocket reference during token refresh, attempting to connect")
        this.connect(this.url, newToken)
      }
    } finally {
      // Clear the refreshing token flag after a delay
      setTimeout(() => {
        this.isRefreshingToken = false
        console.log("WebSocketService: Token refresh handling completed")

        // Check if we had a close event during token refresh
        if (this.lastCloseEvent) {
          console.log("WebSocketService: Processing delayed close event after token refresh")
          this.handleDelayedCloseEvent()
        }
      }, 5000)
    }
  }

  public getStatus(): "connected" | "connecting" | "disconnected" | "error" {
    if (!this.ws) return "disconnected"
    if (this.isConnecting) return "connecting"
    if (this.ws.readyState === WebSocket.OPEN) return "connected"
    if (this.ws.readyState === WebSocket.CONNECTING) return "connecting"
    return "disconnected"
  }

  // Force a token update - useful for debugging and manual token refresh
  public forceTokenUpdate(): void {
    const latestToken = TokenStore.getAccessToken()
    if (latestToken) {
      console.log("WebSocketService: Forcing token update")
      this.handleTokenRefresh(latestToken)
    } else {
      console.log("WebSocketService: Cannot force token update - no token available")
      // Try to refresh the token
      this.checkAndRefreshToken()
    }
  }

  public isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }

  // Clean up resources when service is no longer needed
  public cleanup(): void {
    this.disconnect()

    if (this.tokenCheckInterval) {
      clearInterval(this.tokenCheckInterval)
      this.tokenCheckInterval = null
    }
  }
}

export const websocketService = WebSocketService.getInstance()
