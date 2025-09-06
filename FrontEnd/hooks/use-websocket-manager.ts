"use client"

import { useEffect } from "react"
import { useState } from "react"

// This is a singleton manager to ensure only one WebSocket connection is active at a time
class WebSocketManager {
  private static instance: WebSocketManager
  private isActive = false
  private activePageId: string | null = null
  private listeners: Set<(isActive: boolean, pageId: string | null) => void> = new Set()
  private tabId: string

  private constructor() {
    // Generate a unique ID for this tab instance
    this.tabId = `tab_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`

    // Initialize with localStorage state if available
    if (typeof window !== "undefined") {
      try {
        // Check if there's an active heartbeat from another tab
        this.checkHeartbeats()

        const storedState = localStorage.getItem("ws_manager_state")
        if (storedState) {
          const { isActive, pageId } = JSON.parse(storedState)
          this.isActive = isActive
          this.activePageId = pageId

          // Log the initial state for debugging
          console.log("WebSocketManager initialized with state:", { isActive, pageId, tabId: this.tabId })
        }
      } catch (error) {
        console.error("Failed to load WebSocket manager state:", error)
        // Reset state if there was an error
        this.isActive = false
        this.activePageId = null
        localStorage.removeItem("ws_manager_state")
      }

      // Set up heartbeat to detect closed tabs
      this.setupHeartbeat()

      // Add a listener for visibility changes to handle tab focus/blur
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") {
          // When tab becomes visible, check the current state
          this.refreshStateFromStorage()
        }
      })
    }
  }

  public static getInstance(): WebSocketManager {
    if (!WebSocketManager.instance) {
      WebSocketManager.instance = new WebSocketManager()
    }
    return WebSocketManager.instance
  }

  // Set up heartbeat to detect closed tabs
  private setupHeartbeat() {
    if (typeof window === "undefined") return

    // Update heartbeat every 2 seconds
    const heartbeatInterval = setInterval(() => {
      if (this.isActive) {
        localStorage.setItem(`ws_heartbeat_${this.tabId}`, Date.now().toString())
      }
    }, 2000)

    // Check other heartbeats every 3 seconds
    const checkInterval = setInterval(() => {
      this.checkHeartbeats()
    }, 3000)

    // Clean up on page unload
    window.addEventListener("beforeunload", () => {
      clearInterval(heartbeatInterval)
      clearInterval(checkInterval)

      // If this tab has the active connection, clear the state
      if (this.isActive && this.activePageId) {
        localStorage.removeItem(`ws_heartbeat_${this.tabId}`)

        // Only clear the global state if this tab owns it
        const storedState = localStorage.getItem("ws_manager_state")
        if (storedState) {
          try {
            const state = JSON.parse(storedState)
            if (state.tabId === this.tabId) {
              localStorage.removeItem("ws_manager_state")
            }
          } catch (e) {
            // Ignore parsing errors on unload
          }
        }
      }
    })
  }

  // Check for stale heartbeats from other tabs
  private checkHeartbeats() {
    if (typeof window === "undefined") return

    try {
      // Get all heartbeat keys
      const heartbeatKeys = []
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i)
        if (key && key.startsWith("ws_heartbeat_")) {
          heartbeatKeys.push(key)
        }
      }

      // Check if any heartbeats are stale (older than 5 seconds)
      const now = Date.now()
      heartbeatKeys.forEach((key) => {
        const timestamp = Number.parseInt(localStorage.getItem(key) || "0")
        if (now - timestamp > 5000) {
          // Remove stale heartbeat
          localStorage.removeItem(key)

          // Check if this was the active tab
          const storedState = localStorage.getItem("ws_manager_state")
          if (storedState) {
            try {
              const state = JSON.parse(storedState)
              const tabId = key.replace("ws_heartbeat_", "")

              // If the stale heartbeat belonged to the active connection, clear the state
              if (state.tabId === tabId) {
                localStorage.removeItem("ws_manager_state")
                // Update our local state
                this.isActive = false
                this.activePageId = null
                this.notifyListeners()
              }
            } catch (e) {
              console.error("Error checking stale heartbeat state:", e)
            }
          }
        }
      })
    } catch (e) {
      console.error("Error checking heartbeats:", e)
    }
  }

  // Handle token refresh without disrupting active connections
  public handleTokenRefresh(): void {
    // No need to do anything special here - the individual WebSocket instances
    // will handle their own token refresh via the event listener
    console.log("WebSocketManager: Token refresh detected")
  }

  // Add a new method to refresh state from storage
  public refreshStateFromStorage(): void {
    if (typeof window === "undefined") return

    try {
      const storedState = localStorage.getItem("ws_manager_state")
      if (storedState) {
        const newState = JSON.parse(storedState)
        // Only update if the state is different
        if (this.isActive !== newState.isActive || this.activePageId !== newState.pageId) {
          console.log("WebSocketManager refreshing state from storage:", newState)
          this.isActive = newState.isActive
          this.activePageId = newState.pageId
          this.notifyListeners()
        }
      } else if (this.isActive) {
        // If there's no stored state but we think we're active, reset
        console.log("WebSocketManager resetting state - no stored state found")
        this.isActive = false
        this.activePageId = null
        this.notifyListeners()
      }
    } catch (error) {
      console.error("Failed to refresh WebSocket manager state:", error)
    }
  }

  public canActivate(pageId: string): boolean {
    // Force a refresh from storage first
    this.refreshStateFromStorage()

    // If this is the active page, allow activation
    if (this.activePageId === pageId) {
      return true
    }

    // If no active connection, allow activation
    if (!this.isActive) {
      return true
    }

    // Otherwise, block activation
    console.log(`Cannot activate WebSocket for ${pageId}, already active on ${this.activePageId}`)
    return false
  }

  public activate(pageId: string): boolean {
    // Check if we can activate
    if (!this.canActivate(pageId)) {
      return false
    }

    // Set the active state
    this.isActive = true
    this.activePageId = pageId

    // Save state and notify listeners
    this.saveState()
    this.notifyListeners()

    console.log(`WebSocketManager: Activated connection for page ${pageId}`)
    return true
  }

  public deactivate(pageId: string): void {
    // Only deactivate if this is the active page
    if (this.activePageId === pageId) {
      console.log(`WebSocketManager: Deactivating connection for page ${pageId}`)
      this.isActive = false
      this.activePageId = null
      this.saveState()
      this.notifyListeners()

      // Remove heartbeat
      if (typeof window !== "undefined") {
        localStorage.removeItem(`ws_heartbeat_${this.tabId}`)
      }
    } else {
      console.log(`WebSocketManager: Ignoring deactivate request for page ${pageId} as it's not the active page`)
    }
  }

  public isActiveConnection(): boolean {
    return this.isActive
  }

  public getActivePageId(): string | null {
    return this.activePageId
  }

  public addListener(listener: (isActive: boolean, pageId: string | null) => void): () => void {
    this.listeners.add(listener)
    // Return a function to remove the listener
    return () => {
      this.listeners.delete(listener)
    }
  }

  private notifyListeners(): void {
    this.listeners.forEach((listener) => {
      listener(this.isActive, this.activePageId)
    })
  }

  private saveState(): void {
    if (typeof window !== "undefined") {
      try {
        const state = {
          isActive: this.isActive,
          pageId: this.activePageId,
          tabId: this.tabId, // Store the tab ID to track ownership
          timestamp: Date.now(),
        }
        localStorage.setItem("ws_manager_state", JSON.stringify(state))

        // Update heartbeat immediately when activating
        if (this.isActive) {
          localStorage.setItem(`ws_heartbeat_${this.tabId}`, Date.now().toString())
        } else {
          localStorage.removeItem(`ws_heartbeat_${this.tabId}`)
        }
      } catch (error) {
        console.error("Failed to save WebSocket manager state:", error)
      }
    }
  }

  public checkConnectionStatus(): () => void {
    if (typeof window !== "undefined") {
      // Check immediately on load
      this.refreshStateFromStorage()

      // Set up listener for storage changes
      const handleStorageChange = (event: StorageEvent) => {
        if (event.key === "ws_manager_state") {
          if (event.newValue) {
            try {
              const newState = JSON.parse(event.newValue)
              console.log("WebSocketManager state changed in another tab:", newState)
              // Only update if the state is different
              if (this.isActive !== newState.isActive || this.activePageId !== newState.pageId) {
                this.isActive = newState.isActive
                this.activePageId = newState.pageId
                this.notifyListeners()
              }
            } catch (error) {
              console.error("Failed to parse WebSocket manager state:", error)
            }
          } else {
            // State was cleared
            this.isActive = false
            this.activePageId = null
            this.notifyListeners()
          }
        }
      }

      window.addEventListener("storage", handleStorageChange)

      // Also check periodically
      const intervalId = setInterval(() => {
        this.refreshStateFromStorage()
      }, 5000)

      // Return cleanup function
      return () => {
        window.removeEventListener("storage", handleStorageChange)
        clearInterval(intervalId)
      }
    }

    return () => {}
  }
}

// Export the singleton instance
export const wsManager = WebSocketManager.getInstance()

// Hook to use the WebSocket manager
export function useWebSocketManager(pageId: string) {
  const [canActivate, setCanActivate] = useState(wsManager.canActivate(pageId))
  const [isActive, setIsActive] = useState(wsManager.isActiveConnection() && wsManager.getActivePageId() === pageId)

  useEffect(() => {
    // Check initial state
    setCanActivate(wsManager.canActivate(pageId))
    setIsActive(wsManager.isActiveConnection() && wsManager.getActivePageId() === pageId)

    // Listen for changes
    const removeListener = wsManager.addListener((active, activePage) => {
      setCanActivate(!active || activePage === pageId)
      setIsActive(active && activePage === pageId)
    })

    // Set up cross-tab communication
    const cleanup = wsManager.checkConnectionStatus()

    return () => {
      removeListener()
      if (cleanup) cleanup()
    }
  }, [pageId])

  return {
    canActivate,
    isActive,
    activate: () => wsManager.activate(pageId),
    deactivate: () => wsManager.deactivate(pageId),
  }
}
