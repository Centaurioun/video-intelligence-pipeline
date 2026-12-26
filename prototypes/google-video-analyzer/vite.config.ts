import { defineConfig } from 'vite';

const quarantineMessage =
  'VIP historical prototype is quarantined; development, build, and preview are disabled.';

export default defineConfig(() => {
  throw new Error(quarantineMessage);
});
