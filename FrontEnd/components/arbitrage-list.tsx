"use client"

import { useState, useMemo, useEffect, useCallback, useId } from "react"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
    ArrowRightLeft,
    ExternalLink,
    X,
    ArrowUp,
    ArrowDown,
    Copy,
    ArrowUpDown,
    Loader2,
    AlertTriangle,
    WifiOff,
    ServerOff,
    RefreshCw,
    Pause,
    Play,
    DollarSign,
    BarChart3,
    Layers,
    Activity,
} from "lucide-react"
import { useWebSocketV2 } from "@/hooks/use-websocket-v2"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { motion, AnimatePresence } from "framer-motion"
import * as api from "@/lib/api"
import { useAuth } from "@/components/auth-provider"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import Link from "next/link"
import { useWebSocketManager } from "@/hooks/use-websocket-manager"
import { useToast } from "@/components/ui/use-toast"

type Volume = {
    volume: number
}

type OnchainCoinData = {
    liquidity: number
    mcap: number
    volume: number
    trade_count: number
}

type ArbitrageOpportunity = {
    cex: string
    direction: string
    name: string
    spread: number
    price: number
    withdraw_fee: number
    deposit_time: number
    volume?: Volume
}

type ArbitrageData = {
    coin_contract: string
    chain: string
    dex: string
    price: number
    onchain_coin_data?: OnchainCoinData
    cex_list: ArbitrageOpportunity[]
    id?: string
    bestSpread?: number
    timestamp?: number
}

