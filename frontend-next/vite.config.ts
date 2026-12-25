import { defineConfig, type ProxyOptions } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
const target='http://127.0.0.1:8000';
function localProxy(port:number):Record<string,ProxyOptions>{return {'/api/v1':{target,changeOrigin:true,configure(proxy){proxy.on('proxyReq',(proxyReq,req)=>{if(req.headers.origin===`http://127.0.0.1:${port}`)proxyReq.setHeader('origin',target);});}}};}
export default defineConfig({
  plugins:[react(),tailwindcss()],
  server:{host:'127.0.0.1',port:5173,strictPort:true,proxy:localProxy(5173)},
  preview:{host:'127.0.0.1',port:4173,strictPort:true,proxy:localProxy(4173)},
});
