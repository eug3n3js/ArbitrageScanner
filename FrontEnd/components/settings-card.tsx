"use client"

import type React from "react"

import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Plus, Pencil, Trash2, Loader2, Check } from "lucide-react"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import * as api from "@/lib/api"
import { useAuth } from "@/components/auth-provider"
import { Badge } from "@/components/ui/badge"

type Setting = {
  id: number
  name: string
  min_cex_volume: number
  min_onchain_volume: number
  min_onchain_liquidity: number
  min_onchain_trades: number
  min_mcap: number
  min_spread: number
  is_main: boolean
}

type FormErrors = {
  name?: string
  min_cex_volume?: string
  min_onchain_volume?: string
  min_onchain_liquidity?: string
  min_onchain_trades?: string
  min_mcap?: string
  min_spread?: string
}

export function SettingsCard() {
  const [settings, setSettings] = useState<Setting[]>([])
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [currentSetting, setCurrentSetting] = useState<Setting | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isActivating, setIsActivating] = useState(false)
  const { getAccessToken } = useAuth()

  // Form state
  const [formData, setFormData] = useState({
    name: "",
    min_cex_volume: 0,
    min_onchain_volume: 0,
    min_onchain_liquidity: 0,
    min_onchain_trades: 1,
    min_mcap: 0,
    min_spread: 3.0, // Changed from 0.5 to 3.0 (3%)
  })
  const [formErrors, setFormErrors] = useState<FormErrors>({})

  // Load settings from API
  useEffect(() => {
    async function loadSettings() {
      setIsLoading(true)
      try {
        const token = getAccessToken()
        const data = await api.get("/user/setting", token)
        setSettings(data)
      } catch (error: any) {
        console.error("Failed to load settings:", error)
      } finally {
        setIsLoading(false)
      }
    }

    loadSettings()
  }, [getAccessToken])

  useEffect(() => {
    if (currentSetting) {
      setFormData({
        name: currentSetting.name || "",
        min_cex_volume: currentSetting.min_cex_volume || 0,
        min_onchain_volume: currentSetting.min_onchain_volume || 0,
        min_onchain_liquidity: currentSetting.min_onchain_liquidity || 0,
        min_onchain_trades: currentSetting.min_onchain_trades || 1,
        min_mcap: currentSetting.min_mcap || 0,
        min_spread: (currentSetting.min_spread || 0) * 100, // Convert from decimal to percentage
      })
    } else {
      setFormData({
        name: "",
        min_cex_volume: 0,
        min_onchain_volume: 0,
        min_onchain_liquidity: 0,
        min_onchain_trades: 1,
        min_mcap: 0,
        min_spread: 0.0, // Default to 0.0%
      })
    }
    setFormErrors({})
  }, [currentSetting])

  function validateForm() {
    const errors: FormErrors = {}
    let isValid = true

    if (!formData.name || formData.name.length < 2) {
      errors.name = "Name must be at least 2 characters"
      isValid = false
    }

    if (formData.min_cex_volume < 0) {
      errors.min_cex_volume = "Min CEX volume must be a positive number"
      isValid = false
    }

    if (formData.min_onchain_volume < 0) {
      errors.min_onchain_volume = "Min onchain volume must be a positive number"
      isValid = false
    }

    if (formData.min_onchain_liquidity < 0) {
      errors.min_onchain_liquidity = "Min onchain liquidity must be a positive number"
      isValid = false
    }

    if (formData.min_onchain_trades < 1) {
      errors.min_onchain_trades = "Min onchain trades must be at least 1"
      isValid = false
    }

    if (formData.min_mcap < 0) {
      errors.min_mcap = "Min market cap must be a positive number"
      isValid = false
    }

    if (formData.min_spread < 0) {
      errors.min_spread = "Min spread must be a positive number"
      isValid = false
    }

    setFormErrors(errors)
    return isValid
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    setIsLoading(true)
    try {
      const token = getAccessToken()

      if (currentSetting) {
        // Update existing setting
        const updateData = {
          id: currentSetting.id,
          ...formData,
          min_spread: formData.min_spread / 100, // Convert percentage to decimal
        }
        await api.put("/user/setting", updateData, token)

        // Refresh settings list
        const updatedSettings = await api.get("/user/setting", token)
        setSettings(updatedSettings)

        console.log(`Setting "${formData.name}" has been updated successfully.`)
      } else {
        // Create new setting
        const createData = {
          ...formData,
          min_spread: formData.min_spread / 100, // Convert percentage to decimal
        }
        await api.post("/user/setting", createData, token)

        // Refresh settings list
        const updatedSettings = await api.get("/user/setting", token)
        setSettings(updatedSettings)

        console.log(`Setting "${formData.name}" has been created successfully.`)
      }
      setIsDialogOpen(false)
      setCurrentSetting(null)
    } catch (error: any) {
      console.error("Failed to save setting:", error)
    } finally {
      setIsLoading(false)
    }
  }

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    const { name, value, type } = e.target
    setFormData({
      ...formData,
      [name]: type === "number" ? Number.parseFloat(value) : value,
    })
  }

  async function deleteSetting(id: number) {
    setIsLoading(true)
    try {
      const token = getAccessToken()
      await api.del(`/user/setting/${id}`, token)

      // Refresh settings list
      const updatedSettings = await api.get("/user/setting", token)
      setSettings(updatedSettings)

      console.log("Setting deleted successfully.")
    } catch (error: any) {
      console.error("Failed to delete setting:", error)
    } finally {
      setIsLoading(false)
    }
  }

  async function setMainSetting(id: number) {
    setIsLoading(true)
    try {
      const token = getAccessToken()
      await api.post(`/user/setting/${id}`, {}, token)

      // Refresh settings list
      const updatedSettings = await api.get("/user/setting", token)
      setSettings(updatedSettings)

      console.log("Main setting updated successfully.")
    } catch (error: any) {
      console.error("Failed to update main setting:", error)
    } finally {
      setIsLoading(false)
    }
  }

  function openCreateDialog() {
    setCurrentSetting(null)
    setIsDialogOpen(true)
  }

  function openEditDialog(setting: Setting) {
    setCurrentSetting(setting)
    setIsDialogOpen(true)
  }

  return (
    <>
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>Arbitrage Settings</CardTitle>
            <CardDescription>Configure your arbitrage trading parameters</CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          {isLoading && settings.length === 0 ? (
            <div className="flex justify-center items-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : (
            <div className="grid gap-4">
              {settings.length === 0 ? (
                <p className="text-center text-muted-foreground py-8">
                  No settings found. Create your first setting to get started.
                </p>
              ) : (
                settings.map((setting) => (
                  <Card key={setting.id} className={`overflow-hidden ${setting.is_main ? "border-primary" : ""}`}>
                    <CardHeader className="bg-muted/50 p-4">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center gap-2">
                          <CardTitle className="text-lg">{setting.name}</CardTitle>
                          {setting.is_main && (
                            <Badge variant="default" className="bg-primary">
                              Main
                            </Badge>
                          )}
                        </div>
                        <div className="flex gap-2">
                          {!setting.is_main && (
                            <Button
                              variant="outline"
                              size="icon"
                              onClick={() => setMainSetting(setting.id)}
                              title="Set as main"
                              disabled={isLoading}
                            >
                              <Check className="h-4 w-4" />
                              <span className="sr-only">Set as main</span>
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => openEditDialog(setting)}
                            disabled={isLoading}
                          >
                            <Pencil className="h-4 w-4" />
                            <span className="sr-only">Edit</span>
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={(e) => {
                              e.stopPropagation()
                              deleteSetting(setting.id)
                            }}
                            disabled={isLoading}
                          >
                            <Trash2 className="h-4 w-4" />
                            <span className="sr-only">Delete</span>
                          </Button>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent className="p-4">
                      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                        <div>
                          <p className="text-sm font-medium text-muted-foreground">Min CEX Volume</p>
                          <p className="text-lg font-medium">{setting.min_cex_volume.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-sm font-medium text-muted-foreground">Min Onchain Volume</p>
                          <p className="text-lg font-medium">{setting.min_onchain_volume.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-sm font-medium text-muted-foreground">Min Onchain Liquidity</p>
                          <p className="text-lg font-medium">{setting.min_onchain_liquidity.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-sm font-medium text-muted-foreground">Min Onchain Trades</p>
                          <p className="text-lg font-medium">{setting.min_onchain_trades}</p>
                        </div>
                        <div>
                          <p className="text-sm font-medium text-muted-foreground">Min Market Cap</p>
                          <p className="text-lg font-medium">{setting.min_mcap.toLocaleString()}</p>
                        </div>
                        <div>
                          <p className="text-xs text-muted-foreground">Min Spread</p>
                          <p className="text-lg font-medium">{(setting.min_spread * 100).toFixed(1)}%</p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))
              )}
            </div>
          )}
        </CardContent>
        <CardFooter>
          <Button onClick={openCreateDialog} className="w-full" disabled={isLoading}>
            <Plus className="mr-2 h-4 w-4" />
            Add New Setting
          </Button>
        </CardFooter>
      </Card>

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-[425px]">
          <DialogHeader>
            <DialogTitle>{currentSetting ? "Edit Setting" : "Create Setting"}</DialogTitle>
            <DialogDescription>
              {currentSetting ? "Update your arbitrage parameters" : "Configure new arbitrage parameters"}
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                name="name"
                placeholder="BTC/ETH Strategy"
                value={formData.name}
                onChange={handleInputChange}
              />
              {formErrors.name && <p className="text-sm text-red-500">{formErrors.name}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_cex_volume">Minimum CEX Volume</Label>
              <Input
                id="min_cex_volume"
                name="min_cex_volume"
                type="number"
                min="0"
                step="1"
                value={formData.min_cex_volume}
                onChange={handleInputChange}
              />
              {formErrors.min_cex_volume && <p className="text-sm text-red-500">{formErrors.min_cex_volume}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_onchain_volume">Minimum Onchain Volume</Label>
              <Input
                id="min_onchain_volume"
                name="min_onchain_volume"
                type="number"
                min="0"
                step="1"
                value={formData.min_onchain_volume}
                onChange={handleInputChange}
              />
              {formErrors.min_onchain_volume && <p className="text-sm text-red-500">{formErrors.min_onchain_volume}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_onchain_liquidity">Minimum Onchain Liquidity</Label>
              <Input
                id="min_onchain_liquidity"
                name="min_onchain_liquidity"
                type="number"
                min="0"
                step="1"
                value={formData.min_onchain_liquidity}
                onChange={handleInputChange}
              />
              {formErrors.min_onchain_liquidity && (
                <p className="text-sm text-red-500">{formErrors.min_onchain_liquidity}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_onchain_trades">Minimum Onchain Trades</Label>
              <Input
                id="min_onchain_trades"
                name="min_onchain_trades"
                type="number"
                min="1"
                step="1"
                value={formData.min_onchain_trades}
                onChange={handleInputChange}
              />
              {formErrors.min_onchain_trades && <p className="text-sm text-red-500">{formErrors.min_onchain_trades}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_mcap">Minimum Market Cap</Label>
              <Input
                id="min_mcap"
                name="min_mcap"
                type="number"
                min="0"
                step="1"
                value={formData.min_mcap}
                onChange={handleInputChange}
              />
              {formErrors.min_mcap && <p className="text-sm text-red-500">{formErrors.min_mcap}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="min_spread">Minimum Spread (%)</Label>
              <Input
                id="min_spread"
                name="min_spread"
                type="number"
                min="0"
                step="0.1"
                value={formData.min_spread}
                onChange={handleInputChange}
              />
              {formErrors.min_spread && <p className="text-sm text-red-500">{formErrors.min_spread}</p>}
            </div>

            <DialogFooter>
              <Button type="submit" disabled={isLoading}>
                {isLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    {currentSetting ? "Updating..." : "Creating..."}
                  </>
                ) : (
                  <>{currentSetting ? "Update Setting" : "Create Setting"}</>
                )}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </>
  )
}