export function ArbitrageList() {
    const [opportunities, setOpportunities] = useState<ArbitrageData[]>([])
    const [expandedId, setExpandedId] = useState<string | null>(null)
    const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc")
    const [isActivating, setIsActivating] = useState(false)
    const [isPaused, setIsPaused] = useState(false)
    const [offlineStatus, setOfflineStatus] = useState(false)
    const [connectionError, setConnectionError] = useState<string | null>(null)
    const { getAccessToken, refreshAccessToken } = useAuth()
    const pageId = useId()
    const { toast } = useToast()

    const { canActivate, isActive, activate, deactivate } = useWebSocketManager(pageId)

    // Now let's add a state to track the settings error and display it in the UI
    const [settingsError, setSettingsError] = useState<string | null>(null)

    // Add a state to track if we need to show the connection error alert
    const [showConnectionError, setShowConnectionError] = useState(false)

    // Format price with adaptive decimal places
    const formatPrice = useCallback((price: number): string => {
        if (price === 0) return "0"

        // For very small numbers, show more decimal places
        if (price < 0.0001) return price.toExponential(4)
        if (price < 0.001) return price.toFixed(6)
        if (price < 0.01) return price.toFixed(5)
        if (price < 0.1) return price.toFixed(4)
        if (price < 1) return price.toFixed(3)

        // For larger numbers, use 2 decimal places
        return price.toFixed(2)
    }, [])

    // Format large numbers with commas
    const formatNumber = useCallback((num: number): string => {
        return num.toLocaleString()
    }, [])

    // Format deposit time from seconds to minutes and seconds
    const formatDepositTime = useCallback((seconds: number): string => {
        if (seconds < 60) {
            return `${seconds} sec`
        }

        const minutes = Math.floor(seconds / 60)
        const remainingSeconds = seconds % 60

        if (remainingSeconds === 0) {
            return `${minutes} min`
        }

        return `${minutes} min ${remainingSeconds} sec`
    }, [])

    // Process opportunity data
    const processOpportunity = useCallback((opportunity: ArbitrageData): ArbitrageData => {
        const bestSpread = Math.max(...opportunity.cex_list.map((cex) => cex.spread))
        const uniqueId =
            opportunity.id || `${opportunity.coin_contract}-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`

        return {
            ...opportunity,
            id: uniqueId,
            bestSpread,
            timestamp: Date.now(), // Add timestamp for sorting
        }
    }, [])

    // WebSocket message handler
    const handleMessage = useCallback(
        (data: any) => {
            // If updates are paused, don't process new data
            if (isPaused) {
                return
            }

            // If we're receiving messages, we're connected, so hide any connection error
            setShowConnectionError(false)

            // Check if data is an array (batch of opportunities)
            if (Array.isArray(data)) {
                console.log("Received batch of opportunities:", data.length)

                // Process each opportunity in the array
                setOpportunities((prev) => {
                    // Create a map of existing opportunities by contract address for quick lookup
                    const existingOppsMap = new Map(prev.map((op) => [op.coin_contract, op]))

                    // Process all new opportunities
                    const newOpportunities: ArbitrageData[] = []

                    // First, update existing opportunities and add new ones
                    data.forEach((newOpp) => {
                        const processed = processOpportunity(newOpp)
                        const existingOpp = existingOppsMap.get(processed.coin_contract)

                        if (existingOpp) {
                            // If this opportunity already exists, preserve its ID and update its data
                            newOpportunities.push({
                                ...processed,
                                id: existingOpp.id,
                            })
                            // Remove from map to track which ones are no longer present
                            existingOppsMap.delete(processed.coin_contract)
                        } else {
                            // This is a new opportunity
                            newOpportunities.push(processed)
                        }
                    })

                    // Check if the expanded opportunity no longer exists in the new data
                    if (expandedId) {
                        const expandedOpp = prev.find((op) => op.id === expandedId)
                        if (expandedOpp && !newOpportunities.some((op) => op.id === expandedId)) {
                            // The expanded opportunity is no longer in the data
                            setExpandedId(null)
                        }
                    }

                    // Sort by spread (or timestamp if needed) and limit to 20
                    return newOpportunities
                        .sort((a, b) => {
                            if (sortOrder === "desc") {
                                return (b.bestSpread || 0) - (a.bestSpread || 0)
                            } else {
                                return (a.bestSpread || 0) - (b.bestSpread || 0)
                            }
                        })
                        .slice(0, 20)
                })
                // After processing and setting state:
                try {
                    // Get the updated opportunities after state update
                    setOpportunities((prev) => {
                        const updatedOpportunities = [...prev]
                        localStorage.setItem("arbitrage_opportunities", JSON.stringify(updatedOpportunities))
                        return updatedOpportunities
                    })
                } catch (error) {
                    console.error("Failed to store opportunities in localStorage:", error)
                }
            }
            // Handle single opportunity object
            else if (data && data.coin_contract) {
                setOpportunities((prev) => {
                    const processedOpportunity = processOpportunity(data)
                    const existingIndex = prev.findIndex((op) => op.coin_contract === processedOpportunity.coin_contract)

                    if (existingIndex >= 0) {
                        // Update existing opportunity while preserving its ID
                        const updated = [...prev]
                        updated[existingIndex] = {
                            ...processedOpportunity,
                            id: prev[existingIndex].id,
                        }

                        // Re-sort the list if needed based on the new spread
                        return updated.sort((a, b) => {
                            if (sortOrder === "desc") {
                                return (b.bestSpread || 0) - (a.bestSpread || 0)
                            } else {
                                return (a.bestSpread || 0) - (b.bestSpread || 0)
                            }
                        })
                    } else {
                        // Add new opportunity
                        return [processedOpportunity, ...prev]
                            .sort((a, b) => {
                                if (sortOrder === "desc") {
                                    return (b.bestSpread || 0) - (a.bestSpread || 0)
                                } else {
                                    return (a.bestSpread || 0) - (b.bestSpread || 0)
                                }
                            })
                            .slice(0, 20)
                    }
                })
                // After updating the state:
                try {
                    // Get the updated opportunities after state update
                    setOpportunities((prev) => {
                        const updatedOpportunities = [...prev]
                        localStorage.setItem("arbitrage_opportunities", JSON.stringify(updatedOpportunities))
                        return updatedOpportunities
                    })
                } catch (error) {
                    console.error("Failed to store opportunity in localStorage:", error)
                }
            }
        },
        [processOpportunity, expandedId, isPaused, sortOrder],
    )

    // WebSocket connection
    const {
        status,
        connect,
        disconnect,
        connectionError: wsConnectionError,
    } = useWebSocketV2({
        onMessage: handleMessage,
        onOpen: () => {
            console.log("WebSocket connection established")
            activate()
            setConnectionError(null) // Clear any connection error when successfully connected
            setShowConnectionError(false) // Hide connection error alert
        },
        onClose: (event) => {
            console.log("WebSocket connection closed", event)
            deactivate()

            // If the connection was closed abnormally, show an error message
            if (event && event.code !== 1000) {
                let closeReason = "Connection closed unexpectedly"

                // Provide more specific error messages based on close code
                if (event.code === 1001) {
                    closeReason = "Server is going away or page is unloading"
                } else if (event.code === 1002) {
                    closeReason = "Protocol error"
                } else if (event.code === 1003) {
                    closeReason = "Received invalid data"
                } else if (event.code === 1005) {
                    closeReason = "Connection closed without status code"
                } else if (event.code === 1006) {
                    closeReason = "Connection closed abnormally"
                } else if (event.code === 1007) {
                    closeReason = "Received data not consistent with message type"
                } else if (event.code === 1008) {
                    closeReason = "Policy violation - Server rejected the connection"
                } else if (event.code === 1009) {
                    closeReason = "Message too large"
                } else if (event.code === 1010) {
                    closeReason = "Expected extension not received"
                } else if (event.code === 1011) {
                    closeReason = "Server error"
                } else if (event.code === 1015) {
                    closeReason = "TLS handshake failure"
                }

                // If there's a reason provided in the event, use that
                if (event.reason) {
                    closeReason = event.reason
                }

                // Set the connection error
                setConnectionError(closeReason)
                setShowConnectionError(true) // Show connection error alert
            } else {
                // Normal closure, clear any error
                setConnectionError(null)
                setShowConnectionError(false) // Hide connection error alert
            }
        },
        onError: (error) => {
            console.error("Failed to connect to WebSocket server", error)
            deactivate()
            setConnectionError("Failed to connect to WebSocket server")
            setShowConnectionError(true) // Show connection error alert
        },
    })

    // Update local connection error state when the WebSocket connection error changes
    useEffect(() => {
        if (wsConnectionError) {
            setConnectionError(wsConnectionError)
            setShowConnectionError(true)
        }
    }, [wsConnectionError])

    const isConnected = status === "connected"
    const isConnecting = status === "connecting"

    // Handle manual retry

    // Check if we're offline
    const isOffline = typeof navigator !== "undefined" && navigator.onLine === false

    // Update the activateMainSetting function to return a promise
    const activateMainSetting = useCallback(async (): Promise<{ success: boolean; unconfigured?: boolean }> => {
        if (isOffline) {
            console.error("You're offline. Please check your internet connection and try again.")
            return { success: false }
        }

        try {
            // ALWAYS force a token refresh before making the request
            console.log("Forcing token refresh before activating main setting")
            const refreshSuccess = await refreshAccessToken()

            if (!refreshSuccess) {
                console.error("Failed to refresh authentication token. Please try logging in again.")
                return { success: false }
            }

            // Get the fresh token after refresh
            const token = getAccessToken()
            if (!token) {
                console.error("Please log in to activate settings.")
                return { success: false }
            }

            console.log("Activating main setting with fresh token:", token.substring(0, 10) + "...")
            await api.post("/user/setting/run", {}, token)
            console.log("Setting activated successfully")

            // Clear any previous settings error
            setSettingsError(null)

            return { success: true }
        } catch (error: any) {
            console.error("Failed to activate main setting:", error)
            let unconfigured = false

            if (error.status === 400) {
                // Check if this is the "unconfigured" error - more comprehensive check
                unconfigured = true
                setSettingsError("No main setting found. Please create and set a main setting first.")
                console.error("No main setting found. Please create and set a main setting first.")
            } else {
                // Check the error message directly for any indication of settings issues
                const errorMsg = error.message || ""
                if (
                    errorMsg.includes("Not configured") ||
                    errorMsg.includes("main settings") ||
                    errorMsg.includes("unconfigured") ||
                    errorMsg.includes("No main setting")
                ) {
                    unconfigured = true
                    setSettingsError("No main setting found. Please create and set a main setting first.")
                    console.error("No main setting found. Please create and set a main setting first.")
                }
            }

            return { success: false, unconfigured }
        }
    }, [getAccessToken, isOffline, refreshAccessToken])

    // Update the toggleConnection function to first activate the main setting
    const toggleConnection = useCallback(() => {
        if (isOffline) {
            console.error("You're offline. Please check your internet connection and try again.")
            return
        }

        if (isConnected) {
            disconnect()
            setOpportunities([])
            setIsPaused(false) // Reset pause state when disconnecting
            setExpandedId(null) // Reset expanded state when disconnecting
            setSettingsError(null) // Clear settings error when disconnecting
            setConnectionError(null) // Clear connection error when disconnecting
            setShowConnectionError(false) // Hide connection error alert
            deactivate() // Mark this connection as inactive in the manager
        } else {
            // Force a fresh check of the WebSocket manager state from localStorage
            const storedState = localStorage.getItem("ws_manager_state")
            let activeConnection = false

            if (storedState) {
                try {
                    const state = JSON.parse(storedState)
                    activeConnection = state.isActive

                    // If there's an active connection but it's not this page
                    if (activeConnection && state.pageId !== pageId) {
                        console.error(
                            "Another WebSocket connection is already active in another tab or window. Please close it before starting a new one.",
                        )
                        return
                    }
                } catch (error) {
                    console.error("Failed to parse WebSocket manager state:", error)
                }
            }

            // Double check with the manager if we can activate
            if (!canActivate || activeConnection) {
                console.error(
                    "Another WebSocket connection is already active in another tab or window. Please close it before starting a new one.",
                )
                return
            }

            // First activate the main setting, then connect
            setIsActivating(true)
            setConnectionError(null) // Clear connection error when starting a new connection
            setShowConnectionError(false) // Hide connection error alert
            activateMainSetting()
                .then((result) => {
                    if (result.success) {
                        // Try to activate this connection
                        const activated = activate()
                        if (activated) {
                            connect()
                        } else {
                            console.error("Failed to activate WebSocket connection. Another connection might be active.")
                        }
                    } else if (result.unconfigured) {
                        // Add a toast notification for unconfigured main settings
                        toast({
                            title: "Settings Not Configured",
                            description:
                                "You need to create and set a main setting before connecting. Please go to the Settings page.",
                            variant: "destructive",
                        })
                        console.error("You need to create and set a main setting before connecting.")
                    }
                })
                .finally(() => {
                    setIsActivating(false)
                })
        }
    }, [
        isConnected,
        disconnect,
        connect,
        isOffline,
        canActivate,
        deactivate,
        activate,
        pageId,
        activateMainSetting,
        toast,
    ])

    // Toggle pause/resume updates
    const togglePause = useCallback(() => {
        setIsPaused((prev) => !prev)
        console.log(isPaused ? "Updates resumed" : "Updates paused")
    }, [isPaused])

    // Retry connection
    const handleRetryConnection = useCallback(() => {
        if (isOffline) {
            console.error("You're offline. Please check your internet connection and try again.")
            return
        }

        // Just connect once without incrementing any retry counter
        connect()
        setShowConnectionError(false) // Hide connection error alert when retrying
    }, [isOffline, connect])

    // Toggle sort order
    const toggleSortOrder = useCallback(() => {
        setSortOrder((prev) => (prev === "desc" ? "asc" : "desc"))
    }, [])

    // Handle card click
    const handleCardClick = useCallback((id: string) => {
        setExpandedId((prev) => (prev === id ? null : id))
    }, [])

    // Sort opportunities
    const sortedOpportunities = useMemo(() => {
        return opportunities
    }, [opportunities])

    // Helper functions
    const getChainName = useCallback((chain: string): string => {
        const chains: Record<string, string> = {
            ethereum: "Ethereum",
            binance: "BSC",
            polygon: "Polygon",
            arbitrum: "Arbitrum",
            optimism: "Optimism",
            solana: "Solana",
            SOLANA: "Solana", // Handle uppercase variant
            base: "BASE",
            BASE: "BASE",
        }
        return chains[chain] || chain
    }, [])

    const getDirectionIcon = useCallback((direction: string) => {
        if (direction.includes("DEX -> CEX")) {
            return <ArrowUp className="h-4 w-4 text-green-500" />
        } else {
            return <ArrowDown className="h-4 w-4 text-red-500" />
        }
    }, [])

    const getDirectionColor = useCallback((direction: string) => {
        return direction.includes("DEX -> CEX") ? "text-green-600" : "text-red-600"
    }, [])

    // Check if direction is DEX -> CEX
    const isDexToCex = useCallback((direction: string) => {
        return direction.includes("DEX -> CEX")
    }, [])

    // Get connection error icon
    const getConnectionErrorIcon = useCallback(() => {
        if (isOffline) {
            return <WifiOff className="h-4 w-4" />
        }

        if (connectionError?.includes("server")) {
            return <ServerOff className="h-4 w-4" />
        }

        return <AlertTriangle className="h-4 w-4" />
    }, [connectionError, isOffline])

    // Add a useEffect to check for active connections when the component mounts
    useEffect(() => {
        // Check for active connections immediately when component mounts
        const checkActiveConnections = () => {
            const storedState = localStorage.getItem("ws_manager_state")
            if (storedState) {
                try {
                    const state = JSON.parse(storedState)
                    // If there's an active connection and it's not this page, update our local state
                    if (state.isActive && state.pageId !== pageId) {
                        console.log("Found active connection in another tab:", state.pageId)
                    }
                } catch (error) {
                    console.error("Failed to parse WebSocket manager state:", error)
                }
            }
        }

        checkActiveConnections()

        // Set up an interval to periodically check for active connections
        const intervalId = setInterval(checkActiveConnections, 5000)

        return () => {
            clearInterval(intervalId)
        }
    }, [pageId])

    // Add a useEffect to check for main settings when the component mounts
    useEffect(() => {
        const checkMainSettings = async () => {
            try {
                const token = getAccessToken()
                if (!token) return

                // Try to get settings
                const settings = await api.get("/user/setting", token)

                // Check if there are any settings and if any is marked as main
                const hasMainSetting = settings && settings.length > 0 && settings.some((s) => s.is_main)

                if (!hasMainSetting && settings.length === 0) {
                    // No settings at all
                    console.warn("No settings found. You need to create and set a main setting before connecting.")
                } else if (!hasMainSetting && settings.length > 0) {
                    // Has settings but none is main
                    console.warn("You have settings but none is set as main. Please select a main setting.")
                }
            } catch (error) {
                console.error("Failed to check settings:", error)
            }
        }

        checkMainSettings()
    }, [getAccessToken])

    // Render component
    return (
        <div className="space-y-6">
            <div className="flex justify-between items-center">
                <div>
                    <h2 className="text-xl font-semibold">Live Opportunities</h2>
                    <p className="text-sm text-muted-foreground">
                        {isConnected
                            ? isPaused
                                ? "Updates paused"
                                : "Connected to WebSocket feed"
                            : "Connect to see live arbitrage opportunities"}
                    </p>
                </div>
                <div className="flex gap-2">
                    <div className="flex gap-2">
                        {isConnected && (
                            <>
                                <Button onClick={togglePause} variant="outline" size="sm" className="flex items-center gap-1">
                                    {isPaused ? (
                                        <>
                                            <Play className="h-4 w-4 mr-1" />
                                            Resume Updates
                                        </>
                                    ) : (
                                        <>
                                            <Pause className="h-4 w-4 mr-1" />
                                            Pause Updates
                                        </>
                                    )}
                                </Button>
                                <Button onClick={toggleSortOrder} variant="outline" size="sm" className="flex items-center gap-1">
                                    <ArrowUpDown className="h-4 w-4 mr-1" />
                                    Sort by Spread: {sortOrder === "desc" ? "Highest First" : "Lowest First"}
                                </Button>
                            </>
                        )}
                        <Button
                            onClick={toggleConnection}
                            variant={isConnected ? "destructive" : "default"}
                            disabled={isConnecting || isActivating || isOffline || (!isConnected && !canActivate)}
                        >
                            {isConnecting || isActivating ? (
                                <>
                                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                    {isActivating ? "Activating..." : "Connecting..."}
                                </>
                            ) : isConnected ? (
                                <>
                                    <X className="mr-2 h-4 w-4" />
                                    Disconnect
                                </>
                            ) : (
                                <>
                                    <ArrowRightLeft className="mr-2 h-4 w-4" />
                                    Connect
                                </>
                            )}
                        </Button>
                    </div>
                </div>
            </div>

            {(showConnectionError || isOffline) && (
                <Alert variant="destructive">
                    {getConnectionErrorIcon()}
                    <AlertTitle>{isOffline ? "You're Offline" : "Connection Error"}</AlertTitle>
                    <AlertDescription className="flex flex-col gap-2">
                        <p>
                            {isOffline
                                ? "Please check your internet connection and try again."
                                : connectionError || "Failed to connect to WebSocket server"}
                        </p>
                        <div className="flex gap-2 mt-2">
                            <Button variant="outline" size="sm" onClick={handleRetryConnection} disabled={isOffline}>
                                <RefreshCw className="h-3 w-3 mr-1" />
                                Retry Connection
                            </Button>
                            {connectionError?.includes("server") && (
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => {
                                        // Open server status page or documentation
                                        window.open("https://docs.example.com/server-status", "_blank")
                                    }}
                                >
                                    Check Server Status
                                </Button>
                            )}
                        </div>
                    </AlertDescription>
                </Alert>
            )}

            {!canActivate && !isActive && (
                <Alert variant="warning">
                    <AlertTriangle className="h-4 w-4" />
                    <AlertTitle>Another Connection Active</AlertTitle>
                    <AlertDescription>
                        A WebSocket connection is already active in another tab or window. Please close that connection before
                        starting a new one here.
                    </AlertDescription>
                </Alert>
            )}

            {settingsError && (
                <Alert variant="destructive">
                    <AlertTriangle className="h-4 w-4" />
                    <AlertTitle>Settings Error</AlertTitle>
                    <AlertDescription className="flex flex-col gap-2">
                        <p>{settingsError}</p>
                        <div className="flex gap-2 mt-2">
                            <Button variant="outline" size="sm" asChild>
                                <Link href="/settings">Go to Settings</Link>
                            </Button>
                        </div>
                    </AlertDescription>
                </Alert>
            )}

            {opportunities.length === 0 ? (
                <Card className="border-dashed">
                    <CardContent className="pt-6 text-center">
                        <p className="text-muted-foreground py-8">
                            {isConnected
                                ? "Waiting for arbitrage opportunities..."
                                : "Connect to WebSocket to see arbitrage opportunities"}
                        </p>
                    </CardContent>
                </Card>
            ) : (
                <div className="grid gap-4">
                    <AnimatePresence>
                        {sortedOpportunities.map((opportunity) => (
                            <motion.div
                                key={opportunity.id}
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, scale: 0.95 }}
                                transition={{ duration: 0.3 }}
                                layout
                            >
                                <Card
                                    className={`cursor-pointer transition-all ${
                                        expandedId === opportunity.id ? "ring-2 ring-primary" : ""
                                    }`}
                                    onClick={() => handleCardClick(opportunity.id!)}
                                >
                                    <CardHeader className="p-4">
                                        <div className="flex justify-between items-start">
                                            <div>
                                                <CardTitle className="text-lg">
                                                    {opportunity.cex_list[0]?.name || "Unknown"} on {getChainName(opportunity.chain)}
                                                </CardTitle>
                                                <CardDescription>
                                                    {opportunity.dex} • Contract:
                                                    <TooltipProvider>
                                                        <Tooltip>
                                                            <TooltipTrigger asChild>
                                <span className="cursor-pointer">
                                  {opportunity.coin_contract.substring(0, 6)}...
                                    {opportunity.coin_contract.substring(opportunity.coin_contract.length - 6)}
                                </span>
                                                            </TooltipTrigger>
                                                            <TooltipContent>
                                                                <p className="text-xs break-all max-w-[300px]">{opportunity.coin_contract}</p>
                                                            </TooltipContent>
                                                        </Tooltip>
                                                    </TooltipProvider>
                                                </CardDescription>
                                            </div>
                                            <div className="flex flex-col items-end gap-1">
                                                <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                                                    DEX Price: ${formatPrice(opportunity.price)}
                                                </Badge>
                                                <Badge variant="default" className="bg-blue-500">
                                                    Best Spread: {((opportunity.bestSpread || 0) * 100).toFixed(2)}%
                                                </Badge>
                                            </div>
                                        </div>
                                    </CardHeader>
                                    <CardContent className="p-4 pt-0">
                                        <div className="grid grid-cols-1 gap-4">
                                            <div className="bg-muted/50 p-3 rounded-md">
                                                <p className="text-sm font-medium mb-2">Available on CEXes</p>
                                                <div className="grid grid-cols-1 gap-2">
                                                    {opportunity.cex_list.map((cex, idx) => (
                                                        <div key={idx} className="flex justify-between items-center">
                                                            <div className="flex items-center gap-2">
                                                                {getDirectionIcon(cex.direction)}
                                                                <span className="font-medium">{cex.cex}</span>
                                                            </div>
                                                            <div className="flex items-center gap-4">
                                <span className={getDirectionColor(cex.direction)}>
                                  {cex.direction} @ ${formatPrice(cex.price)}
                                </span>
                                                                <Badge variant="outline">{(cex.spread * 100).toFixed(2)}%</Badge>
                                                            </div>
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        </div>
                                    </CardContent>
                                    {expandedId === opportunity.id && (
                                        <>
                                            <div className="px-4 pb-4">
                                                <div className="bg-muted p-4 rounded-md space-y-4">
                                                    {/* DEX Information */}
                                                    <div>
                                                        <p className="text-sm font-medium text-muted-foreground">DEX Information</p>
                                                        <div className="grid grid-cols-2 gap-2 mt-1">
                                                            <div>
                                                                <p className="text-xs text-muted-foreground">Name</p>
                                                                <p className="text-sm font-medium">{opportunity.dex}</p>
                                                            </div>
                                                            <div>
                                                                <p className="text-xs text-muted-foreground">Chain</p>
                                                                <p className="text-sm font-medium">{getChainName(opportunity.chain)}</p>
                                                            </div>
                                                            <div>
                                                                <p className="text-xs text-muted-foreground">Price</p>
                                                                <p className="text-sm font-medium">${formatPrice(opportunity.price)}</p>
                                                            </div>
                                                            <div>
                                                                <p className="text-xs text-muted-foreground">Contract</p>
                                                                <div className="flex items-center gap-1">
                                                                    <p className="text-sm font-medium break-all">{opportunity.coin_contract}</p>
                                                                    <Button
                                                                        variant="ghost"
                                                                        size="icon"
                                                                        className="h-6 w-6 p-0 flex-shrink-0"
                                                                        onClick={(e) => {
                                                                            e.stopPropagation()
                                                                            navigator.clipboard.writeText(opportunity.coin_contract)
                                                                            console.log("Contract address copied to clipboard")
                                                                        }}
                                                                    >
                                                                        <Copy className="h-3 w-3" />
                                                                        <span className="sr-only">Copy contract address</span>
                                                                    </Button>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    </div>

                                                    {/* Onchain Data */}
                                                    {opportunity.onchain_coin_data && (
                                                        <div>
                                                            <p className="text-sm font-medium text-muted-foreground flex items-center gap-1">
                                                                <BarChart3 className="h-4 w-4" /> Onchain Data
                                                            </p>
                                                            <div className="grid grid-cols-2 md:grid-cols-3 gap-2 mt-1">
                                                                <div>
                                                                    <p className="text-xs text-muted-foreground flex items-center gap-1">
                                                                        <Layers className="h-3 w-3" /> Liquidity
                                                                    </p>
                                                                    <p className="text-sm font-medium">
                                                                        ${formatNumber(opportunity.onchain_coin_data.liquidity)}
                                                                    </p>
                                                                </div>
                                                                <div>
                                                                    <p className="text-xs text-muted-foreground flex items-center gap-1">
                                                                        <DollarSign className="h-3 w-3" /> Market Cap
                                                                    </p>
                                                                    <p className="text-sm font-medium">
                                                                        ${formatNumber(opportunity.onchain_coin_data.mcap)}
                                                                    </p>
                                                                </div>
                                                                <div>
                                                                    <p className="text-xs text-muted-foreground flex items-center gap-1">
                                                                        <Activity className="h-3 w-3" /> Volume
                                                                    </p>
                                                                    <p className="text-sm font-medium">
                                                                        ${formatNumber(opportunity.onchain_coin_data.volume)}
                                                                    </p>
                                                                </div>
                                                                <div>
                                                                    <p className="text-xs text-muted-foreground">Trade Count</p>
                                                                    <p className="text-sm font-medium">
                                                                        {formatNumber(opportunity.onchain_coin_data.trade_count)}
                                                                    </p>
                                                                </div>
                                                            </div>
                                                        </div>
                                                    )}

                                                    {/* CEX Details */}
                                                    <div>
                                                        <p className="text-sm font-medium text-muted-foreground">CEX Details</p>
                                                        <div className="grid grid-cols-1 gap-2 mt-1">
                                                            {opportunity.cex_list.map((cex, idx) => (
                                                                <Card key={idx} className="overflow-hidden">
                                                                    <CardHeader className="p-3">
                                                                        <div className="flex items-center justify-between">
                                                                            <div className="flex items-center gap-2">
                                                                                <div className="w-6 h-6 bg-muted rounded-full flex items-center justify-center">
                                                                                    {cex.cex[0]}
                                                                                </div>
                                                                                <CardTitle className="text-sm">{cex.cex}</CardTitle>
                                                                            </div>
                                                                            <Badge
                                                                                variant={isDexToCex(cex.direction) ? "outline" : "default"}
                                                                                className={
                                                                                    isDexToCex(cex.direction)
                                                                                        ? "bg-green-50 text-green-700 border-green-200"
                                                                                        : "bg-red-50 text-red-700 border-red-200"
                                                                                }
                                                                            >
                                                                                {cex.direction}
                                                                            </Badge>
                                                                        </div>
                                                                    </CardHeader>
                                                                    <CardContent className="p-3 pt-0">
                                                                        <div className="grid grid-cols-2 gap-2">
                                                                            <div>
                                                                                <p className="text-xs text-muted-foreground">Price</p>
                                                                                <p className="text-sm font-medium">${formatPrice(cex.price)}</p>
                                                                            </div>
                                                                            <div>
                                                                                <p className="text-xs text-muted-foreground">Spread</p>
                                                                                <p className="text-sm font-medium">{(cex.spread * 100).toFixed(2)}%</p>
                                                                            </div>
                                                                            <div>
                                                                                <p className="text-xs text-muted-foreground">Withdraw Fee</p>
                                                                                <p className="text-sm font-medium">{cex.withdraw_fee}</p>
                                                                            </div>
                                                                            {isDexToCex(cex.direction) && (
                                                                                <div>
                                                                                    <p className="text-xs text-muted-foreground">Deposit Time</p>
                                                                                    <p className="text-sm font-medium">{formatDepositTime(cex.deposit_time)}</p>
                                                                                </div>
                                                                            )}
                                                                            {cex.volume && (
                                                                                <div>
                                                                                    <p className="text-xs text-muted-foreground">Volume</p>
                                                                                    <p className="text-sm font-medium">${formatNumber(cex.volume.volume)}</p>
                                                                                </div>
                                                                            )}
                                                                        </div>
                                                                    </CardContent>
                                                                </Card>
                                                            ))}
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                            <CardFooter className="p-4 pt-0">
                                                <Button
                                                    className="w-full"
                                                    variant="outline"
                                                    asChild
                                                    onClick={(e) => {
                                                        e.stopPropagation() // Prevent card from collapsing when clicking the button
                                                    }}
                                                >
                                                    <Link href={`/arbitrage/${opportunity.id}`} target="_blank" rel="noopener noreferrer">
                                                        <ExternalLink className="mr-2 h-4 w-4" />
                                                        View Details & Simulate
                                                    </Link>
                                                </Button>
                                            </CardFooter>
                                        </>
                                    )}
                                </Card>
                            </motion.div>
                        ))}
                    </AnimatePresence>
                </div>
            )}
        </div>
    )
}
