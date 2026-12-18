import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    testTimeout: 15000,
    server: {
      deps: {
        external: ["node:sqlite"],
      },
    },
  },
});
