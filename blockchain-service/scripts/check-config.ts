import { config } from "../src/config/env.js";

// Prints setting NAMES only. Never values.
console.log("Config OK. Settings loaded:", Object.keys(config).join(", "));