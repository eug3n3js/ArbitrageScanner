"use client"

import type React from "react"

import { useState, useEffect, useCallback } from "react"
import { useRouter } from "next/navigation"
import { ArrowUp, ArrowDown, Copy, Loader2 } from "lucide-react"
import { useAuth } from "@/components/auth-provider"
import {
    simulateDexSwap,
    simulateCexSwap,
    type DexSwapSimulationInput,
    type CexSwapSimulationInput,
} from "@/lib/simulation-api"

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
    name?: string
}

type SimulationResult = {
    inputAmount: number
    outputAmount: number
    actualPrice: number
    quotedPrice: number
    priceDifference: number
    dexFee?: number | null
    withdrawFee?: number | null
}

type SimulationState = {
    isLoading: boolean
    error: string | null
    result: SimulationResult | null
}

export function ArbitrageDetail({ id }: { id: string }) {
    const [opportunity, setOpportunity] = useState<ArbitrageData | null>(null)
    const [isLoading, setIsLoading] = useState(true)
    const [buyAmount, setBuyAmount] = useState("100")
    const [sellAmount, setSellAmount] = useState("")
    const [selectedCex, setSelectedCex] = useState<ArbitrageOpportunity | null>(null)
    const [buySimulation, setBuySimulation] = useState<SimulationState>({
        isLoading: false,
        error: null,
        result: null,
    })
    const [sellSimulation, setSellSimulation] = useState<SimulationState>({
        isLoading: false,
        error: null,
        result: null,
    })
    const [activeTab, setActiveTab] = useState("buy")
    const [calculatedProfit, setCalculatedProfit] = useState<{ amount: number; percentage: number } | null>(null)

    const router = useRouter()
    const { getAccessToken } = useAuth()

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
        return num.toLocaleString(undefined, { maximumFractionDigits: 6 })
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

    // Load opportunity from localStorage
    useEffect(() => {
        // Load saved buy amount from localStorage
        const savedBuyAmount = localStorage.getItem("arbitrage_buy_amount")
        if (savedBuyAmount) {
            setBuyAmount(savedBuyAmount)
        }
    }, [])

    useEffect(() => {
        const loadOpportunity = () => {
            try {
                console.log("Loading opportunity with ID:", id)
                const storedOpportunities = localStorage.getItem("arbitrage_opportunities")
                if (storedOpportunities) {
                    const opportunities = JSON.parse(storedOpportunities)
                    console.log("Found stored opportunities:", opportunities.length)

                    // Try to find by exact ID match
                    let found = opportunities.find((opp: ArbitrageData) => opp.id === id)

                    if (!found) {
                        console.log("No exact ID match, checking for partial match...")
                        // If not found, try a more flexible approach (in case of encoding issues)
                        found = opportunities.find((opp: ArbitrageData) => opp.id && (opp.id.includes(id) || id.includes(opp.id)))
                    }

                    if (found) {
                        console.log("Found matching opportunity:", found)
                        setOpportunity(found)
                        // Set the first CEX as selected by default
                        if (found.cex_list && found.cex_list.length > 0) {
                            setSelectedCex(found.cex_list[0])
                        }
                    } else {
                        console.error("Opportunity not found with ID:", id)
                        router.push("/arbitrage")
                    }
                } else {
                    console.error("No arbitrage opportunities data is available.")
                    router.push("/arbitrage")
                }
            } catch (error) {
                console.error("Error loading opportunity:", error)
                router.push("/arbitrage")
            } finally {
                setIsLoading(false)
            }
        }

        loadOpportunity()
    }, [id, router])

    // Update the setBuyAmount function to save to localStorage
    const handleBuyAmountChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const value = e.target.value
        setBuyAmount(value)
        localStorage.setItem("arbitrage_buy_amount", value)
    }

    // Handle sell amount change
    const handleSellAmountChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        setSellAmount(e.target.value)
    }

    // Handle CEX selection
    const handleCexSelect = (cex: ArbitrageOpportunity) => {
        setSelectedCex(cex)
        // Reset simulations when changing CEX
        setBuySimulation({
            isLoading: false,
            error: null,
            result: null,
        })
        setSellSimulation({
            isLoading: false,
            error: null,
            result: null,
        })
        setCalculatedProfit(null)
    }

    // Validate input data before sending to API
    const validateDexInput = (input: DexSwapSimulationInput): string | null => {
        if (input.side !== "BUY" && input.side !== "SELL") {
            return "Side must be 'BUY' or 'SELL'"
        }
        if (isNaN(input.amount) || input.amount <= 0) {
            return "Amount must be a positive number"
        }
        return null
    }

    const validateCexInput = (input: CexSwapSimulationInput): string | null => {
        if (input.side !== "BUY" && input.side !== "SELL") {
            return "Side must be 'BUY' or 'SELL'"
        }
        if (isNaN(input.amount) || input.amount <= 0) {
            return "Amount must be a positive number"
        }
        return null
    }

    // Calculate price difference percentage
    const calculatePriceDifference = (actualPrice: number, quotedPrice: number) => {
        if (!quotedPrice) return 0
        return ((actualPrice - quotedPrice) / quotedPrice) * 100
    }

    // Run buy simulation
    const runBuySimulation = async () => {
        if (!opportunity || !selectedCex || !buyAmount) return

        setBuySimulation({
            isLoading: true,
            error: null,
            result: null,
        })

        try {
            const token = await getAccessToken()
            if (!token) {
                setBuySimulation({
                    isLoading: false,
                    error: "Authentication required. Please log in.",
                    result: null,
                })
                return
            }

            // Save the buy amount to localStorage
            localStorage.setItem("arbitrage_buy_amount", buyAmount)

            // Determine if we're buying on DEX or CEX based on the arbitrage direction
            let buyResult
            let coinAmount

            if (isDexToCex(selectedCex.direction)) {
                // For DEX -> CEX, we buy on DEX
                const dexInput: DexSwapSimulationInput = {
                    chain: opportunity.chain,
                    ca: opportunity.coin_contract,
                    side: "BUY", // Use uppercase "BUY"
                    amount: Number.parseFloat(buyAmount),
                }

                // Validate DEX input
                const dexValidationError = validateDexInput(dexInput)
                if (dexValidationError) {
                    setBuySimulation({
                        isLoading: false,
                        error: dexValidationError,
                        result: null,
                    })
                    return
                }

                console.log("DEX Buy Input:", dexInput)
                const dexResult = await simulateDexSwap(dexInput, token)
                console.log("DEX Buy Result:", dexResult)

                coinAmount = dexResult.out_amount
                const actualPrice = Number.parseFloat(buyAmount) / coinAmount
                const quotedPrice = opportunity.price
                const priceDifference = calculatePriceDifference(actualPrice, quotedPrice)

                buyResult = {
                    inputAmount: Number.parseFloat(buyAmount),
                    outputAmount: coinAmount,
                    actualPrice: actualPrice,
                    quotedPrice: quotedPrice,
                    priceDifference: priceDifference,
                    dexFee: dexResult.fee_usdc,
                    withdrawFee: null, // Always null for DEX -> CEX buy
                }
            } else {
                // For CEX -> DEX, we buy on CEX
                const cexInput: CexSwapSimulationInput = {
                    cex: selectedCex.cex,
                    coin: selectedCex.name || "",
                    side: "BUY", // Use uppercase "BUY"
                    amount: Number.parseFloat(buyAmount),
                }

                // Validate CEX input
                const cexValidationError = validateCexInput(cexInput)
                if (cexValidationError) {
                    setBuySimulation({
                        isLoading: false,
                        error: cexValidationError,
                        result: null,
                    })
                    return
                }

                console.log("CEX Buy Input:", cexInput)
                const cexResult = await simulateCexSwap(cexInput, token)
                console.log("CEX Buy Result:", cexResult)

                coinAmount = cexResult.out_amount
                const actualPrice = Number.parseFloat(buyAmount) / coinAmount
                const quotedPrice = selectedCex.price
                const priceDifference = calculatePriceDifference(actualPrice, quotedPrice)

                // Calculate withdraw fee correctly, as fee * cex price
                const withdrawFee = selectedCex.withdraw_fee * selectedCex.price

                buyResult = {
                    inputAmount: Number.parseFloat(buyAmount),
                    outputAmount: coinAmount,
                    actualPrice: actualPrice,
                    quotedPrice: quotedPrice,
                    priceDifference: priceDifference,
                    dexFee: null,
                    withdrawFee: withdrawFee,
                }
            }

            // Automatically set the sell amount to the output amount from the buy simulation
            setSellAmount(coinAmount.toString())

            setBuySimulation({
                isLoading: false,
                error: null,
                result: buyResult,
            })

            // Set active tab to sell after successful buy simulation
            // This line is moved outside the state update to ensure it happens immediately
            //setActiveTab("sell")
        } catch (error: any) {
            console.error("Error running buy simulation:", error)
            setBuySimulation({
                isLoading: false,
                error: error.message || "An error occurred while running the simulation",
                result: null,
            })
        }
    }

    // Run sell simulation
    const runSellSimulation = async () => {
        if (!opportunity || !selectedCex || !sellAmount) return

        setSellSimulation({
            isLoading: true,
            error: null,
            result: null,
        })

        setCalculatedProfit(null)

        try {
            const token = await getAccessToken()
            if (!token) {
                setSellSimulation({
                    isLoading: false,
                    error: "Authentication required. Please log in.",
                    result: null,
                })
                return
            }

            // Determine if we're selling on DEX or CEX based on the arbitrage direction
            let sellResult
            let usdAmount

            if (isDexToCex(selectedCex.direction)) {
                // For DEX -> CEX, we sell on CEX
                const cexInput: CexSwapSimulationInput = {
                    cex: selectedCex.cex,
                    coin: selectedCex.name || "",
                    side: "SELL", // Use uppercase "SELL"
                    amount: Number.parseFloat(sellAmount),
                }

                // Validate CEX input
                const cexValidationError = validateCexInput(cexInput)
                if (cexValidationError) {
                    setSellSimulation({
                        isLoading: false,
                        error: cexValidationError,
                        result: null,
                    })
                    return
                }

                console.log("CEX Sell Input:", cexInput)
                const cexResult = await simulateCexSwap(cexInput, token)
                console.log("CEX Sell Result:", cexResult)

                usdAmount = cexResult.out_amount
                const actualPrice = usdAmount / Number.parseFloat(sellAmount)
                const quotedPrice = selectedCex.price
                const priceDifference = calculatePriceDifference(actualPrice, quotedPrice)

                sellResult = {
                    inputAmount: Number.parseFloat(sellAmount),
                    outputAmount: usdAmount,
                    actualPrice: actualPrice,
                    quotedPrice: quotedPrice,
                    priceDifference: priceDifference,
                    dexFee: null,
                    withdrawFee: null,
                }
            } else {
                // For CEX -> DEX, we sell on DEX
                const dexInput: DexSwapSimulationInput = {
                    chain: opportunity.chain,
                    ca: opportunity.coin_contract,
                    side: "SELL", // Use uppercase "SELL"
                    amount: Number.parseFloat(sellAmount),
                }

                // Validate DEX input
                const dexValidationError = validateDexInput(dexInput)
                if (dexValidationError) {
                    setSellSimulation({
                        isLoading: false,
                        error: dexValidationError,
                        result: null,
                    })
                    return
                }

                console.log("DEX Sell Input:", dexInput)
                const dexResult = await simulateDexSwap(dexInput, token)
                console.log("DEX Sell Result:", dexResult)

                usdAmount = dexResult.out_amount
                const actualPrice = usdAmount / Number.parseFloat(sellAmount)
                const quotedPrice = opportunity.price
                const priceDifference = calculatePriceDifference(actualPrice, quotedPrice)

                // Calculate withdraw fee correctly, as fee * cex price
                const withdrawFee = selectedCex.withdraw_fee * selectedCex.price

                sellResult = {
                    inputAmount: Number.parseFloat(sellAmount),
                    outputAmount: usdAmount,
                    actualPrice: actualPrice,
                    quotedPrice: quotedPrice,
                    priceDifference: priceDifference,
                    dexFee: dexResult.fee_usdc,
                    withdrawFee: withdrawFee,
                }
            }

            setSellSimulation({
                isLoading: false,
                error: null,
                result: sellResult,
            })

            // Calculate profit
            if (buySimulation.result) {
                const initialAmount = buySimulation.result.inputAmount
                const finalAmount = sellResult.outputAmount
                const profit = finalAmount - initialAmount
                const profitPercentage = (profit / initialAmount) * 100

                setCalculatedProfit({
                    amount: profit,
                    percentage: profitPercentage,
                })
            }
        } catch (error: any) {
            console.error("Error running sell simulation:", error)
            setSellSimulation({
                isLoading: false,
                error: error.message || "An error occurred while running the simulation",
                result: null,
            })
        }
    }

    // Get the label for the token name (from opportunity or selected CEX)
    const getTokenName = useCallback(() => {
        if (selectedCex?.name) return selectedCex.name
        return opportunity?.cex_list?.[0]?.name || "Token"
    }, [opportunity, selectedCex])

    if (isLoading) {
        return (
            <div className="flex h-full items-center justify-center">
                <div className="text-center">
                    <div className="mb-4 h-12 w-12 animate-spin rounded-full border-4 border-primary border-t-transparent"></div>
                    <p>Loading opportunity details...</p>
                </div>
            </div>
        )
    }

    if (!opportunity) {
        return (
            <div className="flex h-full items-center justify-center">
                <div className="text-center">
                    <p className="text-lg font-semibold">Opportunity not found</p>
                    <button
                        onClick={() => router.push("/arbitrage")}
                        className="mt-4 rounded bg-primary px-4 py-2 text-white hover:bg-primary/90"
                    >
                        Back to Opportunities
                    </button>
                </div>
            </div>
        )
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="mb-6 flex items-center justify-between">
                <h1 className="text-2xl font-bold">
                    {getTokenName()} on {getChainName(opportunity.chain)}
                </h1>
                <button
                    onClick={() => router.push("/arbitrage")}
                    className="rounded bg-secondary px-4 py-2 text-secondary-foreground hover:bg-secondary/90"
                >
                    Back to List
                </button>
            </div>

            <div className="mb-6">
                <h2 className="mb-4 text-xl font-semibold">Select CEX for Arbitrage</h2>
                <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
                    {opportunity.cex_list.map((cex, index) => (
                        <div
                            key={index}
                            className={`cursor-pointer rounded-lg border p-4 transition-colors hover:bg-accent/50 ${
                                selectedCex?.cex === cex.cex ? "border-primary bg-accent" : "border-border"
                            }`}
                            onClick={() => handleCexSelect(cex)}
                        >
                            <div className="mb-2 flex items-center justify-between">
                                <span className="font-medium">{cex.cex}</span>
                                <span className={`flex items-center gap-1 text-sm ${getDirectionColor(cex.direction)}`}>
                  {getDirectionIcon(cex.direction)}
                                    <span className="text-xs">{isDexToCex(cex.direction) ? "DEX -> CEX" : "CEX -> DEX"}</span>
                </span>
                            </div>
                            <div className="mb-1 flex justify-between text-sm">
                                <span className="text-muted-foreground">Price:</span>
                                <span>${formatPrice(cex.price)}</span>
                            </div>
                            <div className="flex justify-between text-sm">
                                <span className="text-muted-foreground">Spread:</span>
                                <span className={cex.spread > 0 ? "text-green-600" : "text-red-600"}>
                  {(cex.spread * 100).toFixed(2)}%
                </span>
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {selectedCex && (
                <div className="rounded-lg border bg-card mb-6">
                    <div className="px-6 py-4 border-b">
                        <h2 className="text-lg font-semibold">Arbitrage Simulation</h2>
                        <p className="text-sm text-muted-foreground">
                            {isDexToCex(selectedCex.direction)
                                ? `Buy on DEX (${opportunity.dex}), Sell on CEX (${selectedCex.cex})`
                                : `Buy on CEX (${selectedCex.cex}), Sell on DEX (${opportunity.dex})`}
                        </p>
                        <p className="text-sm text-muted-foreground">
                            Simulate the complete arbitrage flow to see potential profit
                        </p>
                    </div>

                    <div className="p-6">
                        <div className="flex border-b mb-4">
                            <button
                                className={`px-4 py-2 ${
                                    activeTab === "buy" ? "border-b-2 border-primary font-medium text-primary" : "text-muted-foreground"
                                }`}
                                onClick={() => setActiveTab("buy")}
                            >
                                Step 1: Buy
                            </button>
                            <button
                                className={`px-4 py-2 ${
                                    activeTab === "sell" ? "border-b-2 border-primary font-medium text-primary" : "text-muted-foreground"
                                }`}
                                onClick={() => setActiveTab("sell")}
                            >
                                Step 2: Sell
                            </button>
                        </div>

                        {activeTab === "buy" && (
                            <div>
                                <div className="mb-4">
                                    <label htmlFor="buyAmount" className="block text-sm font-medium mb-1">
                                        {isDexToCex(selectedCex.direction) ? "USDT Amount to Buy on DEX" : "USDT Amount to Buy on CEX"}
                                    </label>
                                    <div className="flex gap-2">
                                        <input
                                            type="number"
                                            id="buyAmount"
                                            value={buyAmount}
                                            onChange={handleBuyAmountChange}
                                            className="flex-1 rounded-md border border-input bg-background px-3 py-2"
                                        />
                                        <button
                                            onClick={runBuySimulation}
                                            disabled={buySimulation.isLoading}
                                            className="rounded-md bg-primary px-4 py-2 text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
                                        >
                                            {buySimulation.isLoading ? (
                                                <>
                                                    <Loader2 className="mr-2 h-4 w-4 animate-spin inline" />
                                                    Simulating...
                                                </>
                                            ) : (
                                                "Simulate Buy"
                                            )}
                                        </button>
                                    </div>
                                </div>

                                {buySimulation.error && (
                                    <div className="mb-4 p-3 text-sm bg-destructive/10 text-destructive rounded-md">
                                        {buySimulation.error}
                                    </div>
                                )}

                                {buySimulation.result && (
                                    <div className="bg-muted/50 rounded-md p-4 space-y-2">
                                        <div className="flex justify-between">
                                            <span className="text-sm">Input Amount:</span>
                                            <span className="text-sm font-medium">{buySimulation.result.inputAmount.toFixed(2)} USDT</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Output Amount:</span>
                                            <span className="text-sm font-medium">
                        {formatNumber(buySimulation.result.outputAmount)} {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Actual Buy Price:</span>
                                            <span className="text-sm font-medium">
                        ${formatPrice(buySimulation.result.actualPrice)} per {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Quoted Price:</span>
                                            <span className="text-sm font-medium">
                        ${formatPrice(buySimulation.result.quotedPrice)} per {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Price Difference:</span>
                                            <span
                                                className={`text-sm font-medium ${
                                                    buySimulation.result.priceDifference > 0 ? "text-red-500" : "text-green-500"
                                                }`}
                                            >
                        {Math.abs(buySimulation.result.priceDifference).toFixed(2)}%{" "}
                                                {buySimulation.result.priceDifference > 0 ? "worse" : "better"}
                      </span>
                                        </div>
                                        {buySimulation.result.dexFee !== null && buySimulation.result.dexFee > 0 && (
                                            <div className="flex justify-between">
                                                <span className="text-sm">DEX Fee:</span>
                                                <span className="text-sm font-medium">${formatPrice(buySimulation.result.dexFee)} USDT</span>
                                            </div>
                                        )}
                                        {buySimulation.result.withdrawFee !== null &&
                                            buySimulation.result.withdrawFee > 0 &&
                                            !isDexToCex(selectedCex.direction) && (
                                                <div className="flex justify-between">
                                                    <span className="text-sm">Withdraw Fee:</span>
                                                    <span className="text-sm font-medium">
                            ${formatPrice(buySimulation.result.withdrawFee)} USDT
                          </span>
                                                </div>
                                            )}
                                        <div className="pt-2 mt-2">
                                            <button
                                                onClick={() => setActiveTab("sell")}
                                                className="w-full py-2 px-4 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
                                            >
                                                Continue to Sell Simulation
                                            </button>
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}

                        {activeTab === "sell" && (
                            <div>
                                <div className="mb-4">
                                    <label htmlFor="sellAmount" className="block text-sm font-medium mb-1">
                                        {isDexToCex(selectedCex.direction)
                                            ? `${getTokenName()} Amount to Sell on CEX`
                                            : `${getTokenName()} Amount to Sell on DEX`}
                                    </label>
                                    <div className="flex gap-2">
                                        <input
                                            type="number"
                                            id="sellAmount"
                                            value={sellAmount}
                                            onChange={handleSellAmountChange}
                                            className="flex-1 rounded-md border border-input bg-background px-3 py-2"
                                        />
                                        <button
                                            onClick={runSellSimulation}
                                            disabled={sellSimulation.isLoading}
                                            className="rounded-md bg-primary px-4 py-2 text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
                                        >
                                            {sellSimulation.isLoading ? (
                                                <>
                                                    <Loader2 className="mr-2 h-4 w-4 animate-spin inline" />
                                                    Simulating...
                                                </>
                                            ) : (
                                                "Simulate Sell"
                                            )}
                                        </button>
                                    </div>
                                </div>

                                {sellSimulation.error && (
                                    <div className="mb-4 p-3 text-sm bg-destructive/10 text-destructive rounded-md">
                                        {sellSimulation.error}
                                    </div>
                                )}

                                {sellSimulation.result && (
                                    <div className="bg-muted rounded-md p-4 space-y-2">
                                        <div className="flex justify-between">
                                            <span className="text-sm">Input Amount:</span>
                                            <span className="text-sm font-medium">
                        {formatNumber(sellSimulation.result.inputAmount)} {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Output Amount:</span>
                                            <span className="text-sm font-medium">{sellSimulation.result.outputAmount.toFixed(2)} USDT</span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Actual Sell Price:</span>
                                            <span className="text-sm font-medium">
                        ${formatPrice(sellSimulation.result.actualPrice)} per {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Quoted Price:</span>
                                            <span className="text-sm font-medium">
                        ${formatPrice(sellSimulation.result.quotedPrice)} per {getTokenName()}
                      </span>
                                        </div>
                                        <div className="flex justify-between">
                                            <span className="text-sm">Price Difference:</span>
                                            <span
                                                className={`text-sm font-medium ${
                                                    sellSimulation.result.priceDifference < 0 ? "text-red-500" : "text-green-500"
                                                }`}
                                            >
                        {Math.abs(sellSimulation.result.priceDifference).toFixed(2)}%{" "}
                                                {sellSimulation.result.priceDifference < 0 ? "worse" : "better"}
                      </span>
                                        </div>
                                        {sellSimulation.result.dexFee !== null && sellSimulation.result.dexFee > 0 && (
                                            <div className="flex justify-between">
                                                <span className="text-sm">DEX Fee:</span>
                                                <span className="text-sm font-medium">${formatPrice(sellSimulation.result.dexFee)} USDT</span>
                                            </div>
                                        )}
                                        {sellSimulation.result.withdrawFee !== null && sellSimulation.result.withdrawFee > 0 && (
                                            <div className="flex justify-between">
                                                <span className="text-sm">Withdraw Fee:</span>
                                                <span className="text-sm font-medium">
                          ${formatPrice(sellSimulation.result.withdrawFee)} USDT
                        </span>
                                            </div>
                                        )}
                                    </div>
                                )}

                                {calculatedProfit && (
                                    <div
                                        className={`mt-6 p-6 rounded-md ${calculatedProfit.amount > 0 ? "bg-green-100/10" : "bg-red-100/10"}`}
                                    >
                                        <div className="flex justify-between items-center">
                                            <span className="text-lg font-medium">{calculatedProfit.amount > 0 ? "Profit:" : "Loss:"}</span>
                                            <span
                                                className={`text-lg font-medium ${calculatedProfit.amount > 0 ? "text-green-500" : "text-red-500"}`}
                                            >
                        {calculatedProfit.amount > 0 ? "$" : "-$"}
                                                {Math.abs(calculatedProfit.amount).toFixed(3)} (
                                                {Math.abs(calculatedProfit.percentage).toFixed(2)}%)
                      </span>
                                        </div>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            )}

            <div className="mt-8">
                <h2 className="mb-4 text-xl font-semibold">Opportunity Details</h2>

                <div className="grid gap-6">
                    {/* DEX Information */}
                    <div className="rounded-lg border bg-card p-6">
                        <h3 className="text-lg font-medium mb-3">DEX Information</h3>
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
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
                                    <p className="text-sm font-medium truncate">{opportunity.coin_contract}</p>
                                    <button
                                        className="ml-1 p-0.5 rounded hover:bg-muted"
                                        onClick={() => {
                                            navigator.clipboard.writeText(opportunity.coin_contract)
                                        }}
                                        title="Copy contract address"
                                    >
                                        <Copy className="h-3 w-3" />
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Onchain Data */}
                    {opportunity.onchain_coin_data && (
                        <div className="rounded-lg border bg-card p-6">
                            <h3 className="text-lg font-medium mb-3">Onchain Data</h3>
                            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                                <div>
                                    <p className="text-xs text-muted-foreground">Liquidity</p>
                                    <p className="text-sm font-medium">${formatNumber(opportunity.onchain_coin_data.liquidity)}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-muted-foreground">Market Cap</p>
                                    <p className="text-sm font-medium">${formatNumber(opportunity.onchain_coin_data.mcap)}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-muted-foreground">Volume</p>
                                    <p className="text-sm font-medium">${formatNumber(opportunity.onchain_coin_data.volume)}</p>
                                </div>
                                <div>
                                    <p className="text-xs text-muted-foreground">Trade Count</p>
                                    <p className="text-sm font-medium">{formatNumber(opportunity.onchain_coin_data.trade_count)}</p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* CEX Details */}
                    <div className="rounded-lg border bg-card p-6">
                        <h3 className="text-lg font-medium mb-3">CEX Details</h3>
                        <div className="space-y-4">
                            {opportunity.cex_list.map((cex, index) => (
                                <div key={index} className="rounded-lg border p-4">
                                    <div className="flex justify-between items-center mb-2">
                                        <div className="flex items-center gap-2">
                                            <div className="w-6 h-6 bg-muted rounded-full flex items-center justify-center">
                                                <span className="text-sm">{cex.cex[0]}</span>
                                            </div>
                                            <h4 className="font-medium">{cex.cex}</h4>
                                        </div>
                                        <span
                                            className={`px-2 py-0.5 rounded text-xs ${
                                                isDexToCex(cex.direction) ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
                                            }`}
                                        >
                      {isDexToCex(cex.direction) ? "DEX -> CEX" : "CEX -> DEX"}
                    </span>
                                    </div>
                                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                                        <div>
                                            <p className="text-xs text-muted-foreground">Price</p>
                                            <p className="text-sm font-medium">${formatPrice(cex.price)}</p>
                                        </div>
                                        <div>
                                            <p className="text-xs text-muted-foreground">Spread</p>
                                            <p className={`text-sm font-medium ${cex.spread > 0 ? "text-green-600" : "text-red-600"}`}>
                                                {(cex.spread * 100).toFixed(2)}%
                                            </p>
                                        </div>
                                        <div>
                                            <p className="text-xs text-muted-foreground">Withdraw Fee</p>
                                            <p className="text-sm font-medium">{cex.withdraw_fee}</p>
                                        </div>
                                        <div>
                                            <p className="text-xs text-muted-foreground">Deposit Time</p>
                                            <p className="text-sm font-medium">{formatDepositTime(cex.deposit_time)}</p>
                                        </div>
                                        {cex.volume && (
                                            <div>
                                                <p className="text-xs text-muted-foreground">Volume</p>
                                                <p className="text-sm font-medium">${formatNumber(cex.volume.volume)}</p>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
