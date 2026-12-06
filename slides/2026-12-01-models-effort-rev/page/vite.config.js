import vue from '../node_modules/.pnpm/@vitejs+plugin-vue@6.0.10_vite@8.3.5_@types+node@22.20.5_jiti@2.7.0_yaml@2.9.1__vue@3.5.44_typescript@6.0.3_/node_modules/@vitejs/plugin-vue/dist/index.mjs'

export default {
  root: import.meta.dirname,
  publicDir: '../public',
  plugins: [vue()],
  resolve: { alias: { vue: import.meta.dirname + '/../node_modules/.pnpm/vue@3.5.44_typescript@6.0.3/node_modules/vue' } },
  server: { allowedHosts: ['.ts.net'], host: true, fs: { allow: ['..'] } },
}
