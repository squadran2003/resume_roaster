// The active brand for this build (VITE_BRAND=roaster|callback, default roaster).
import { resolveBrand } from './brands.js'

export const brand = resolveBrand(import.meta.env.VITE_BRAND)
