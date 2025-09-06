import { fetchWithAuth } from "./api"

export type DexSwapSimulationInput = {
    chain: string
    ca: string
    side: string // "BUY" or "SELL" (uppercase)
    amount: number
}

export type CexSwapSimulationInput = {
    cex: string
    coin: string
    side: string // "BUY" or "SELL" (uppercase)
    amount: number
}

export type DexSwapSimulationResponse = {
    out_amount: number
    fee_usdc: number // Note: The API still returns fee_usdc but we'll display it as USDT in the UI
}

export type CexSwapSimulationResponse = {
    out_amount: number
}

export async function simulateDexSwap(
    data: DexSwapSimulationInput,
    token: string | null,
): Promise<DexSwapSimulationResponse> {
    try {
        return await fetchWithAuth("/swap/dex", token, {
            method: "POST",
            body: JSON.stringify(data),
        })
    } catch (error: any) {
        console.error("DEX swap simulation error:", error)

        // Handle specific error codes
        if (error.status === 401) {
            throw new Error("Authentication required. Please log in again.")
        } else if (error.status === 400) {
            throw new Error("Invalid input parameters. Please check your input and try again.")
        } else if (error.status === 422) {
            throw new Error("Invalid input format. Please check your input values.")
        } else if (error.status === 429) {
            throw new Error("Rate limit exceeded. Please try again later.")
        } else if (error.status === 500) {
            throw new Error("Server error. The simulation service is currently unavailable.")
        }

        throw error
    }
}

export async function simulateCexSwap(
    data: CexSwapSimulationInput,
    token: string | null,
): Promise<CexSwapSimulationResponse> {
    try {
        return await fetchWithAuth("/swap/cex", token, {
            method: "POST",
            body: JSON.stringify(data),
        })
    } catch (error: any) {
        console.error("CEX swap simulation error:", error)

        // Handle specific error codes
        if (error.status === 401) {
            throw new Error("Authentication required. Please log in again.")
        } else if (error.status === 400) {
            throw new Error("Invalid input parameters. Please check your input and try again.")
        } else if (error.status === 422) {
            throw new Error("Invalid input format. Please check your input values.")
        } else if (error.status === 429) {
            throw new Error("Rate limit exceeded. Please try again later.")
        } else if (error.status === 500) {
            throw new Error("Server error. The simulation service is currently unavailable.")
        }

        throw error
    }
}
